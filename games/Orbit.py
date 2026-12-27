#!/usr/bin/env python3
# Orbit | an original Game Boy Color cartridge | SPDX-License-Identifier: MIT
# Run with Python 3.8+ in a writable directory. No input files.
from pathlib import Path
from math import sin, sqrt, pi
from random import Random

def tile(rows):
    data = bytearray()
    for row in rows:
        assert len(row) == 8
        for plane in (0,1):
            data.append(sum(((int(c) >> plane) & 1) << (7-x) for x,c in enumerate(row)))
    return data

def colors(pals):
    data = bytearray()
    for pal in pals:
        for c in pal.split():
            r,g,b = bytes.fromhex(c)
            data.extend(((r>>3) | ((g>>3)<<5) | ((b>>3)<<10)).to_bytes(2,'little'))
    assert len(data)==64
    return data

sky = colors([
    '080828 282060 7860c8 f8e0ff', '080828 102868 3888d0 b8ffff',
    '080828 101848 202868 5050a0', '101038 203898 3888e0 70f8f8',
    '080828 281858 583088 ff98d0', '080828 301858 d05088 ffe0a0',
    '101038 2050a0 3098e0 98ffff', '080828 101038 58c0f8 f8ffff'])
inks = colors([
    '000000 1850d0 30e8ff f8ffff', '000000 982038 ff4040 ffe880',
    '000000 983818 ffa818 fffff0', '000000 7820a8 f848d8 fffff0',
    '000000 a82058 ff8028 ffffe0', '000000 1848d0 18c8ff e8ffff',
    '000000 084868 18f890 f8fff0', '000000 7828c0 ff6888 ffffa0'])

def scenery():
    rng=Random(670)
    tiles=[bytearray(),bytearray()]
    ids,attrs=bytearray(32*18),bytearray(32*18)
    # Separate dust lanes from the large stars so the sky stays dark.
    stars={}
    for i in range(158):
        x,y=rng.randrange(160),rng.randrange(144)
        stars[x,y]=rng.choice([1,1,1,2,2,3])
    for x,y in [(13,28),(58,17),(33,74),(8,109),(124,104),(147,68),(105,132),(54,96),(88,6),(154,121)]:
        for d in range(-3,4):
            stars[x,y+d]=3 if not d else (2 if abs(d)<3 else 1)
            if abs(d)<3: stars[x+d,y]=3 if not d else (2 if abs(d)==1 else 1)
        for sign in [-1,1]:
            for side in [-1,1]:
                stars[x+side,y+sign]=1
        stars[x,y+1]=stars[x,y-1]=3
    for ty in range(18):
        for tx in range(20):
            bank=ty//9
            slot=ty*32+tx
            ids[slot]=(128+len(tiles[bank])//16)&255
            pixels=[]
            ring=planet=light=0
            for j in range(8):
                row=[]
                for i in range(8):
                    x,y=tx*8+i,ty*8+j
                    # Broken ink wash across the lower sky.
                    w=y+x*.46+6*sin(x*.09+y*.02)+3*sin(y*.24+x*.16)+1.8*sin(x*.42-y*.17)
                    cloud=abs(w-114)+rng.random()*4+abs(x-28)*.15
                    v=0
                    if cloud<20: v=1
                    if cloud<11 and sin(x*.1+y*.08)+rng.random()>.4: v=2
                    if 21<cloud<23 and rng.random()<.45: v=1
                    if 12<cloud<13 and x<81 and rng.random()<.35: v=2
                    if w<51 and sin(x*.12-y*.09)+sin(y*.29) > 1.45: v=1
                    v=max(v,stars.get((x,y),0))
                    dx,dy=x-111,y-40
                    u,t=dx*.914-dy*.406,dy*.914+dx*.406
                    d=sqrt(dx*dx+dy*dy)
                    if 26<d<31 and dx+dy<0:
                        v=max(v,1+int(d<28))
                    if d<=26:
                        planet+=1
                        z=sqrt(26**2-d*d)
                        a=(-dx*.82-dy*.56-z*.32)/26
                        h=t+.19*z+1.6*sin(u*.24+t*.22)+.7*sin(u*.53)
                        a+=.1*sin(h*.63)+.05*sin(h*1.5)
                        if 0<h%12<2: a+=.10
                        v=0 if a<-.44 else 1 if a<.0 else 2 if a<.48 else 3
                        if d>25: v=3 if dx+dy<0 else 2 if dx+dy<20 else 1
                        if d>23 and dx+dy>22 and a<-.44: v=1
                        if v==3: light+=1
                    rad=sqrt(u*u+(t*4.6)**2)
                    if (t>0 or d>26) and (31<rad<44 or 47<rad<49.8):
                        ring+=1
                        v=1 if rad<33 or rad>47 else 2 if rad<37 or rad>42 else 3
                        if rad>47 and x<94: v=2
                        if t<0: v=min(2,v)
                    row.append(v)
                pixels.append(row)
            pal=2 if not any(max(r)>=2 for r in pixels) else (1 if rng.random()<.48 else 0)
            if ty>=6 and tx<10: pal=4 if tx+ty<17 and (tx+ty)%4 else 0
            if planet: pal=6 if light>20 else 3
            if ring: pal=5
            attrs[slot]=pal+bank*8
            tiles[bank]+=tile(pixels)
    return tiles,ids,attrs

digits=['75557','26227','71747','71717','55711','74717','74757','71111','75757','75717']
hud=bytearray()
for glyph in digits:
    rows=[[0]*8 for _ in range(8)]
    for y,n in enumerate(glyph):
        for x in range(3):
            if int(n)&(4>>x):
                for c in (2*x+1,2*x+2):
                    rows[y+2][c]=1
                    rows[y+1][c]=3 if y<4 else 2
    # Index zero lets objects through even with CGB background priority.
    # Keep the score opaque when an enemy crosses behind the digits.
    hud+=tile([[v or 1 for v in row] for row in rows])
for icon in ['00000000 00300300 03222230 03222230 00322300 00033000 00000000 00000000',
             '00000000 00100100 01011010 01000010 00100100 00011000 00000000 00000000']:
    hud+=tile(icon.split())
# Sprite strips. Each column is one 8x16 object.
art=bytearray()
def strip(pic,mirror=False,pad=0):
    rows=pic.strip().replace('.','0').split()
    if mirror: rows=[r+r[::-1] for r in rows]
    assert len(set(map(len,rows)))==1 and len(rows[0])%8==0, rows
    rows=['0'*len(rows[0])]*pad+rows
    assert len(rows)<=16
    rows+=['0'*len(rows[0])]*(16-len(rows))
    for i in range(0,len(rows[0]),8):
        art.extend(tile([r[i:i+8] for r in rows]))
# Split wings and a separate amber cockpit.
strip("""
...........3
..........23
..........23
.........123
.....2...133
.....2..1332
....23..1321
....23.13211
.2.233133211
.2.332331333
231331213223
231321123113
332111132223
3211.1321.11
21....21....
1...........
""",True)
strip("""
...33...
..2332..
..2222..
..1221..
...11...
""",pad=5)
for flame in ['...33... ..2332.. ..2332.. ..1221.. ...22... ...11...', '..2332.. ..2332.. ..2332.. ..1221.. ...22... ...22... ...11... ...11...']:
    strip(flame)
# Forked hunters, drones and mantas.
strip("""
..11....
..221..1
..232122
.1232222
.2221221
12211211
121.1333
22..1233
2..12122
2..22.11
..12....
..2.....
""",True,2)
strip("""
...1....
..12...1
.122..12
.2311222
.2212233
12112311
121.2311
.21.1233
.12..122
..21..11
...2....
""",True,2)
strip("""
.2......
.21.....
.221..11
.2321122
..232222
..122111
.1221233
122.1223
21..1222
1..12211
...21..2
...1...1
""",True,2)
# Bolts and plasma.
strip('...33... ..2332.. ..2332.. ..2332.. ..2332.. ..1221.. ...22... ...11... ...11...',pad=3)
strip('..1111.. .122221. 12333321 12333321 12333321 12333321 .122221. ..1111..',pad=4)
for size in [2,5,7]:
    rows=[]
    for y in range(16):
        row=''
        for x in range(16):
            d=sqrt((x-7.5)**2+(y-7.5)**2)
            r=size*(1+.19*sin(x*17+y*29))
            row+=('0' if d>r+1 or (size>2 and d<r-2) else '2' if d>r else '3' if d>r-1.2 or size==2 else '1')
        rows.append(row)
    strip(' '.join(rows))
strip('...1.... ...1.... ...2.... .12321.. ...2.... ...1.... ...1....',pad=4)
strip('...1.... ...1.... ...2.... ...2.... ...3....',pad=5)
strip('.2...... .32..... .332.... .3332... .33332.. .3332... .332.... .32..... .2......',pad=3)
strip('...33... ..2332.. .233332. 23333332 .233332. ..2332.. ...33...',pad=4)
assert len(art)==24*32,len(art)
# Foreshorten one wing when banking.
banked='''
...........33...........
..........2332..........
..........2332..........
.........123321.........
.....2...133331.........
.....2..13322331........
....23..13211231..2.....
....23.1321111231.3.....
.2.23313321111233132....
.2.33233133333313332....
23133121322332231232....
231321123113311321132...
332111132223322231.21...
3211.1321.1111.121..1...
21....21........12......
1.......................
'''.split()
strip(' '.join(banked))
strip(' '.join(row[::-1] for row in banked))
# Large retry symbol with a hooked arrow.
strip('''
.....233332.....
...2333333332...
..2332....2332.3
.233........3333
.33..........333
233.........3333
232........33333
232.............
232.............
233..........332
.33..........33.
.233........332.
..2332....2332..
...2333333332...
.....233332.....
................
''')

# A salvage star. Green is reserved for things you can collect.
strip('''
...22...
..2332..
..2332..
22333322
23333332
.233332.
.233332.
.232232.
.21..12.
''',pad=3)
strip('...33... ..3223.. ..3223.. 33233233 32233223 .322223. .323323. .332233. .21..12.',pad=3)
assert len(art)==34*32

# A tiny two-pass SM83 emitter. Strings in the instruction stream are
# absolute addresses. A is the scratch register throughout the game.
rom=bytearray(32768)
pc=0x150
symbols={}
refs=[]
def label(name):
    assert name not in symbols,name
    symbols[name]=pc
def emit(*items):
    global pc
    for i in items:
        if isinstance(i,str):
            refs.append((pc,i))
            pc+=2
        elif isinstance(i,int):
            rom[pc]=i
            pc+=1
        else:
            rom[pc:pc+len(i)]=i
            pc+=len(i)
def word(x): return x.to_bytes(2,'little')
def load(addr): emit(0xfa,word(addr))
def save(addr): emit(0xea,word(addr))
def const(addr,n): emit(0x3e,n&255); save(addr)
def copy(dst,src): load(src); save(dst)
def adjust(addr,n): load(addr); emit(0xc6,n&255); save(addr)
def inc(addr): emit(0x21,word(addr),0x34)
def dec(addr): emit(0x21,word(addr),0x35)
def compare(addr,n): load(addr); emit(0xfe,n&255)
def test(addr): load(addr); emit(0xb7)
def mask(addr,n): load(addr); emit(0xe6,n)
def jp(dest,cond=''): emit({'':0xc3,'z':0xca,'nz':0xc2,'c':0xda,'nc':0xd2}[cond],dest)
def call(dest): emit(0xcd,dest)
# Use general-purpose VRAM DMA while the screen is off.
dma_refs=[]
def block(name,dest,n):
    assert not (dest|n)&15
    for offset in range(0,n,2048):
        dma_refs.append((pc,name,offset))
        port(0x51,0);port(0x52,0)
        port(0x53,((dest+offset)>>8)&31);port(0x54,(dest+offset)&255)
        port(0x55,min(2048,n-offset)//16-1)
def port(i,v): emit(0x3e,v,0xe0,i)
def sound(*pairs):
    for i,v in pairs: port(i,v)
def delta(x,y):
    load(y); emit(0x47); load(x); emit(0x90)
def miss(x,y,r,skip):
    delta(x,y);emit(0xc6,r,0xfe,2*r+1);jp(skip,'nc')
def lookup(table):
    emit(0x5f,0x16,0,0x21,table,0x19,0x7e)

mode,clock,keys,edge,x,y,life,guard,lo,hi,reload,gemX,level,gemY,random,delay,blastX,blastY,blast,drift,run,prev=range(0xc100,0xc116)
shine=0xc116
lasers=[0xc120+2*i for i in range(5)]
foes=[0xc140+8*i for i in range(5)]
plasma=[0xc170+3*i for i in range(5)]
dust=[0xc190+i*2 for i in range(9)]
# Main loop. Shadow OAM is built while the last frame is being shown.
label('boot')
emit(0xf3,0x31,word(0xdfff),0xaf,0xe0,0xff,0xe0,0x0f,0xe0,0x42,0xe0,0x43)
emit(0xf0,0x40,0xe6,128)
jp('dark','z')
label('waitLCD')
emit(0xf0,0x44,0xfe,144)
jp('waitLCD','c')
label('dark')
emit(0xaf,0xe0,0x40,0xe0,0x4f,0xe0,0x26)
sound((0x26,128),(0x24,0x77),(0x25,0xff))
tiles,ids,attrs=scenery()
for b in range(2):
    port(0x4f,b)
    block('sky'+str(b),0x8800,len(tiles[b]))
    block(('map','attributes')[b],0x9800,len(ids))
port(0x4f,0)
block('art',0x8000,len(art))
block('hud',0x9340,len(hud))
for p,n in [(0x68,'skyColors'),(0x6a,'objectColors')]:
    port(p,128)
    emit(0x21,n,0x06,64,0x2a,0xe0,p+1,0x05,0x20,0xfa)
emit(0x21,'dma',0x11,word(0xff80),0x01,word(10)); call('transfer')
emit(0xaf);save(keys);save(clock);save(mode)
call('reset')
call('draw')
call('show')
port(0x40,0x87)
label('loop')
label('visible')
emit(0xf0,0x44,0xfe,144);jp('visible','nc')
label('vblank')
emit(0xf0,0x44,0xfe,144);jp('vblank','c')
call('show')
inc(clock)
copy(prev,keys)
port(0,0x20)
emit(0xf0,0,0xf0,0,0xf0,0,0x2f,0xe6,15,0x47)
port(0,0x10)
emit(0xf0,0,0xf0,0,0xf0,0,0x2f,0xe6,15,0xcb,0x37,0xb0,0x47)
save(keys)
load(prev);emit(0x2f,0xa0);save(edge)
port(0,0x30)
compare(mode,1);jp('play','z')
test(delay);jp('accept','z')
dec(delay)
label('accept')
mask(edge,0xb0);jp('paint','z')
call('reset')
const(mode,1)
sound((0x16,0x80),(0x17,0x83),(0x18,0x42),(0x19,0x87))
label('play')
call('salvage')
call('pilot')
call('traffic')
label('paint')
call('draw')
jp('loop')
label('transfer')
emit(0x2a,0x12,0x13,0x0b,0x78,0xb1,0x20,0xf8,0xc9)
label('dma')
emit(0x3e,0xc0,0xe0,0x46,0x3e,40,0x3d,0x20,0xfd,0xc9)
label('show')
emit(0xcd,word(0xff80))
for i,addr in enumerate((hi,hi,lo,lo,None)):
    if addr:
        load(addr)
        if i%2==0:emit(0xcb,0x37)
        emit(0xe6,15,0xc6,52)
    else:emit(0x3e,52)
    save(0x9800+i)
for i in range(3):
    compare(life,i+1);emit(0x3e,62,0xce,0);save(0x9811+i)
emit(0xc9)
label('reset')
emit(0xaf,0x21,word(0xc106),0x06,0xfa,0x22,0x05,0x20,0xfc)
const(life,3);const(x,80);const(y,119);const(random,93)
for i,f in enumerate(foes):
    for j,k in enumerate([[22,49,0,30,119,68,0],[51,26,1,51,64,106,0],
                          [80,74,2,80,64,145,0],[109,26,1,109,0,182,0],
                          [138,49,0,130,55,208,0]][i]):
        const(f+j,k)
rng=Random(43)
for i,d in enumerate(dust):
    const(d,rng.randrange(4,156));const(d+1,rng.randrange(144))
emit(0xc9)
label('rand')
load(random);emit(0x87,0x30,0x02,0xee,0x1d); save(random);emit(0xc9)
# A manta's star drifts toward open space. One can be in play at once.
label('salvage')
test(gemY);emit(0xc8)
mask(run,1);jp('fall','nz')
load(drift);emit(0x47);load(gemX);emit(0x80);save(gemX)
label('fall')
mask(run,3);jp('checkStar','z')
inc(gemY)
label('checkStar')
compare(gemY,151);jp('remove','nc')
miss(x,gemX,11,'leave');miss(y,gemY,10,'leave')
load(lo);emit(0xc6,0x10,0x27);save(lo)
load(hi);emit(0xce,0,0x27);save(hi)
sound((0x16,0x80),(0x17,0xb3),(0x18,0xbc),(0x19,0x87))
const(shine,20)
compare(life,1);jp('remove','nz')
inc(life)
label('remove')
const(gemY,0)
label('leave')
emit(0xc9)
label('pilot')
inc(run);jp('sameSpeed','nz')
compare(level,12);jp('sameSpeed','nc')
inc(level)
label('sameSpeed')
test(guard);jp('vulnerable','z')
dec(guard)
label('vulnerable')
# Tap or hold A for rapid fire. Holding B narrows movement for dodging.
emit(0x06,2)
mask(keys,0x20);jp('fast','z')
emit(0x06,1)
label('fast')
for i,(addr,limit,positive) in enumerate([(x,149,1),(x,11,0),(y,15,0),(y,134,1)]):
    done='key'+str(i)
    mask(keys,1<<i);jp(done,'z')
    load(addr);emit(0x80 if positive else 0x90,0xfe,limit)
    emit(0x38 if positive else 0x30,2,0x3e,limit)
    save(addr)
    label(done)
for i,s in enumerate(lasers):
    test(s+1);jp('beam'+str(i),'z')
    emit(0xd6,4,0x30,1,0xaf);save(s+1)
    label('beam'+str(i))
test(reload);jp('armed','z')
dec(reload);emit(0xc9)
label('armed')
# A short pulse on launch also works with Start.
mask(keys,0x30);jp('shoot','nz')
mask(edge,0x80);emit(0xc8)
label('shoot')
for i,s in enumerate(lasers):
    test(s+1);jp('busy'+str(i),'nz')
    copy(s,x);load(y);emit(0xd6,10);save(s+1)
    const(reload,8)
    sound((0x10,0x1c),(0x11,0x40),(0x12,0x51),(0x13,0x98),(0x14,0x87))
    emit(0xc9)
    label('busy'+str(i))
emit(0xc9)
label('hurt')
test(guard);emit(0xc0)
const(guard,90)
sound((0x10,0x39),(0x11,0x80),(0x12,0xd4),(0x13,0xe0),(0x14,0x86),
      (0x20,0x3f),(0x21,0xc4),(0x22,0x55),(0x23,0x80))
dec(life);emit(0xc0)
const(mode,2);const(delay,18)
copy(blastX,x);copy(blastY,y);const(blast,12)
sound((0x21,0xf7),(0x22,0x65),(0x23,0x80))
emit(0xc9)
label('traffic')
for i,(f,b) in enumerate(zip(foes,plasma)):
    Y,T,X,P,F,S,W=range(f+1,f+8)
    name=lambda suffix:'e'+str(i)+suffix
    test(W);jp(name('move'),'z')
    dec(W);jp(name('bullet'),'nz')
    call('rand');emit(0xe6,3,0xfe,3,0x38,1,0xaf);save(T)
    call('rand');emit(0xe6,15,0xc6,26+23*i);save(X)
    call('rand');save(P)
    const(Y,1)
    call('rand');emit(0xe6,63,0xc6,28);save(F)
    label(name('move'))
    # Fractional fall with a side-to-side arc.
    load(level);emit(0x87,0x87,0x87,0xc6,91,0x47)
    load(T);emit(0x87,0x87,0x87,0x87,0x80,0x47)
    load(S);emit(0x80);save(S);jp(name('arc'),'nc')
    inc(Y)
    compare(Y,154);jp(name('passed'),'nc')
    label(name('arc'))
    inc(P)
    load(P)
    lookup('curve')
    emit(0x47);load(X);emit(0x80);save(f)
    compare(Y,10);jp(name('bullet'),'c')
    for j,s in enumerate(lasers):
        skip=name('miss'+str(j))
        test(s+1);jp(skip,'z')
        miss(s,f,8,skip);miss(s+1,Y,9,skip)
        const(s+1,0);jp(name('down'))
        label(skip)
    miss(x,f,10,name('fire'));miss(y,Y,9,name('fire'))
    call('hurt');test(life);emit(0xc8);jp(name('passed'))
    label(name('down'))
    copy(blastX,f);copy(blastY,Y);const(blast,12)
    compare(T,2);jp(name('points'),'nz')
    test(gemY);jp(name('points'),'nz')
    copy(gemX,f);copy(gemY,Y)
    compare(f,80);emit(0x3e,1,0x38,2,0x3e,255);save(drift)
    label(name('points'))
    load(T);emit(0x3c,0x47);load(lo);emit(0x80,0x27);save(lo)
    load(hi);emit(0xce,0,0x27);save(hi)
    sound((0x21,0x82),(0x22,0x33),(0x23,0x80),(0x16,0x80),(0x17,0x72))
    load(T);emit(0x87,0x87,0x87,0x87,0x87,0xc6,0x26,0xe0,0x18)
    port(0x19,0x87)
    label(name('passed'))
    const(Y,0)
    call('rand');emit(0xe6,31,0xc6,30);save(W)
    jp(name('bullet'))
    label(name('fire'))
    dec(F);jp(name('bullet'),'nz')
    load(level);emit(0x87,0x87,0x47,0x3e,93,0x90);save(F)
    test(b+1);jp(name('bullet'),'nz')
    compare(Y,104);jp(name('bullet'),'nc')
    copy(b,f);copy(b+1,Y)
    delta(x,f);emit(0xc6,12,0xfe,25)
    jp(name('direct'),'c')
    load(x);emit(0x21,word(f),0xbe,0x3e,1,0x30,2,0x3e,255)
    save(b+2)
    delta(x,f);emit(0xc6,39,0xfe,79)
    jp(name('bullet'),'c')
    load(b+2);emit(0x87);save(b+2)
    jp(name('bullet'))
    label(name('direct'))
    const(b+2,0)
    label(name('bullet'))
    test(b+1);jp(name('done'),'z')
    inc(b+1)
    mask(run,1);jp(name('drift'),'nz')
    mask(run,2);jp(name('step'),'z')
    mask(b+2,1);jp(name('drift'),'nz')
    label(name('step'))
    test(b+2);jp(name('drift'),'z')
    emit(0xe6,128,0x3e,1,0x28,2,0x3e,255,0x47)
    load(b);emit(0x80);save(b)
    label(name('drift'))
    compare(level,5);jp(name('hit'),'c')
    mask(run,1);jp(name('hit'),'nz')
    inc(b+1)
    label(name('hit'))
    compare(b+1,151);jp(name('clear'),'nc')
    miss(x,b,6,name('done'));miss(y,b+1,6,name('done'))
    call('hurt');test(life);emit(0xc8)
    label(name('clear'))
    const(b+1,0)
    label(name('done'))
emit(0xc9)
label('draw')
emit(0xaf,0x21,word(0xc000),0x06,160,0x22,0x05,0x20,0xfc)
def obj(n,X,Y,dx,dy,t,p):
    emit(0x21,word(0xc000+n*4))
    for v,k in [(Y,8+dy),(X,4+dx)]:
        load(v)
        if k:emit(0xc6,k&255)
        emit(0x22)
    for v in [t,p]:
        if isinstance(v,int):emit(0x36,v,0x23)
        else:v();emit(0x22)
compare(mode,2);jp('over','z')
mask(guard,7);emit(0xfe,6);jp('fleet','nc')
# Put the glass first in OAM so it catches the light over the hull.
obj(0,x,y,0,0,6,2)
for i in range(3):
    def tilt():
        mask(keys,3)
        lookup('bank'+str(i))
    obj(i+1,x,y,8*i-8,0,tilt,0)
def plume():
    mask(clock,2);emit(0xc6,8)
obj(4,x,y,0,14,plume,5)
test(mode);jp('fleet','nz')
mask(clock,32);jp('fleet','nz')
obj(5,x,y,-20,0,44,0)
obj(6,x,y,20,0,44,32)
jp('fleet')
label('over')
test(delay);jp('fleet','nz')
obj(5,x,y,-4,0,60,4)
obj(6,x,y,4,0,62,4)
jp('sparkle')
label('fleet')
test(gemY);jp('noStar','z')
def glint():mask(clock,8);emit(0xcb,0x3f,0xcb,0x3f,0xc6,64)
obj(12,gemX,gemY,0,0,glint,6)
label('noStar')
test(shine);jp('noShine','z')
dec(shine)
obj(39,x,y,0,-14,46,6)
label('noShine')
for i,(f,b,s) in enumerate(zip(foes,plasma,lasers)):
    for j,v in enumerate([b,s,f]):
        end='hide'+str(i)+str(j)
        test(v+1);jp(end,'z')
        if j<2:obj(7+i+6*j,v,v+1,0,0,26-2*j,4+j)
        else:
            for k in range(2):
                def kind():load(f+2);emit(0x87,0x87,0xc6,12+k*2)
                def ink():
                    compare(f+5,13)
                    emit(0x30,7)
                    mask(f+5,4)
                    emit(0x20,6)
                    load(f+2);emit(0x3c,0x18,2,0x3e,4)
                obj(18+2*i+k,v,v+1,k*8-4,0,kind,ink)
        label(end)
test(blast);jp('sparkle','z')
dec(blast)
for k in range(2):
    def burst():mask(blast,12);emit(0x47,0x3e,36+k*2,0x90)
    obj(28+k,blastX,blastY,k*8-4,0,burst,7)
label('sparkle')
for i,d in enumerate(dust):
    if i%3==0:
        mask(clock,1);jp('slow'+str(i),'z')
    adjust(d+1,1 if i%3!=2 else 2)
    compare(d+1,152);jp('slow'+str(i),'c')
    const(d+1,0)
    label('slow'+str(i))
    obj(30+i,d,d+1,0,0,42 if i%3==2 else 40,5)
emit(0xc9)
for i in list(range(5))+[17,18,19]:
    attrs[i]=135
pc=(pc+15)&~15
for n,data in [('sky0',tiles[0]),('sky1',tiles[1]),('map',ids),('attributes',attrs),
               ('art',art),('hud',hud),('skyColors',sky),('objectColors',inks),
               ('curve',bytes(round(18*sin(i*pi/64))&255 for i in range(256))),
               *[('bank'+str(j),bytes(2*j+k for k in (0,48,54,0))) for j in range(3)]]:
    label(n);emit(data)
assert pc<=32768
for at,n,offset in dma_refs:
    src=symbols[n]+offset
    rom[at+1]=src>>8
    rom[at+5]=src&255
for at,n in refs:
    rom[at:at+2]=word(symbols[n])
# ROM-only CGB. Keep the 48-byte boot image field empty.
rom[0x100:0x104]=bytes([0,0xc3,0x50,1])
rom[0x134:0x139]=b'ORBIT'
rom[0x143]=0xc0
rom[0x14a]=1
rom[0x14d]=(-sum(rom[0x134:0x14d])-25)&255
rom[0x14e:0x150]=(sum(rom)&65535).to_bytes(2,'big')
assert len(rom)==32768
Path('Orbit.gbc').write_bytes(rom)
print('Orbit.gbc |',len(rom),'bytes |',len(rom)-pc,'bytes free')
