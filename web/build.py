"""Compile a single offline player. No runtime fetches, fonts or external scripts."""
from pathlib import Path
from base64 import b64encode
import json, subprocess, zlib, struct
site=Path(__file__).resolve().parents[1]
web=site/'web'
def data(path):return b64encode((site/path).read_bytes()).decode()
games=[dict(name=Path(name).stem,hint=hint,data=data('games/'+name)) for name,hint in [
 ('Drift.gb','Drift · A (X) to ski. Steer between the flags.'),
 ('Orbit.gbc','Orbit · Hold A (X) to fire. Dodge orange shots and catch green stars.'),
 ('Bloom.gb','Bloom · A (X) to jump. Collect flowers and avoid thorns.')]]
# Use the actual first frames as label art. No need to boot three extra
# consoles during startup. The images contain no emulator state.
def preview(game):
    raw=subprocess.check_output(['node','-e',"""
    let fs=require('node:fs'),data=fs.readFileSync('core/machine.wasm');
    let boot=require('./core/machine.js').compile(data);
    let game=boot(fs.readFileSync(process.argv[1]));
    game.step(70224*12);process.stdout.write(Buffer.from(game.screen))
    """,str(game)],cwd=site)
    def chunk(k,b):
        return struct.pack('>I',len(b))+k+b+struct.pack('>I',zlib.crc32(k+b))
    assert len(raw)==92160
    rows=b''.join(b'\0'+raw[y:y+640] for y in range(0,len(raw),640))
    png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',160,144,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(rows,9))+chunk(b'IEND',b'')
    return b64encode(png).decode()
for game in games:
    game['art']=preview(site/'games'/(game['name']+('.gbc' if game['name']=='Orbit' else '.gb')))
js=(site/'core/machine.js').read_text()+'\n;(()=>{\n"use strict";\n'
js+='const embedded="'+data('core/machine.wasm')+'", games='+json.dumps(games)+';\n'
for file in ('sky.js','play.js','saves.js','lab.js'):js+=(web/file).read_text()+'\n'
js+='})();'
html=(web/'face.html').read_text().replace('/*STYLE*/',(web/'style.css').read_text()).replace('/*CONSOLE*/',js)
html=html.replace('</dialog>','<p><a download="Licences.txt" href="data:text/plain;base64,'+(site/'core/NOTICE.b64').read_text().strip()+'">Licences</a></p></dialog>')
assert 'fetch(' not in html and len(html.encode())<=7*1024**2
(site/'index.html').write_text(html)
