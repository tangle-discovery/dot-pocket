"""Compare two complete runs and make any lost observations visible."""
import argparse
from collections import Counter
import json
from pathlib import Path

def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('baseline', type=Path)
    a.add_argument('current', nargs='?', type=Path, default=Path(__file__).resolve().parents[1]/'score.json')
    opts = a.parse_args()
    before, after = [json.loads(f.read_text()) for f in (opts.baseline,opts.current)]
    if len(before)!=4510 or len(after)!=4510 or len({r['rom'] for r in before})!=4510:
        raise SystemExit('Expected two complete v7.0 results.')
    gain, loss = Counter(),Counter()
    won, lost = [], []
    for left,right in zip(before,after):
        rom = right['rom']
        if left['rom']!=rom or left['suite']!=right['suite'] or len(left['checks'])!=len(right['checks']):
            raise SystemExit('Inventory changed at '+rom)
        for i,(u,v) in enumerate(zip(left['checks'],right['checks'])):
            if any(u[k]!=v[k] for k in ('model','oracle','expect')):
                raise SystemExit(f'Incomparable check {rom} {i}')
            if 'dots' not in u or 'dots' not in v:
                raise SystemExit('Missing observation at '+rom)
            if u['pass']!=v['pass']:
                record = (rom,i,v['model'],v['oracle'])
                (won if v['pass'] else lost).append(record)
        if left['pass']!=right['pass']:
            (gain if right['pass'] else loss)[right['suite']] += 1
    for label,rows in [('Upstream with adapter',before),('Dot Pocket',after)]:
        print(label,sum(r['pass'] for r in rows),'of',len(rows),'ROMs')
    print('ROM gains',sum(gain.values()),dict(sorted(gain.items())))
    print('ROM losses',sum(loss.values()),dict(sorted(loss.items())))
    print('Individual checks gained',len(won),'lost',len(lost))
    for tag,items in [('LOST',lost),('GAIN',won)]:
        for row in items:
            print(tag,*row)


if __name__=='__main__':
    main()
