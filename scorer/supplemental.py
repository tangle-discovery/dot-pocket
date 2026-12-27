"""Reproduce pixel digests from the screenshots linked in Scribbltests.

Optional audit. No additional files are stored or required by the scorer.
"""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from subprocess import check_output
from PIL import Image
from score import cases

UPSTREAM = 'https://raw.githubusercontent.com/Hacktix/scribbltests/96dd2f14bc8cce1fd5df25427056e059a175e9f7'
REFERENCES = [
    ('fairylake', 'expected.gif', '57ee047e1cb41c637c7523c04ae41d3f2506e843d0ea543859ed5a1312b3f976'),
    ('winpos', 'expected.gif', '64c4c0715767ce1803d4659b27789120fee4b2c4dba1a613c0688faeec1270f6'),
    ('statcount', 'pass.png', '8d8a5de949b8a8dd05ffb4cfd4cdc1727ed3a5e59bdca4b7a24ab681a846804f')
]


def main():
    for name, filename, digest in REFERENCES:
        url = f'{UPSTREAM}/{name}/screenshots/{filename}'
        raw = check_output(['curl', '-fsSL', '--retry', '3', url])
        if sha256(raw).hexdigest() != digest:
            raise SystemExit(f'{name} reference changed')
        frames = [0, 100, 202] if name == 'fairylake' else [0]
        tests = cases(Path(name + '.gb'), 'scribbltests')
        with Image.open(BytesIO(raw)) as im:
            for i, frame in enumerate(frames):
                im.seek(frame)
                grid = im.convert('L').resize((160, 144), Image.Resampling.NEAREST)
                grey = grid.point(lambda x: 85 * round(x / 85))
                h = sha256(grey.convert('RGB').tobytes()).hexdigest()
                if any(t.expected != h for t in tests[i::len(frames)]):
                    raise SystemExit(f'{name} frame {frame} hash does not agree with scorer')
                print(name, frame, h)


if __name__ == '__main__':
    main()
