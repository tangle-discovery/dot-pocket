// Original cartridges. A continuous 4 KiB exchange with a counter in each direction.
const assert=require('node:assert/strict')
const fs=require('node:fs')
const api=require('../core/machine.js')
const create=api.compile(fs.readFileSync(__dirname+'/../core/machine.wasm'))
function transmitter(seed,master,edge=false){
 const rom=new Uint8Array(32768)
 rom.set([0xc3,0x50,1],0x100)
 rom[0x143]=128
 const write=[0xe0,1,0x3e,master?0x83:0x80,0xe0,2]
 if(edge){
   rom.set([0x3e,seed,...write,0x18,0xfe],0x150+(master?0:3))
 }else{
   const program=[0x21,0,0xc0,0x06,seed] // HL=C000, B=seed
   const loop=program.length
   if(master)program.push(...new Array(16).fill(0))
   program.push(0x78,...write,0xf0,2,0xcb,0x7f,0x20,0xfa) // wait for SC.7 to fall
   program.push(0xf0,1,0x22,0x04,0x7c,0xfe,0xd0) // store and advance
   program.push(0x20,(loop-program.length-2)&255,0x18,0xfe)
   rom.set(program,0x150)
 }
 return create(rom)
}
function pair(edge){
 return api.cable(transmitter(0x53,true,edge),transmitter(0xa6,false,edge))
}
const short=pair(true)
short.step(1024)
assert.equal(short.clock.read(0xff01),0xa6)
assert.equal(short.external.read(0xff01),0x53)
for(const m of [short.clock,short.external])assert(m.read(0xff0f)&8)
console.log('CGB fast clock with three leading NOPs on the receiver exchanged 53 and A6.')
const first=pair(false)
const n=2000000,cut=152133
first.step(cut)
const mid=first.state()
first.step(n-cut)
for(let i=0;i<4096;i++){
 assert.equal(first.clock.read(0xc000+i),(i+0xa6)&255,'clock byte '+i)
 assert.equal(first.external.read(0xc000+i),(i+0x53)&255,'external byte '+i)
}
const second=pair(false).load(mid)
let remaining=n-cut
while(remaining){
 const amount=Math.min(remaining,1031)
 second.step(amount)
 remaining-=amount
}
assert.deepEqual(first.state(),second.state())
assert.throws(()=>second.load([mid[0],mid[0]]))
assert.deepEqual(first.state(),second.state())
console.log('4096 bytes matched in each direction. A fresh pair resumed at dot '+cut+' and matched both final states. Invalid paired restore left both consoles intact.')
