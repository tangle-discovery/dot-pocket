#!/usr/bin/env python3
"""Run the pinned v7.0 ROM collection. The guest supplies every observation."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

from PIL import Image
import analyzer
import hwio
import micro
import sprites
from captures import CAPTURES, DMA

SITE = Path(__file__).resolve().parent.parent
PROBE = SITE / 'scorer/probe'
ZIP = 'game-boy-test-roms-v7.0.zip'
URL = 'https://github.com/c-sp/game-boy-test-roms/releases/download/v7.0/' + ZIP
DIGEST = 'b9a9d7a1075aa35a3d07c07c34974048672d8520dca9e07a50178f5860c3832c'
FRAME = 70224
HZ = 4194304
DMG, CGB = 'DMG-B', 'CGB-E'
FIB = '0305080d1522'
MASK = bytes(x & 248 for x in range(256))


def extract(folder, file):
    if not file:
        file = folder / ZIP
        subprocess.run(['curl', '--fail', '--retry', '3', '-sSL', URL, '-o', file], check=True)
    if hashlib.sha256(file.read_bytes()).hexdigest() != DIGEST:
        raise SystemExit(f'Unexpected archive. Need {ZIP}, SHA256 {DIGEST}')
    with zipfile.ZipFile(file) as archive:
        archive.extractall(folder)
    roms = sorted(p.relative_to(folder) for p in folder.rglob('*')
                  if p.suffix.lower() in ('.gb', '.gbc'))
    if len(roms) != 4510:
        raise SystemExit('Expected 4510 ROMs in the verified archive')
    return roms


@dataclass(frozen=True)
class Test:
    model: str
    oracle: str
    ticks: int = 15 * FRAME
    expected: str = ''
    stop: str = '-'
    mode: str = 'normal'
    keys: tuple = ()

    def args(self, rom):
        return [PROBE, rom, self.model, str(self.ticks), self.stop, self.mode, *self.keys]


def picture(rom, model, suffix='', frames=30, *, stop='-', mode='normal', keys=()):
    return Test(model, 'png', frames * FRAME, rom.stem + suffix + '.png', stop, mode, keys)


def registers(model, stop='40', seconds=10):
    return Test(model, 'registers', seconds * HZ, FIB, stop)


def presses(masks, interval=14, start=30):
    keys = []
    for i, mask in enumerate(masks):
        down = start + interval * i
        keys.extend((f'{down}:{mask}', f'{down + 5}:0'))
    return tuple(keys)


def gambatte(rom):
    tests = []
    if rom.stem in DMA:
        # Read the cartridge RAM the diagnostic actually exports. Retain
        # the unused high addresses in the full captured-byte comparison.
        return [Test(model,'DMA dump',30*FRAME,DMA[stem][1],mode='dump')
                for model,stem in [('CGB-C',rom.stem),(DMG,rom.stem+'_dmg08')]
                if stem in DMA]
    if rom.stem in ('jpadirq_1', 'jpadirq_2'):
        # Right, A, B. The second test selects only the button group.
        changes = ('18:1','23:0','34:16','45:0','61:32')
        values = ('00','01','02','03') if rom.stem == 'jpadirq_1' else ('00DF','00DF','01DF','02DD')
        return [Test('CGB-C', 'interrupt digits', n*FRAME, text,
                     mode='gambatte', keys=tuple(k for k in changes if int(k[:2]) < n))
                for n,text in zip((14,30,55,72),values)]
    if rom.stem == 'sram':
        return [Test('CGB-C','cart RAM',expected='01030307')]
    if rom.stem in ('cgb_objp_dumper', 'cgb_bgp_dumper'):
        expected = ('61e2885c5e4ccede6bbc6901bbcb03cf0334a32f29f483088e6598d53c351ad6' if rom.stem == 'cgb_objp_dumper'
                    else hashlib.sha256(bytes.fromhex('ff7f')*32).hexdigest())
        return [Test('CGB-C', 'palette dump', expected=expected, mode='dump')]
    if rom.stem + '_dmg08' in CAPTURES:
        return [Test(m, 'dump SHA256', 90 * FRAME, CAPTURES[rom.stem + suffix][1], mode='dump')
                for m, suffix in [(DMG, '_dmg08'), ('CGB-C', '_cgb')]]
    if rom.stem.endswith('_dmg08_cgb_blank'):
        # Both of these cartridges clear IE and then HALT. A failure would
        # advance to the STAT print routine. The remaining boot tiles vary.
        program = rom.read_bytes()[0x150:0x160]
        offset = program.index(bytes.fromhex('7600f041'))
        return [Test(m, 'HALT with IE=0', expected=f'{0x151 + offset:04x}', mode='halt')
                for m in (DMG, 'CGB-C')]
    # Match the tagged hardware names. Do not treat "_xout" as "_out".
    for tag, value in re.findall(r'_(dmg08_cgb04c|dmg08|cgb04c)_out(audio[01]|[A-Fa-f0-9]+)', rom.stem):
        for revision, model in [('dmg08', DMG), ('cgb04c', 'CGB-C')]:
            if revision in tag:
                if value.startswith('audio'):
                    tests.append(Test(model, 'audio', expected=value[-1], mode='audio'))
                else:
                    tests.append(Test(model, 'glyphs', expected=value.upper(), mode='gambatte'))
    if not tests:
        # Older, unqualified screenshots are taken as CGB, even when a
        # separate _dmg08 reference accompanies the same ROM.
        refs = [('_dmg08', DMG), ('_cgb04c', 'CGB-C'), ('', 'CGB-C')]
        for suffix, model in refs:
            case = picture(rom, model, suffix, 15, mode='gambatte')
            if (rom.parent / case.expected).is_file():
                tests.append(case)
    # Supply derived oracles only for unlabelled ROMs. Never override
    # a tagged output or reference picture.
    if not tests and rom.parent.name == 'sprites':
        if rom.stem == '11spritesPrLine_10xposA8':
            return [Test('CGB-C', 'ten objects', 15*FRAME, '11 OAM entries and white LCD', mode='bus')]
        if re.fullmatch('late_disable_group_image_[1-9]', rom.stem):
            return [Test(DMG, 'object pulse', 9*FRAME, 'two LCDC sweeps and all pixels', mode='lcd')]
        if re.fullmatch('late_disable_(sp00x18|scx5)_[12]', rom.stem):
            return [Test(DMG, 'glyphs', 15*FRAME, '0', mode='gambatte')]
    return tests or [Test('CGB-C' if rom.suffix == '.gbc' else DMG, 'unverified',
                          expected='No active output tag or reference image in v7.0')]


def blargg(rom):
    group = rom.parent.name if rom.parent.name in ('individual', 'rom_singles') else ''
    name = rom.parent.parent.name if group else rom.parent.name
    model = DMG if name in ('dmg_sound', 'oam_bug') else CGB
    if group == 'rom_singles':
        seconds = {'cgb_sound': 37, 'dmg_sound': 36, 'oam_bug': 21}.get(name, 4)
        return [Test(model, 'cart RAM', seconds * HZ, '00deb061', mode='signature')]
    if group == 'individual':
        return [Test(model, 'serial', 15 * HZ, 'Passed', mode='wire')]
    seconds = {'cgb_sound': 37, 'cpu_instrs': 31, 'halt_bug': 2, 'instr_timing': 1,
               'dmg_sound': 36, 'interrupt_time': 2, 'mem_timing': 3, 'mem_timing-2': 4,
               'oam_bug': 21}
    name = 'halt_bug' if rom.stem == 'halt_bug' else name
    suffix = {'cgb_sound': 'cgb', 'dmg_sound': 'dmg', 'interrupt_time': 'cgb',
              'oam_bug': 'dmg'}.get(name, 'dmg-cgb')
    if name in ('oam_bug', 'interrupt_time'):
        return [Test(m, 'png', seconds[name] * HZ, f'{rom.stem}-{tag}.png')
                for m,tag in [(DMG,'dmg'), (CGB,'cgb')]]
    return [Test(model, 'png', seconds[name] * HZ, f'{rom.stem}-{suffix}.png')]


def mooneye(rom, old):
    name = rom.stem
    if name == 'sprite_priority':
        return [picture(rom, DMG, '-dmg', 60), picture(rom, CGB, '-cgb', 60)]
    if name == 'mgb_oam_dma_halt_sprites':
        return [picture(rom, 'MGB', '_expected', 120)]
    if 'logic-analysis' in rom.parts:
        if name in ('read_timing', 'write_timing'):
            return [Test('SGB2', 'VCD address', 4 * FRAME, '83 cartridge clock slots', mode='pins:3fff')]
        if name == 'simple_scx':
            return [Test('SGB', 'VCD LCD', 16 * FRAME, '159 dot steps, 456 dots per line, HBlank bus and checkerboard',
                         mode='pins:01ac:8')]
    if name == 'dump_boot_hwio':
        return [Test(DMG, 'DMG register viewer', 16 * FRAME, '109 fixed bytes and full hex screen')]
    if 'utils' in rom.parts:
        return [Test(DMG, 'unverified', expected='A boot ROM dump requires firmware. This machine starts at cartridge entry.')]
    if name.endswith('-dmg0'):
        return [registers('DMG-0', seconds=120)]
    tag = name.split('-')[-1]
    model = {'C': CGB, 'cgb': CGB, 'cgb0': 'CGB-0', 'cgbABCDE': CGB, 'A': 'AGB-A',
             'S': 'SGB', 'sgb': 'SGB', 'sgb2': 'SGB2', 'mgb': 'MGB'}.get(tag, DMG)
    return [registers(model, 'ed' if old else '40', 120)]


def age(rom):
    def variants(tag):
        if 'dmgC' in tag:
            yield 'DMG-blob'
        for m in re.findall(r'(?:cgb|ncm)([BCE]+)', tag):
            yield 'CGB-' + m[-1]
    if rom.stem.startswith('m3-'):
        tests = []
        for png in sorted(rom.parent.glob(rom.stem + '-*.png')):
            tag = png.stem[len(rom.stem) + 1:]
            if '-' not in tag:
                for model in variants(tag):
                    tests.append(picture(rom, model, '-' + tag, 300, stop='40'))
        return tests
    return [registers(model) for model in variants(rom.stem)]


MICRO_BYTES = {
    '000-oam_lock': ('8000', 'ff'), '000-write_to_x8000': ('8000', '55'),
    '001-vram_unlocked': ('8000', '55'), '002-vram_locked': ('8000', '84'),
    '004-tima_boot_phase': ('8000', '55'), '004-tima_cycle_timer': ('8000', '55'),
    'mode2_stat_int_to_oam_unlock': ('8000', 'ff'), 'poweron': ('8000', '80'),
    'ppu_spritex_vs_scx': ('8000', '55'), 'cpu_bus_1': ('FF80', '55'),
    'wave_write_to_0xC003': ('C003', '55')
}
MICRO_MANUAL = {
    'dma_basic': 'VRAM DMA overlaps LCD reads. No hardware OAM dump resolves the bus conflicts.',
    'ppu_scx_vs_bgp': 'No hardware picture resolves the fine-scroll change during the first fetch.',
    'temp': 'One NOP followed by padding. No result to check.'
}


def cases(rom, suite):
    name = rom.stem
    if suite == 'gambatte':
        return gambatte(rom)
    if suite == 'gbmicrotest':
        # A small set of early cartridges predate test_end2. See README.
        if name in MICRO_BYTES:
            address, value = MICRO_BYTES[name]
            frames = 600 if name == 'ppu_spritex_vs_scx' else 4
            return [Test(DMG, address, frames * FRAME, value, mode='bus')]
        if name in ('500-scx-timing', 'minimal'):
            # See the independent interrupt and TIMA derivation in README.md.
            reads = bytes(1 + (cycle - 137)//4 for cycle in (203, 206, 209, 212))
            expected = f'{reads.hex()} / {sum(reads):02x}'
            return [Test(DMG, 'TIMA and 8000', 4 * FRAME, expected, mode='bus')]
        if name == '400-dma':
            return [Test(DMG, 'OAM', 4 * FRAME, 'ROM[0200:02a0]', mode='bus')]
        if name in ('007-lcd_on_stat', 'ly_while_lcd_off', 'lcdon_write_timing'):
            return [Test(DMG, 'write and read 8000', 4 * FRAME, '00/00', mode='bus')]
        if name == 'flood_vram':
            return [Test(DMG, 'VRAM SHA256', 6 * FRAME, micro.flooded(rom), mode='vram')]
        if name in ('800-ppu-latch-scx', '801-ppu-latch-scy', 'oam_sprite_trashing', 'ppu_wx_early'):
            return [Test(DMG, 'DMG pattern', 4 * FRAME, 'all pixels')]
        if name in ('802-ppu-latch-tileselect', '803-ppu-latch-bgdisplay', 'ppu_win_vs_wx'):
            return [Test(DMG, 'LCDC pattern', 4 * FRAME, 'register toggles and all pixels', mode='lcd')]
        if name == 'ppu_sprite_testbench':
            return [Test(DMG, 'hidden sprites', 4 * FRAME, '1000010010000100 and white LCD', mode='bus')]
        if name == 'toggle_lcdc':
            return [Test(DMG, 'LCDC LY mode', FRAME, '8000100000' + '8000000000'*7, mode='lcd')]
        if name == 'audio_testbench':
            return [Test(model, 'channel 4', 15 * FRAME, '7-bit sequence at 3584 dots', mode='channels')
                    for model in (DMG, CGB)]
        if name in MICRO_MANUAL:
            return [Test(DMG, 'unverified', 4 * FRAME, MICRO_MANUAL[name])]
        frames = 24 if name.endswith('is_if_set_during_ime0') else 2
        return [Test(DMG, 'FF82', frames * FRAME, '01')]
    if suite == 'blargg':
        return blargg(rom)
    if suite.startswith('mooneye-test-suite'):
        return mooneye(rom, suite.endswith('wilbertpol'))
    if suite == 'same-suite':
        tag = name.split('-')[-1]
        model = {'cgb0B': 'CGB-B', 'cgb0': 'CGB-0', 'cgbB': 'CGB-B',
                 'cgb0BC': 'CGB-C', 'A': 'AGB-A'}.get(tag, CGB)
        return [registers('SGB' if 'sgb' in rom.parts else model)]
    if suite == 'age-test-roms':
        return age(rom)
    if suite == 'mealybug-tearoom-tests':
        if name == 'win_without_bg':
            return [Test(DMG, 'window counters', 10 * FRAME, '21 1F, OAM and all pixels', mode='bus')]
        if rom.parent.name in ('dma', 'mbc'):
            return [registers(CGB, seconds=30)]
        tests = []
        for suffix, model in [('_dmg_b', DMG), ('_dmg_blob', 'DMG-blob'),
                              ('_cgb_c', 'CGB-C'), ('_cgb_d', 'CGB-D')]:
            case = picture(rom, model, suffix, 300, stop='40')
            if (rom.parent / case.expected).is_file():
                tests.append(case)
        return tests or [Test(CGB, 'unverified', 120 * FRAME, 'No matching v7.0 image')]
    if suite in ('cgb-acid-hell', 'cgb-acid2'):
        return [picture(rom, CGB, '', 300, stop='40')]
    if suite == 'dmg-acid2':
        return [picture(rom, DMG, '-dmg', 300, stop='40'),
                picture(rom, CGB, '-cgb', 300, stop='40')]
    if suite in ('mbc3-tester', 'strikethrough'):
        frames = 120 if suite == 'mbc3-tester' else 40
        return [picture(rom, DMG, '-dmg', frames), picture(rom, CGB, '-cgb', frames)]
    if suite == 'bully':
        return [picture(rom, CGB)]
    if suite == 'turtle-tests':
        return [picture(rom, DMG)]
    if suite == 'rtc3test':
        return [picture(rom, model, f'-{test}-{tag}', 60 * (seconds + 2), keys=presses([8]*i + [16]))
                for model,tag in [(DMG,'dmg'), (CGB,'cgb')]
                for i, (test, seconds) in enumerate([('basic-tests', 13), ('range-tests', 8),
                                                     ('sub-second-writes', 26)])]
    if suite == 'little-things-gb':
        if name == 'firstwhite':
            return [picture(rom, DMG, '-dmg-cgb')]
        # A fractional interval deliberately varies the scanline of each input.
        return [picture(rom, model, tag, 480, keys=presses([1 << i for i in range(8)], 14.375))
                for model,tag in [(DMG,'-dmg'), (CGB,'-cgb')]]
    if suite == 'scribbltests':
        if name == 'statcount-auto':
            return [Test('MGB', 'png', 270 * FRAME, 'statcount_auto-cgb-dmg.png')]
        if name in ('lycscx', 'lycscy'):
            return [picture(rom, 'MGB', '-cgb-dmg', 10)]
        if name in ('palettely', 'scxly'):
            return [picture(rom, 'MGB', '-dmg', 10), picture(rom, 'CGB-D', '-cgb', 10)]
        # Reference images linked from the upstream README but absent from the ZIP.
        # See supplemental.py to recompute these normalized 160x144 RGB hashes.
        if name == 'statcount':
            return [Test('MGB', 'screen SHA256', 60 * FRAME,
                         '47eee7cde246e1b1bdcea026d58fea70b065a09ae8591e0a6c6ac3a5aa7c3393',
                         keys=presses([8, 128]))]
        if name == 'winpos':
            return [Test('MGB', 'screen SHA256', 180 * FRAME,
                         'dc4b2155bfbe8e4255c78fa367e179d302702400de697b199fb39416a26e2efa',
                         keys=('10:1', '64:8', '160:0'))]
        # First, near-middle and last GIF frames. The phase relative to
        # startup is inferred from cloud and ripple position, then fixed.
        if name == 'fairylake':
            timings = [
                (253, 'cd91ce82ee5bf69de6a4e94a5cfaf3634b45474cad9dd6ffe66e1b257ebfdfdb'),
                (647, 'f06fd7071f2db5491de5326727fcb8dd9be26d99ff56013c0d47d503439acb23'),
                (1052, '61dd809b267a090ae2724aba81438da01818460623b3c122700f52702ca668ad')
            ]
            return [Test(model, 'screen SHA256', (tick + offset) * FRAME, digest)
                    for model, offset in [('MGB', 1), ('CGB-D', 0)] for tick, digest in timings]
    raise ValueError(f'Unknown suite {suite}')


def load_font(folder):
    # This tagged test includes all 16 glyphs, unlike the decimal-only ROMs.
    data = (folder / 'gambatte/tima/tc00_late_tc01_8_dmg08_cgb04c_outFF.gbc').read_bytes()
    font = data[0x7a00:0x7b00]
    if hashlib.sha256(font).hexdigest() != '09030274f3dcb641da07f726516451b8c6a3be42579f0c205656106a895b4fb2':
        raise SystemExit('Gambatte reference glyph data changed')
    table = {}
    for i in range(16):
        rows = font[i*16:i*16+16:2]
        key = b''.join(b'\0'*3 if b & (128 >> x) else b'\xf8'*3 for b in rows for x in range(8))
        table[key] = f'{i:X}'
    return table


def read_screen(pixels, count, font):
    result = ''
    for x in range(count):
        tile = b''.join(pixels[(y*160+x*8)*3:(y*160+x*8+8)*3] for y in range(8))
        result += font.get(tile.translate(MASK), '?')
    return result


def compare(reference, pixels, case):
    with Image.open(reference) as image:
        if image.size != (160, 144):
            raise ValueError('Expected a 160 by 144 reference')
        expected = image.convert('RGB').tobytes()
    if case.mode == 'gambatte':
        pixels, expected = pixels.translate(MASK), expected.translate(MASK)
    if reference.name == 'mgb_oam_dma_halt_sprites_expected.png':
        # Upstream Pocket grayscale uses 176 and 104 as its middle shades.
        expected = expected.translate(bytes.maketrans(bytes([176, 104]), bytes([170, 85])))
    if reference.name == 'scxly-cgb.png':
        # The v7.0 image uses a two-color green LCD palette.
        expected = expected.replace(bytes.fromhex('0f380f'), bytes(3))
        expected = expected.replace(bytes.fromhex('98c00f'), bytes([255])*3)
    if reference.name == 'mbc3-tester-cgb.png':
        # The PNG's light shade differs from its accompanying palette specification.
        expected = expected.replace(bytes.fromhex('7bff4a'), bytes.fromhex('7bff31'))
    if reference.name == 'oam_bug-cgb.png':
        # This screenshot stores RGB555 white as 31 << 3, unlike the
        # bit replication described in the collection's instructions.
        expected = expected.replace(bytes([248])*3, bytes([255])*3)
    if reference.name == 'oam_bug-dmg.png':
        # Its last scanline has white pixels stored as 253 or 254.
        expected = expected.translate(bytes.maketrans(bytes([253, 254]), bytes([255, 255])))
    return compare_pixels(expected, pixels, reference.name)


def compare_pixels(expected, pixels, reference_name):
    if pixels == expected:
        return 'all pixels', None
    offsets = [i for i in range(0, len(pixels), 3) if pixels[i:i+3] != expected[i:i+3]]
    i = offsets[0]
    return f'{len(offsets)} mismatches', (
        f'{len(offsets)} pixels differ from {reference_name}. First at ({i//3%160},{i//480}) '
        f'got #{pixels[i:i+3].hex()}, expected #{expected[i:i+3].hex()}')


def evaluate(rom, case, font, record, pixels):
    reason = None
    key = case.oracle
    if key in ('png', 'glyphs', 'screen SHA256', 'DMG pattern', 'LCDC pattern', 'hidden sprites') and not record['frames']:
        return 'no frame', 'No completed frame before observation'
    if key == 'png':
        value, reason = compare(rom.parent / case.expected, pixels, case)
    elif key in ('VCD address', 'VCD LCD'):
        mismatch = analyzer.check(rom.stem, record, pixels)
        return ('different' if mismatch else case.expected), mismatch
    elif key == 'LCDC pattern':
        value, mismatch = compare_pixels(micro.frame(rom), pixels, 'derived DMG frame')
        if mismatch:
            return value, mismatch
        if not micro.toggles(rom, record['lcd']):
            return 'missing transitions', 'LCDC changes differ from the expected per-line sequence'
        return case.expected, None
    elif key == 'ten objects':
        oam = '10a80000'*10 + '10540100'
        if record['oam'][:88] != oam or record['pc'] != 0x1d3 or not record['frames']:
            return 'incomplete', 'Expected eleven configured objects and the final JR loop'
        value, mismatch = compare_pixels(b'\xff'*69120, pixels, 'white CGB background')
        return (value, mismatch) if mismatch else (case.expected, None)
    elif key == 'object pulse':
        if not record['frames'] or not sprites.pulse_sequence(record['lcd']):
            return 'incomplete', 'Expected LCDC 95 and 97 on every line of two full sweeps'
        value, mismatch = compare_pixels(sprites.group(rom), pixels, 'derived sprite frame')
        return (value, mismatch) if mismatch else (case.expected, None)
    elif key == 'DMG register viewer':
        mismatch = hwio.check(rom, pixels)
        return ('different' if mismatch else case.expected), mismatch
    elif key == 'window counters':
        oam, frame = micro.window_counters(rom)
        actual = bytes.fromhex(record['oam'])
        if actual != oam:
            return actual[2:16:4].hex(), 'Expected DMG counters 21 and 1F and a complete sprite transfer'
        value, mismatch = compare_pixels(frame, pixels, 'derived DMG frame')
        return (value, mismatch) if mismatch else (case.expected, None)
    elif key == 'DMG pattern':
        return compare_pixels(micro.frame(rom), pixels, 'derived DMG frame')
    elif key == 'TIMA and 8000':
        value = f"{record['tima']} / {record['8000']}"
    elif key == 'write and read 8000':
        written = 'none' if record['tileWrite'] == -1 else f"{record['tileWrite']:02x}"
        value = f"{written}/{record['8000']}"
    elif key == 'VRAM SHA256':
        value = hashlib.sha256(bytes.fromhex(record['vram'])).hexdigest()
    elif key == 'LCDC LY mode':
        value = record['lcd']
    elif key == 'hidden sprites':
        value = record['oam'][:16] + (' and white LCD' if pixels == b'\xff'*69120 else ' and visible ink')
    elif key == 'channel 4':
        sequence = record['ch4']
        if len(sequence) != case.ticks // 64:
            return 'incomplete', 'Missing channel samples'
        value = case.expected if micro.noise(sequence, case.model == DMG) else 'different sequence or rate'
    elif key == 'registers':
        value = record['reg']
    elif key == 'palette dump':
        value = hashlib.sha256(bytes.fromhex(record['dump'])[:64]).hexdigest()
    elif key in ('glyphs','interrupt digits'):
        value = read_screen(pixels, len(case.expected), font)
    elif key == 'audio':
        if record['samples'] < 35112:
            return 'no audio frame', 'Fewer than 35112 stereo samples observed'
        value = str(int(record['audioChanges'] != 0))
    elif key == 'FF82':
        value = f"{record['ff82']:02x}"
    elif key in ('8000', 'FF80', 'C003'):
        value = record[key]
    elif key == 'OAM':
        value = case.expected if bytes.fromhex(record['oam']) == rom.read_bytes()[0x200:0x2a0] else 'incorrect DMA'
    elif key == 'screen SHA256':
        if rom.stem == 'fairylake' and case.model == 'CGB-D':
            # Convert both DMG compatibility palettes to the reference
            # indices. Reject any undeclared colour.
            shades = {bytes.fromhex(code): level for level, codes in [
                (0, ['000000']), (85, ['0063c6', '943939']),
                (170, ['7bff31', 'ff8484']), (255, ['ffffff'])
            ] for code in codes}
            if any(pixels[i:i+3] not in shades for i in range(0, len(pixels), 3)):
                return 'unknown', 'Unexpected compatibility shade'
            pixels = b''.join(bytes([shades[pixels[i:i+3]]])*3 for i in range(0, len(pixels), 3))
        value = hashlib.sha256(pixels).hexdigest()
        if rom.stem == 'fairylake' and value != case.expected:
            return value, f'GIF differs at frame interval {case.ticks // FRAME}. See scorer/README.md'
    elif key == 'cart RAM':
        value = record['ram'] or 'no RAM'
    elif key == 'serial':
        wire = bytes.fromhex(record['wire']).strip().splitlines()
        value = wire[-1].decode('ascii', 'replace')[:60] if wire else 'no bytes'
    elif key == 'HALT with IE=0':
        value = f"{record['pc']:04x}" if record['halted'] and record['ie'] == 0 else 'CPU awake or interrupt enabled'
    elif key == 'DMA dump':
        size, _, first = DMA[rom.stem + ('_dmg08' if case.model == DMG else '')]
        data = bytes.fromhex(record['dump'])[:size]
        value = hashlib.sha256(data).hexdigest()
        if value != case.expected:
            where = 'First 160 bytes match. Later bytes differ' if hashlib.sha256(data[:160]).hexdigest() == first else 'First 160 bytes differ'
            return value, f'{where} in {size}-byte {rom.stem} capture'
    elif key == 'dump SHA256':
        size = CAPTURES[rom.stem + ('_dmg08' if case.model == DMG else '_cgb')][0]
        data = bytes.fromhex(record['dump'])[:size]
        value = hashlib.sha256(data).hexdigest()
        if value != case.expected:
            return value, f'{size}-byte cartridge RAM differs from {rom.stem} diagnostic capture'
    elif key == 'unverified':
        return 'unverified', case.expected
    else:
        raise ValueError(key)
    if key != 'png' and value != case.expected:
        reason = f'{key} yielded {value}, expected {case.expected}'
    if key == 'cart RAM' and value == '80deb061':
        reason = 'Still busy at A000 at the suite deadline'
        if rom.name == '7-timing_effect.gb':
            reason += '. Guest text crosses BFFF into executable RAM, see scorer/oam_trace.py'
    if case.stop != '-' and not record['stop']:
        reason = f"Opcode {case.stop} not reached after {record['ticks']} dots, PC={record['pc']:04x}"
    return value, reason


def run_case(rom, case, font, save):
    result = dict(model=case.model, oracle=case.oracle, expect=case.expected)
    try:
        process = subprocess.run(case.args(rom), stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, timeout=240, check=True)
        header, pixels = process.stdout.split(b'\n', 1)
        record = json.loads(header)
        if len(pixels) != 160 * 144 * 3 or record['ticks'] <= 0:
            raise ValueError('Incomplete measurement')
        result['dots'] = record['ticks']
        value, reason = evaluate(rom, case, font, record, pixels)
        result['got'] = value
        if case.oracle == 'audio':
            result['otherSamples'] = record['audioChanges']
        if save:
            ident = f"{case.model}-{case.expected if case.oracle == 'png' else rom.name + '.png'}"
            Image.frombytes('RGB', (160, 144), pixels).save(save / ident)
    except subprocess.TimeoutExpired:
        reason = 'Probe timed out after 240 seconds'
    except subprocess.CalledProcessError as e:
        reason = f'Probe exited with code {e.returncode}'
    except (ValueError, KeyError):
        reason = 'Corrupt measurement from native probe'
    result['pass'] = reason is None
    if reason:
        result['why'] = reason
    return result


def run_rom(folder, name, font, save=None):
    rom = folder / name
    tests = cases(rom, name.parts[0])
    if not tests:
        raise ValueError(f'No planned execution for {name}')
    if save:
        save = save / name
        save.mkdir(parents=True, exist_ok=True)
    checks = [run_case(rom, case, font, save) for case in tests]
    failures = [c for c in checks if not c['pass']]
    models = ','.join(dict.fromkeys(c['model'] for c in checks))
    row = dict(rom=str(name), suite=name.parts[0], model=models, checks=checks)
    row['pass'] = not failures
    if failures:
        row['why'] = ' / '.join(c['model'] + ' ' + c['why'] for c in failures)
    return row


def summary(rows):
    lines = [f'{ZIP} SHA256 {DIGEST}', 'All checks must pass for a ROM to pass.']
    count = sum(r['pass'] for r in rows)
    checks = [check for r in rows for check in r['checks']]
    for suite in sorted({r['suite'] for r in rows}):
        group = [r for r in rows if r['suite'] == suite]
        lines.append(f"{suite:32} {sum(r['pass'] for r in group):4} / {len(group):4}")
    lines += [f"{sum(c['pass'] for c in checks)} / {len(checks)} individual checks",
              f"{sum(c['oracle'] == 'unverified' for c in checks)} unverified (counted as failures)",
              f'{count} / {len(rows)} ROMs passed']
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zip', type=Path, help='use an already downloaded archive')
    parser.add_argument('--jobs', type=int, default=min(4, os.cpu_count() or 1))
    parser.add_argument('--match', help='substring filter, prints rows without overwriting score.json')
    parser.add_argument('--save', type=Path, help='write observed frames into a local folder')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        roms = extract(root, args.zip)
        font = load_font(root)
        if args.match:
            roms = [x for x in roms if args.match in str(x)]
            if not roms:
                raise SystemExit('No matching ROMs')
        rows = []
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            futures = [pool.submit(run_rom, root, x, font, args.save) for x in roms]
            for f in as_completed(futures):
                row = f.result()
                rows.append(row)
                if args.match:
                    print(json.dumps(row), flush=True)
                elif sys.stderr.isatty() and len(rows) % 100 == 0:
                    print(f'\r{len(rows)} of {len(roms)} ROMs', end='', file=sys.stderr)
        rows.sort(key=lambda r: r['rom'])
        log = summary(rows)
        if not args.match:
            if sys.stderr.isatty():
                print(file=sys.stderr)
            output = SITE / 'score.json'
            temporary = output.with_suffix('.tmp')
            temporary.write_text('[\n' + ',\n'.join(json.dumps(row, separators=(',', ':')) for row in rows) + '\n]\n')
            temporary.replace(output)
            (SITE / 'log.txt').write_text(log)
        print(log, end='')


if __name__ == '__main__':
    main()
