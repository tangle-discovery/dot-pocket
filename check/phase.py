"""Isolate the sprite DMA guard in a scratch build. Does not modify the core."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile
import overlap

ROOT = overlap.ROOT
WASM = r"""
const fs = require('node:fs')
const create = require('./core/machine.js').compile(fs.readFileSync('core/machine.wasm'))
const g = create(fs.readFileSync(process.argv[1]),process.argv[2])
g.step(70224*Number(process.argv[3]))
if(g.screen[0]!==0||g.screen[1]!==255||g.screen[2]!==0)throw Error('Missing green confirmation')
process.stdout.write(g.battery())
"""

def measure(exe,cart,model,frames):
    if exe=='wasm':
        return subprocess.check_output(['node','-e',WASM,cart,model,str(frames)],cwd=ROOT)
    data=subprocess.check_output([exe,cart,model,str(frames*70224),'-','dump'])
    return bytes.fromhex(json.loads(data.split(b'\n',1)[0])['dump'])

def main():
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d)
        shutil.copytree(ROOT/'core',tmp/'core')
        (tmp/'scorer').mkdir()
        shutil.copy(ROOT/'scorer/probe.c',tmp/'scorer')
        file=tmp/'core/Core/memory.c'
        s=file.read_text()
        condition='gb->cgb_double_speed && !GB_is_dma_active(gb) &&'
        if s.count(condition)!=1:raise ValueError('Expected one guard')
        file.write_text(s.replace(condition,'gb->cgb_double_speed &&'))
        subprocess.run(['sh',tmp/'core/build.sh','probe'],check=True)
        cart=tmp/'experiment.gbc'
        for lit in (False,True):
            name='vblank' if lit else 'overlap'
            frames=60 if lit else 30
            table=json.loads((ROOT/'evidence'/(name+'.json')).read_text())
            cart.write_bytes(overlap.build(bytes(48),lit))
            for model in overlap.MODELS:
                before,after,wasm=[overlap.records(measure(probe,cart,model,frames),lit) for probe in
                     (tmp/'scorer/probe',ROOT/'scorer/probe','wasm')]
                if after!=wasm or after!=table[model]:raise ValueError('Prediction changed')
                changes=0
                print(name,model,'native and WebAssembly match the frozen predictions')
                for a,b in zip(before,after):
                    for region in ('oam','vram'):
                        for i,(x,y) in enumerate(zip(bytes.fromhex(a[region]),bytes.fromhex(b[region]))):
                            if x!=y:
                                print(a['speed'],a['cycles'],region,'offset %02X unguarded %02X guarded %02X'%(i,x,y))
                                changes+=1
                print(changes,'changed bytes of',overlap.LENGTH)
                if changes!=(11 if lit and model=='CGB-C' else 0):
                    raise ValueError('Unexpected sensitivity')
                if lit and model=='CGB-C':
                    changed=bytearray(measure('wasm',cart,model,frames))
                    changed[13*320+0x9c]^=1
                    save=tmp/'flip.sav'
                    save.write_bytes(changed)
                    run=subprocess.run([sys.executable,ROOT/'check/overlap.py','--lit','--model',model,'--save',save],capture_output=True,text=True)
                    if run.returncode!=1 or 'phase1 4 oam offset 9C predicted A0 observed A1' not in run.stdout:
                        raise ValueError('False acceptance of a changed OAM byte')
                    print('A single injected error at FE9C was rejected.')

if __name__=='__main__':
    main()
