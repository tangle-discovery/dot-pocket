"""Mooneye's two DMG register viewers. See README.md for timings."""


def divider(old):
    # Time starts at 0150 in machine cycles. The LY polling loops use
    # LDH (3), CP (2), JR NZ (3 or 2). LY changes to 1 at cycle 124.
    def wait(t, y):
        target = 124 + 114*(y - 1)
        return t + 3 + ((target - t - 3 + 7)//8)*8 + 2 + 2

    # Both versions load a 2032-byte font and print FF00, then CF 00 7E FF
    # before reading DIV. Each A-F digit adds a cycle over a decimal digit.
    if old:
        t = wait(wait(30, 0x89), 0x90) + 7
        t += 6+1+6+5+6+3+3+1+6+1 + 8192*10-1 + 4+4+4  # reset
        t += 6+3+3+3+6 + 2032*13-1 + 4+4  # font
        t += 3+4+1+4+1 + 2*(1+6+46)+2  # FF00
        t += 4*(2+6+46+2+4+1+2+4+1+2+2+3)+5+2  # four bytes, DIV read
    else:
        t = wait(74, 0x90) + 4+4
        t += 6+1+12+5+5+4+3+3+1+4+1 + 8192*12+7
        t += 6+3+3+3+4 + 2032*15+7
        t += 3+4+3+1+3+1+3+1 + 2*(1+6+49)+2
        t += 4*(2+6+49+2+1+2+1+2+2+3)+5+2
    return (0xac + (t-9)//64) & 255


def check(rom, pixels):
    # The pinned archive contains the DMG hardware table in its own ROM.
    suites = rom.parents[2]
    acceptance = suites / 'mooneye-test-suite/acceptance/boot_hwio-dmgABCmgb.gb'
    table = acceptance.read_bytes()[0x24f:0x24f + 16*9]
    expected = bytearray(b for j, b in enumerate(table) if j % 9)
    masks = table[::9]
    assert sum(m.bit_count() for m in masks) == 109
    expected[4] = divider('wilbertpol' in rom.parents[1].name)
    expected[0x40] = 0x11  # reset_screen, LCD off
    expected[0x44] = 0  # LY while disabled

    # Decode only exact DMG glyphs from the cartridge font at 4000.
    # Tile zero is blank. The font copy begins at 8010.
    data = rom.read_bytes()
    glyphs = {}
    for c in '0123456789ABCDEF':
        addr = 0x4000 + 16*(ord(c)-1)
        glyphs[bytes(0 if (lo | hi) & (128 >> x) else 255
                     for lo, hi in zip(data[addr:addr+16:2], data[addr+1:addr+16:2])
                     for x in range(8) for _ in range(3))] = c
    for y in range(16):
        text = ''
        for x in range(20):
            off = (y * 160 + x) * 24
            tile = b''.join(pixels[i:i+24] for i in range(off, off+8*480, 480))
            if tile not in glyphs:
                return f'Invalid hex glyph at column {x}, row {y}'
            text += glyphs[tile]
        if text[:4] != f'FF{8*y:02X}':
            return f'Wrong address {text[:4]} at row {y}'
        for x, byte in enumerate(bytes.fromhex(text[4:])):
            offset = 8*y + x
            if masks[y] & (128 >> x) and byte != expected[offset]:
                return f'FF{offset:02X} displays {byte:02X}, expected {expected[offset]:02X}'
    if pixels[128*480:] != b'\xff'*(16*480):
        return 'Stray pixels below register dump'
    return None
