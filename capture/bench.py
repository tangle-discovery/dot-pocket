"""Build a standalone viewer from the score, core and verified user-supplied ROM collection."""
from pathlib import Path
import argparse
import base64
import hashlib
import json
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SITE = HERE.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(SITE / 'scorer'))
import score

# Third-party notices as the downloadable link in the generated viewer.
NOTICE = (SITE / 'core/NOTICE.b64').read_text().strip()


def pack(value):
    return json.dumps(value, ensure_ascii=True, separators=(',', ':')).replace('<', r'\u003c')


def build(archive, output):
    rows = json.loads((SITE / 'score.json').read_text())
    assert len(rows) == len({r['rom'] for r in rows}) == 4510
    assert all(r['checks'] and type(r['pass']) is bool and r['pass'] == all(c['pass'] for c in r['checks'])
               and (r['pass'] or r['why']) for r in rows)
    hashes, plans, ranges = {}, {}, {}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        names = set(map(str, score.extract(root, archive)))
        assert names == {r['rom'] for r in rows}
        for i, row in enumerate(rows):
            path = root / row['rom']
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            hashes.setdefault(digest, []).append(i)
            tests = score.cases(path, row['suite'])
            for case in tests:
                if case.oracle == 'DMA dump':
                    size = score.DMA[path.stem + ('_dmg08' if case.model == score.DMG else '')][0]
                elif case.oracle == 'dump SHA256':
                    size = score.CAPTURES[path.stem + ('_dmg08' if case.model == score.DMG else '_cgb')][0]
                else:
                    continue
                ranges.setdefault(row['rom'], {})[case.model] = size
            if any(case.keys for case in tests):
                commands = []
                for case in tests:
                    inputs = []
                    for command in case.keys:
                        frame, mask = command.split(':')
                        inputs.append([int(float(frame) * score.FRAME), int(mask)])
                    commands.append(inputs)
                plans[row['rom']] = commands
    replay = (HERE / 'readings.js').read_text() + '\n' + (HERE / 'replay.js').read_text()
    wasm = base64.b64encode((SITE / 'core/machine.wasm').read_bytes()).decode()
    for k, v in {'RANGES': pack(ranges), 'HASHES': pack(hashes), 'ZIPSUM': score.DIGEST, 'PRESS': pack(plans), 'MACHINE': wasm}.items():
        replay = replay.replace('@@' + k + '@@', v)
    script = (SITE / 'core/machine.js').read_text() + '\n' + replay
    page = (HERE / 'view.html').read_text()
    output.write_text(page.replace('@@REPLAY@@', script).replace('@@NOTICE@@', NOTICE).replace('@@DATA@@', pack(rows)))
    print(len(rows), 'ROMs,', sum(r['pass'] for r in rows), 'passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zip', type=Path, help='Path to the v7.0 release, downloaded if omitted')
    parser.add_argument('--out', type=Path, default=SITE / 'bench.html')
    args = parser.parse_args()
    build(args.zip, args.out)
