// A tiny automatic serial exchange. No firmware or external cartridge required.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const create=require('../core/machine.js').compile(fs.readFileSync(__dirname+'/../core/machine.wasm'));
function transmitter(byte,master){
 const rom=new Uint8Array(32768);
 // LD A,byte / LDH (SB),A / LD A,clock+start / LDH (SC),A / JR -2
 rom.set([0x3e,byte,0xe0,1,0x3e,master?0x81:0x80,0xe0,2,0x18,0xfe],0x100);
 return create(rom);
}
const a=transmitter(0x53,true), b=transmitter(0xa6,false);
a.connect(b);b.connect(a);
function advance(dots){
 for(let i=0;i<dots;i+=4){b.step(4);a.step(4)}
}
advance(1800);
const sa=a.state(),sb=b.state();
advance(4000);
assert.equal(a.read(0xff01),0xa6);assert.equal(b.read(0xff01),0x53);
for(const g of [a,b]){
 assert(g.read(0xff0f)&8);assert.equal(g.read(0xff02)&128,0)
}
const ta=a.state(),tb=b.state();
a.load(sa);b.load(sb);advance(4000);
assert.deepEqual(a.state(),ta);assert.deepEqual(b.state(),tb);
console.log('53 and A6 exchanged. Both interrupts fired. Mid-byte restore reproduced both final states.');
