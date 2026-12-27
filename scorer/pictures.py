"""Account separately for PNGs outside the primary suite configurations."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
from score import extract, cases, load_font, run_case, picture, SITE, DMG, CGB


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--zip', type=Path)
    p.add_argument('--out', type=Path, default=SITE / 'evidence/pictures.json')
    args = p.parse_args()
    audit = []
    with TemporaryDirectory() as d:
        root = Path(d)
        names = extract(root, args.zip)
        font = load_font(root)
        ref = {}
        for name in names:
            for case in cases(root/name, name.parts[0]):
                if case.oracle == 'png':
                    ref[name.parent / case.expected] = (name, case)
        for path in sorted(root.rglob('*.png')):
            rel = path.relative_to(root)
            row = {'png':str(rel)}
            audit.append(row)
            if rel in ref:
                name, case = ref[rel]
                row.update(rom=str(name), model=case.model, group='in score.json')
                continue
            if str(rel) == 'bully/logo.png':
                row.update(group='illustration')
                continue
            if rel.parts[0] == 'gambatte':
                stem, tag = path.stem.rsplit('_',1)
                name = next(n for n in names if n.parent == rel.parent and n.stem == stem)
                model = {'xcgb':'CGB-C','xdmg08':DMG,'gba':'AGB-A'}[tag]
                test = picture(root/name,model,'_'+tag,15,mode='gambatte')
                row.update(group='inactive hardware tag' if tag.startswith('x') else 'Game Boy Advance')
            else:
                old, tag = path.stem.rsplit('-',1)
                other = 'dmg' if tag == 'cgb' else 'cgb'
                name, case = ref[rel.with_name(old+'-'+other+'.png')]
                test = replace(case, model=CGB if tag=='cgb' else DMG, expected=path.name)
                row.update(group='alternate system')
            row.update(rom=str(name), observation=run_case(root/name, test, font, None))
            print(row['png'], row['observation']['got'], flush=True)
    args.out.parent.mkdir(exist_ok=True)
    args.out.write_text(json.dumps(audit,indent=2)+'\n')


if __name__ == '__main__':
    main()
