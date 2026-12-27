"""Expected data derived from the cartridges and published DMG observations.

No emulator input. See README.md for timing, references and assumptions.
"""
from hashlib import sha256
import scy


def startup(rom):
    # Unpack the header into doubled pixels in plane 0. The initial tilemap
    # spans two rows of twelve tiles and a registration mark. Mark pattern
    # from SameBoy's dmg_boot.asm (Expat, see core/NOTICE.b64).
    vram = bytearray(8192)
    for n, byte in enumerate(rom.read_bytes()[0x104:0x134].hex()):
        bits = f'{int(byte,16):04b}'
        row = int(''.join(b*2 for b in bits), 2)
        vram[16 + n*4:20 + n*4] = bytes([row, 0, row, 0])
    vram[0x190:0x1a0:2] = bytes.fromhex('3c42b9a5b9a5423c')
    vram[0x1904:0x1911] = bytes(range(1, 13)) + b'\x19'
    vram[0x1924:0x1930] = bytes(range(13, 25))
    return vram


def flooded(rom):
    # Timing in M-cycles relative to the data phase of the poweron_vram
    # tests' first absolute load. No objects, window, or fine scroll.
    vram = startup(rom)
    for i in range(len(vram)):
        phase = (6 + i * 9) % (154 * 114)
        if phase >= 144 * 114 + 7 or not 27 <= phase % 114 <= 69:
            vram[i] = 255
    return sha256(vram).hexdigest()


def frame(rom):
    white = bytearray([255]) * (160 * 144)
    if rom.stem == 'oam_sprite_trashing':
        # DELAY 7 removes the right square on DMG. Sprite 0 remains at
        # OAM (56,84), which is LCD (48,68).
        for y in range(68, 76):
            white[160*y+48:160*y+56] = bytes(8)
    elif rom.stem == 'ppu_win_vs_wx':
        # Calibrate against Mealybug's DMG-B window sweep. The later
        # disable and restore move the two edges by 40 and 52 dots.
        white[:160] = bytes(160)
        for y in range(1, 144):
            start = (y - 1) - 7
            if 28 + 40 < start <= 36 + 52:
                continue
            end = 160
            if start <= 28 + 40:
                # Hold the last fetched tile through its final pixel.
                end = start + 8
                while end < 31 + 40:
                    end += 8
            left = max(start, 0)
            white[160*y+left:160*y+end] = bytes(end-left)
    elif rom.stem == 'ppu_wx_early':
        # WX restored to 30 before the comparator reaches pixel 23.
        return (bytes([85])*23*3 + bytes([170])*(160-23)*3) * 144
    else:
        # load_box fills the middle 6 rows of tile 0, both planes, with
        # 0x7e. Power-on palette FC makes all nonzero color indices black.
        vram = startup(rom)
        vram[2:14] = bytes([0x7e]) * 12
        horizontal = rom.stem == '800-ppu-latch-scx'
        shifts = scy.offsets(rom.parents[1]) if rom.stem == '801-ppu-latch-scy' else []
        for y in range(144):
            for x in range(160):
                # SCX returns to zero after the four dropped pixels. The
                # pixel adder then sees x=4 on the next fetch, selecting
                # tile 0 a second time (see the p26 carry chain).
                u = x + (4 if x < 4 else -4) if horizontal else x
                column = u//8
                dy, low, high = shifts[column] if column < len(shifts) else (0, 0, 0)
                # After the fourth tile, source data comes from the
                # blank signed tile set. Test 803 re-enables the BG by
                # the first visible pixel, so it uses the ordinary map.
                if rom.stem == '802-ppu-latch-tileselect' and x >= 32:
                    continue
                tile = vram[0x1800 + ((y + dy)//8)*32 + column]
                lo = vram[16*tile + 2*((y + low) % 8)]
                hi = vram[16*tile + 2*((y + high) % 8) + 1]
                if (lo | hi) & (128 >> (u % 8)):
                    white[y*160+x] = 0
    return bytes(c for shade in white for c in (shade,)*3)


def noise(samples, dmg):
    # FF22 = 5F. Divider 7, shift 5 gives 3584 dots per short-LFSR clock.
    # 64 dots between observations. The 53-M-cycle trigger in this test
    # completes before the fourth sample. Allow one tick of phase at trigger.
    per_bit = 3584 // 64
    # On DMG the JOTO latch is reset too. The first rising edge
    # shifts an extra zero before the first falling edge latches feedback.
    seq = '0' * (3 + (per_bit if dmg else 0))
    reg = 0
    for _ in range(2 + len(samples) // per_bit):
        seq += ('f' if reg & 1 else '0') * per_bit
        feedback = int((reg & 3) in (0, 3))
        reg = (reg >> 1) | (feedback << 6)
    return len(samples) >= per_bit * 127 and 0 <= seq.find(samples) < per_bit


def toggles(rom, changes):
    # A matching static background alone would miss a lost LCDC write.
    if rom.stem == 'ppu_win_vs_wx':
        settings = ('d3', 3, 'f3', 3)
        first = 1
    else:
        settings = ('91', 2, '81', 3) if rom.stem.startswith('802-') else ('90', 2, '91', 3)
        first = 0
    a, mode1, b, mode2 = settings
    expected = ''.join(f'{a}{y:02x}{mode1}{b}{y:02x}{mode2}' for y in range(first, 144))
    return any(changes.startswith(expected, i) for i in range(0, len(changes), 5))


def window_counters(rom):
    """Mealybug win_without_bg. No reference image. See README.md."""
    data = rom.read_bytes()
    # HBlank to LY increment on DMG, minus IRQ entry, two JR instructions,
    # EI, LD A,n, LDH [n],A and XOR A. The window costs six dots at LY=80h.
    overhead = 5 + 3 + 3 + 1 + 2 + 3 + 1
    result = f'{51 - overhead:02X}{49 - overhead:02X}'.encode()
    # Offsets in the v7.0 ROM for sprites and oldskooloutlinethick_tile_data.
    oam = bytearray(data[0x1fa:0x1fa+160])
    assert oam[2:16:4] == b'????'
    oam[2:16:4] = result
    frame = bytearray([255]) * (160 * 144)
    for i in range(0, 60, 4):
        oy, ox, glyph, _ = oam[i:i+4]
        for row in range(8):
            addr = 0x4000 + 16*glyph + 2*row
            lo, hi = data[addr:addr+2]
            for col in range(8):
                bit = 7 - col
                shade = ((lo >> bit) & 1) + 2*((hi >> bit) & 1)
                frame[(oy-16+row)*160 + ox-8+col] = (255, 170, 255, 0)[shade]
    return oam, bytes(c for shade in frame for c in (shade,)*3)
