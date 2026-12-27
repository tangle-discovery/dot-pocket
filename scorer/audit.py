"""Replay independent observations and make sure deliberate errors fail.

Run after run.sh. Uses the same pinned ROMs and builds no game assets.
"""
import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from score import (SITE, cases, evaluate, extract, load_font, summary)


def require(condition, complaint):
    if not condition:
        raise SystemExit(complaint)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zip', type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        names = extract(folder, args.zip)
        rows = json.loads((SITE / 'score.json').read_text())
        require(sorted(r['rom'] for r in rows) == sorted(map(str, names)), 'Missing or duplicate ROM')
        for r in rows:
            require(r['checks'] and r['pass'] == all(c['pass'] for c in r['checks']),
                    f"Inconsistent count in {r['rom']}")
            require(r['pass'] or r.get('why'), 'Failure with no explanation')
            for c in r['checks']:
                require(c.get('dots', 0) > 0, f"Missing run for {r['rom']}")
                require(c['oracle'] != 'unverified' or not c['pass'], 'Missing expectation marked passed')
        require(summary(rows) == (SITE / 'log.txt').read_text(), 'Log differs from score')
        print(len(names), 'ROMs accounted for')
        font = load_font(folder)
        examples = [
            ('png', 'cgb-acid2/cgb-acid2.gbc'),
            ('ten objects', 'gambatte/sprites/11spritesPrLine_10xposA8.gbc'),
            ('object pulse', 'gambatte/sprites/late_disable_group_image_9.gb'),
            ('interrupt digits', 'gambatte/jpadirq_2.gbc'),
            ('DMA dump', 'gambatte/oamdma/oamdma_srcC0_oambusy_dumper_1.gbc'),
            ('palette dump', 'gambatte/cgb_objp_dumper.gbc'),
            ('cart RAM', 'gambatte/sram.gbc'),
            ('DMG register viewer', 'mooneye-test-suite/utils/dump_boot_hwio.gb'),
            ('window counters', 'mealybug-tearoom-tests/ppu/win_without_bg.gb'),
            ('TIMA and 8000', 'gbmicrotest/500-scx-timing.gb'),
            ('LCDC pattern', 'gbmicrotest/802-ppu-latch-tileselect.gb'),
            ('VCD address', 'mooneye-test-suite-wilbertpol/logic-analysis/external-bus/write_timing/write_timing.gb'),
            ('VCD LCD', 'mooneye-test-suite-wilbertpol/logic-analysis/ppu/simple_scx/simple_scx.gb'),
            ('DMG pattern', 'gbmicrotest/800-ppu-latch-scx.gb'),
            ('write and read 8000', 'gbmicrotest/007-lcd_on_stat.gb'),
            ('VRAM SHA256', 'gbmicrotest/flood_vram.gb'),
            ('channel 4', 'gbmicrotest/audio_testbench.gb'),
            ('hidden sprites', 'gbmicrotest/ppu_sprite_testbench.gb'),
            ('LCDC LY mode', 'gbmicrotest/toggle_lcdc.gb'),
            ('registers', 'mooneye-test-suite/acceptance/add_sp_e_timing.gb'),
            ('FF82', 'gbmicrotest/div_inc_timing_a.gb'),
            ('glyphs', 'gambatte/tima/tc00_late_tc01_8_dmg08_cgb04c_outFF.gbc'),
            ('audio', next(r['rom'] for r in rows if r['pass'] and '_outaudio1' in r['rom']))
        ]
        for oracle, name in examples:
            rom = folder / name
            case = cases(rom, name.split('/')[0])[0]
            require(case.oracle == oracle, f'{name} unexpected test method')
            measured = subprocess.check_output(case.args(rom), timeout=90)
            header, pixels = measured.split(b'\n', 1)
            record = json.loads(header)
            _, fail = evaluate(rom, case, font, record, pixels)
            require(not fail, f'{name} baseline failed. {fail}')
            if oracle in ('png', 'glyphs', 'DMG pattern', 'interrupt digits', 'DMG register viewer', 'LCDC pattern', 'ten objects', 'object pulse'):
                pixels = bytes([pixels[0] ^ 128]) + pixels[1:]
            elif oracle in ('palette dump', 'DMA dump'):
                record['dump'] = record['dump'][:126]
            elif oracle == 'cart RAM':
                record['ram'] = '01030306'
            elif oracle == 'window counters':
                record['oam'] = record['oam'][2:]
            elif oracle == 'TIMA and 8000':
                # Same sum, swapped first and last sample.
                t = record['tima']
                record['tima'] = t[-2:] + t[2:-2] + t[:2]
            elif oracle == 'VCD address':
                record['pins'] = record['pins'].replace('0w3fff ', '4w3fff ')
            elif oracle == 'VCD LCD':
                samples = record['halfDots'].split()
                samples[32] = str(int(samples[32]) + 2)
                record['halfDots'] = ' '.join(samples)
            elif oracle == 'write and read 8000':
                record['tileWrite'] = -1
            elif oracle == 'VRAM SHA256':
                record['vram'] = record['vram'][:-2]
            elif oracle == 'channel 4':
                record['ch4'] = record['ch4'][:12000] + '8' + record['ch4'][12001:]
            elif oracle == 'hidden sprites':
                record['oam'] = '1008' + record['oam'][4:]
            elif oracle == 'LCDC LY mode':
                record['lcd'] = record['lcd'][:-5]
            elif oracle == 'FF82':
                record['ff82'] = 255
            elif oracle == 'registers':
                record['reg'] = '424242424242'
            elif oracle == 'audio':
                record['audioChanges'] = 0 if record['audioChanges'] else 1
            _, fail = evaluate(rom, case, font, record, pixels)
            require(fail, f'{name} accepted a corrupted observation')
            print(oracle, 'detected injected error')


if __name__ == '__main__':
    main()
