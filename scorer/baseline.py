"""Run unmodified upstream Core files with our boot adapter and measurement code."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import sys

SITE = Path(__file__).resolve().parent.parent
URL = 'https://codeload.github.com/LIJI32/SameBoy/tar.gz/refs/tags/v1.0.5'
CHECK = 'fb61a80c829a340069c05435c05fdc861a3ef42f2d51c6f1316af55928189f60'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path)
    parser.add_argument('--out', type=Path)
    options, rest = parser.parse_known_args()
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        stock = options.archive or d / 'stock.tar.gz'
        if not options.archive:
            subprocess.run(['curl', '-fsSL', '--retry', '3', URL, '-o', stock], check=True)
        if hashlib.sha256(stock.read_bytes()).hexdigest() != CHECK:
            raise SystemExit('Source archive does not match v1.0.5')
        with tarfile.open(stock) as tar:
            for f in tar:
                if not f.name.startswith('SameBoy-1.0.5/Core/') or not f.isfile():
                    continue
                path = d / 'core' / Path(f.name).relative_to('SameBoy-1.0.5')
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_bytes(tar.extractfile(f).read())
        for name in ['boot.h', 'boot.c', 'build.sh']:
            shutil.copy(SITE / 'core' / name, d / 'core')
        (d / 'scorer').mkdir()
        for p in (SITE / 'scorer').glob('*.py'):
            shutil.copy(p, d / 'scorer')
        # Upstream has neither the alternate display profile flag nor a
        # separate pulse duty latch. Remove only those adapter assignments.
        for rel, field in [('core/boot.c', 'g->apu.square_duty_output['),
                           ('scorer/probe.c', 'gb->dmg_blob =')]:
            # The original display loop uses the same eight-dot startup offset.
            lines = (SITE / rel).read_text().replace(
                'GB_LCD_FIRST_LINE_SHORTENING', '8').splitlines(True)
            (d / rel).write_text(''.join(s for s in lines if field not in s))
        subprocess.run(['sh', d / 'core/build.sh', 'probe'], check=True)
        subprocess.run([sys.executable, '-B', d / 'scorer/score.py', *rest], check=True)
        if options.out:
            shutil.copy(d / 'score.json', options.out)


if __name__ == '__main__':
    main()
