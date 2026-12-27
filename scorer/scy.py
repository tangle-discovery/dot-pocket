"""Solve the first three SCY fetches from packaged pictures alone."""
from itertools import product
from pathlib import Path
from PIL import Image


def solve(root, model='dmg_blob'):
    base = root / 'mealybug-tearoom-tests/ppu'
    data = (base / 'm3_scy_change.gb').read_bytes()
    with Image.open(base / f'm3_scy_change_{model}.png') as image:
        pixels = image.convert('RGB')
    palette = [(255, 255, 255), (170, 170, 170), (85, 85, 85), (0, 0, 0)]
    if model != 'dmg_blob':
        palette[1:3] = [(123, 255, 49), (0, 99, 198)]

    def explains(column, tile_y, lo_y, hi_y):
        # The last two sprite strips start at X=8 and X=9. Use the
        # leftmost three background columns and all 16 scanlines.
        for y in range(128, 144):
            glyph = 65 + column + (y + tile_y)//8
            base = 0x4000 + 16*glyph
            lo = data[base + 2*((y + lo_y) % 8)]
            hi = data[base + 2*((y + hi_y) % 8) + 1]
            for x in range(8):
                bit = 7 - x
                color = ((lo >> bit) & 1) + 2*((hi >> bit) & 1)
                if pixels.getpixel((column*8 + x, y)) != palette[color]:
                    return False
        return True

    return [[triple for triple in product(range(5), repeat=3) if explains(x, *triple)]
            for x in range(3)]


def offsets(root):
    # Mealybug changes SCY from 1 to 2 at cycle 23. Test 801 changes
    # from 4 to 0 at the same time. Require a unique solution.
    answers = solve(root)
    if any(len(group) != 1 for group in answers):
        raise ValueError(f'No unique DMG SCY calibration: {answers}')
    return [tuple(4 if value < 2 else 0 for value in group[0]) for group in answers]


if __name__ == '__main__':
    import argparse
    from tempfile import TemporaryDirectory
    from score import extract

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zip', type=Path)
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        extract(root, parser.parse_args().zip)
        print('Every matching (map, low plane, high plane) for tile columns 0, 1, 2')
        for model in ('dmg_blob', 'cgb_c', 'cgb_d'):
            print(model, solve(root, model))
        print('801 inferred DMG offsets', offsets(root))
