"""Derived Gambatte sprite references. All inputs are in the v7.0 archive."""
from functools import lru_cache
from PIL import Image
from micro import startup


@lru_cache
def cutoff(root):
    # The reference exposes the clipped left edge of the registration
    # mark at OAM X=8. Fit every possible cutoff to every pixel of the
    # eight-by-eight cell, including the transparent portions.
    base = root / 'mealybug-tearoom-tests/ppu'
    rows = startup(base / 'm3_lcdc_obj_en_change.gb')[0x190:0x1a0:2]
    candidates = set(range(9))
    for variant in ('', '_variant'):
        with Image.open(base / f'm3_lcdc_obj_en_change{variant}_dmg_blob.png') as im:
            actual = im.crop((0, 64, 8, 72)).convert('RGB').tobytes()
        candidates &= {n for n in range(9) if actual == bytes(
            c for row in rows for x in range(8)
            for c in ([0] if x < n and row & (128 >> x) else [255])*3)}
    if len(candidates) != 1:
        raise ValueError(f'No unique cutoff in the reference pictures: {candidates}')
    return candidates.pop()


def group(rom):
    data = rom.read_bytes()
    delay = data.index(bytes.fromhex('3e95e27ae2'), 0x1000) - 0x1000
    assert 8 <= delay <= 16 and not any(data[0x1000:0x1000+delay])
    # Machine cycle of the LCDC disable relative to line start. The
    # uncompensated first line is one machine cycle later.
    off = -2 + 5 + 4 + delay + 2 + 2
    reference = cutoff(rom.parents[2])
    frame = bytearray(160*144)
    for y in range(16):
        # Express both writes in dots relative to the unimpeded X=0.
        # Reference pulse is at M=26 with one 11-dot fetch.
        disable = reference + 11 + 4*(off + (y == 0) - 26)
        enable = disable + 12
        start = y*160
        if enable <= 0:
            frame[start:start+8] = bytes([170])*8
            frame[start+8:start+12] = bytes([255])*4
        elif enable <= 4:
            frame[start+4:start+12] = bytes([255])*8
        elif disable > 11:
            # Sprite two starts four pixels later in the same tile.
            # Its fetch stalls the beam for another six dots.
            sent = disable - 11
            if sent > 4:
                sent = max(4, sent-6)
            frame[start:start+sent] = bytes([170])*sent
        # In the middle of the sweep the blanking interval suppresses
        # both objects. The tile map and BGP make the background black.
    return bytes(c for shade in frame for c in (shade,)*3)


def pulse_sequence(log):
    expected = ''.join(f'95{y:02x}97{y:02x}' for y in range(144))
    # Each entry is LCDC, LY, then one mode nibble. Check two full
    # sweeps, including transitions on lines that draw only black.
    return ''.join(log[i:i+4] for i in range(0, len(log), 5)).count(expected) >= 2
