"""Recount the saved evidence offline. No emulator, packages, ZIP or network needed."""
import base64
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

base=Path(__file__).resolve().parents[1]
def read(name):
    return (base/name).read_text(encoding='utf8')

def require(condition,reason):
    if not condition:
        raise SystemExit(reason)

def unpack(html,marker):
    start=html.index(marker)+len(marker)
    return json.JSONDecoder().raw_decode(html[start:])[0]

def main():
    player=read('index.html')
    bench=read('bench.html')
    wasm=(base/'core/machine.wasm').read_bytes()
    require(len(player.encode())<=7*1024**2,'Player too large')
    for page in (player,bench):
        require(base64.b64encode(wasm).decode() in page,'Wrong embedded machine')
        require('fetch(' not in page,'Unexpected network call')
    print('Embedded machine',hashlib.sha256(wasm).hexdigest())
    for cart in unpack(player,'", games='):
        game=next((base/'games').glob(cart['name']+'.gb*'))
        require(base64.b64decode(cart['data'])==game.read_bytes(),'Cartridge mismatch')
    print('Player and bench contain the same module. The bundled cartridge bytes agree with the source folder.')
    rows=json.loads(read('score.json'))
    require(rows==unpack(bench,'const rows='),'Viewer and score differ')
    lookup=unpack(bench,'const byHash=')
    index=[n for numbers in lookup.values() for n in numbers]
    require(sorted(index)==list(range(4510)),'Missing or repeated ROM hash index')
    require(len(rows)==len({r['rom'] for r in rows})==4510,'Expected every v7.0 path once')
    checks=[]
    for row in rows:
        passing=all(c['pass'] for c in row['checks'])
        require(row['checks'] and row['pass'] is passing and (passing or row['why']),row['rom'])
        for c in row['checks']:
            require(c['dots']>0 and type(c['pass']) is bool and (not c['pass'] or c['oracle']!='unverified'),row['rom'])
            checks.append(c)
    tally=sum(r['pass'] for r in rows)
    partial=sum(c['pass'] for c in checks)
    require(f'{tally} / {len(rows)} ROMs passed' in read('log.txt'),'ROM log mismatch')
    require(f'{partial} / {len(checks)} individual checks' in read('log.txt'),'Check log mismatch')
    print(tally,'of',len(rows),'ROMs,',partial,'of',len(checks),'checks')
    print(sum(c['oracle']=='unverified' for c in checks),'unverified, counted as misses')
    pictures=json.loads(read('evidence/pictures.json'))
    print('PNG inventory',dict(Counter(p['group'] for p in pictures)))
    require(sum(p['group']=='in score.json' for p in pictures)==sum(c['oracle']=='png' for c in checks),'Picture inventory mismatch')
    board=json.loads(read('board.json'))
    require(board['scope']=='full' and board['complete'],'Incomplete board')
    require(board['scorerSha256']==hashlib.sha256((base/'scorer/shoot.py').read_bytes()).hexdigest(),'Board script differs')
    shared=[r for r in board['rows'] if r['comparable']]
    require(len(shared)==len({r['name'] for r in shared})==261,'Missing or repeated board row')
    for field in ('docboy','sameboy','result','terminal','zeroAllowance'):
        counts=Counter(r[field] for r in shared)
        print(field,dict(counts),counts['PASS']+counts['INFO'],'of',len(shared))
    print(sum(r['romSha256'] in lookup for r in shared),'comparable board rows use a cartridge in this collection')
    print('Published leader misses matched locally')
    for row in shared:
        if row['docboy']=='FAIL' and row['result']=='PASS':
            print(' ',row['name'])
    for name in ('browser.txt','clean.txt'):
        data=read('evidence/'+name)
        # Later bench builds append a new hash to the clean-copy transcript.
        files={file:h for h,file in re.findall(r'^([0-9a-f]{64})  (.+)$',data,re.M)}
        require(len(files)>=5,'Missing checksums in '+name)
        for file,h in files.items():
            require(hashlib.sha256((base/file).read_bytes()).hexdigest()==h,'Different bytes for '+file)
    print('Current files match the recorded checksums.')

if __name__=='__main__':
    main()
