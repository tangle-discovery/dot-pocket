"""Build an original CGB bus experiment and compare a cartridge save to frozen predictions.
SPDX-License-Identifier: MIT
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DELAYS = (3,4,5,6,7,8,9,10,11,12,20,180)
SPEEDS = ('normal','double')
MODELS = ('CGB-C','CGB-E')
LENGTH = 2 * len(DELAYS) * 320
PREDICTIONS = ROOT/'evidence/overlap.json'
def marker(lit):
    return b'VBL!' if lit else b'END!'

def build(logo,lit=False):
    rom = bytearray(32768)
    rom[0x100:0x104] = bytes.fromhex('00 c3 50 01')
    rom[0x104:0x134] = logo
    rom[0x134:0x13b] = b'OVERLIT' if lit else b'OVERLAP'
    rom[0x143] = 0xc0
    rom[0x147:0x14a] = bytes((0x1b,0,2)) # MBC5 with 8 KiB battery RAM
    pc = 0x150
    def emit(*data):
        nonlocal pc
        rom[pc:pc+len(data)] = bytes(data)
        pc += len(data)
    def word(n):
        return n&255, n>>8
    def store(addr,value):
        emit(0x3e,value,0xea,*word(addr))
    def copy(src,dst):
        # LD HL,src / LD DE,dst / LD B,160 / LDI A,(HL) / LD (DE),A / INC DE
        emit(0x21,*word(src),0x11,*word(dst),0x06,160,0x2a,0x12,0x13,0x05,0x20,0xfa)
    emit(0xf3,0x31,0xfe,0xff,0x3e,0x30,0xe0,0,0xaf,0xe0,0xff,0xe0,0x0f)
    # Only turn off the display after entering VBlank.
    emit(0xf0,0x44,0xfe,144,0x38,0xfa,0xaf,0xe0,0x40,0xe0,0x4f)
    store(0,10)
    store(0xa000+LENGTH,0)
    for i in range(320):
        store(0xc000+i,(i if i<256 else 511-i))
    target = 0xa000
    for speed in (('phase0','phase1') if lit else SPEEDS):
        if speed in ('double','phase0'):
            emit(0x3e,1,0xe0,0x4d,0x10,0)
        for delay in DELAYS:
            # Fill both destinations with distinguishable old values.
            for base,value in [(0xfe00,0xa0),(0x8000,0x5a)]:
                emit(0x21,*word(base),0x06,160,0x3e,value,0x22,0x05,0x20,0xfc)
            for port,value in [(0x51,0xc0),(0x52,0),(0x53,0),(0x54,0)]:
                emit(0x3e,value,0xe0,port)
            # Keep execution in high RAM. LD A,B and LDH (C),A take 3 M cycles.
            gap = [0]*(delay-3)
            if delay==180:
                # LD D,44 + 44 DEC D + 43 taken JR NZ + one untaken = 177.
                gap = [0x16,44,0x15,0x20,0xfd]
            routine=[0xe0,0x46,*gap,0x78,0xe2,0x16,60,0x15,0x20,0xfd,0xc9]
            for i,value in enumerate(routine):
                emit(0x3e,value,0xe0,0x80+i)
            if lit:
                # Start a new display period and poll until the first VBlank.
                # One extra NOP places both triggers one double-speed M cycle later.
                emit(0x3e,0x91,0xe0,0x40,0xf0,0x44,0xfe,144,0x38,0xfa)
                if speed=='phase1':emit(0)
            emit(0x01,0x55,0x13,0x3e,0xc0,0xcd,0x80,0xff)
            if lit:emit(0xaf,0xe0,0x40) # Still within the ten blank lines
            copy(0xfe00,target)
            copy(0x8000,target+160)
            target+=320
    assert target == 0xa000+LENGTH and pc<0x4000
    for i,value in enumerate(marker(lit)):
        store(target+i,value)
    store(0,0)
    # The green screen marks a completed save.
    emit(0x3e,0x80,0xe0,0x68)
    for _ in range(32):
        emit(0x3e,0xe0,0xe0,0x69,0x3e,3,0xe0,0x69)
    emit(0x3e,0x91,0xe0,0x40,0x18,0xfe)
    rom[0x14d] = (-sum(rom[0x134:0x14d])-25)&255
    rom[0x14e:0x150] = (sum(rom)&65535).to_bytes(2,'big')
    assert len(rom)==32768
    return rom

def records(raw,lit=False):
    if raw[LENGTH:LENGTH+4]!=marker(lit):
        raise ValueError('No completion marker at SRAM offset 1E00')
    result=[]
    i=0
    for speed in (('phase0','phase1') if lit else SPEEDS):
        for delay in DELAYS:
            oam,vram = raw[i:i+160],raw[i+160:i+320]
            if delay==180 and not (oam==vram==bytes(range(160))):
                raise ValueError('Non-overlapping control failed at '+speed)
            result.append(dict(speed=speed,cycles=delay,oam=oam.hex(),vram=vram.hex()))
            i+=320
    return result

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--lit',action='store_true',help='Double speed during VBlank, with two start phases')
    a.add_argument('--probe',type=Path,default=ROOT/'scorer/probe')
    a.add_argument('--build',type=Path)
    a.add_argument('--logo-from',type=Path)
    a.add_argument('--save',type=Path)
    a.add_argument('--model',choices=MODELS)
    args=a.parse_args()
    filename=PREDICTIONS.with_name('vblank.json') if args.lit else PREDICTIONS
    if args.save:
        if not args.model:a.error('Supply the measured chip revision with --model')
        predicted=json.loads(filename.read_text())[args.model]
        actual=records(args.save.read_bytes(),args.lit)
        differences=0
        for x,y in zip(predicted,actual):
            for field in ('oam','vram'):
                for i,(p,q) in enumerate(zip(bytes.fromhex(x[field]),bytes.fromhex(y[field]))):
                    if p!=q:
                        print(y['speed'],y['cycles'],field,'offset %02X predicted %02X observed %02X'%(i,p,q))
                        differences+=1
        print(differences,'of',LENGTH,'bytes differ')
        return int(bool(differences))
    if args.build:
        if not args.logo_from:a.error('Supply a personal cartridge header with --logo-from')
        logo=args.logo_from.read_bytes()[0x104:0x134]
        if len(logo)!=48 or len(set(logo))<2:a.error('Missing cartridge header')
        with args.build.open('xb') as f:f.write(build(logo,args.lit))
        return 0
    with TemporaryDirectory() as folder:
        cart=Path(folder)/'overlap.gbc'
        cart.write_bytes(build(bytes(48),args.lit))
        table={'codeSHA256':hashlib.sha256(cart.read_bytes()[0x150:]).hexdigest()}
        for model in MODELS:
            raw=subprocess.check_output([args.probe,cart,model,str((60 if args.lit else 30)*70224),'-','dump'])
            table[model]=records(bytes.fromhex(json.loads(raw.split(b'\n',1)[0])['dump']),args.lit)
        print(json.dumps(table,indent=2))
    return 0

if __name__=='__main__':
    raise SystemExit(main())
