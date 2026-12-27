// Deterministic 600 second replay. The second run splits the dot budget
// differently and a fresh instance resumes a mid-frame state each minute.
const {readFileSync}=require('node:fs'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const rom=readFileSync(__dirname+'/../games/Orbit.gbc');
const bytes=readFileSync(__dirname+'/../core/machine.wasm');
const sha=a=>createHash('sha256').update(a).digest('hex');
const create=require('../core/machine.js').compile(bytes);
// For two separate hosts use --hours straight on one and --hours split
// on the other. The two JSON lines on stdout must match exactly.
const long=process.argv[2]==='--hours';
if(long)assert(['straight','split'].includes(process.argv[3]));
const end=(long?7200:600)*4194304;
const checkpoints=[];
function run(pass){
 let g=create(rom),i=0,images=new Set(),minute=1,changes=0;
 while(g.cycles<end){
  let mask=[0,1,0,8,2,4,0,2,1,4,8][Math.floor(i/28)%11];
  if(i%93<78)mask|=16;
  if(i%600===40)mask|=128;
  if(mask!==g.buttons){g.press(mask);changes++}
  const n=Math.min(70224,end-g.cycles);
  if(pass===1)g.step(n);
  else {
    const slice=Math.min(n,1+(i*191%64007));
    g.step(slice);
    if(g.cycles>=minute*60*4194304){
      const before=g.state();g=create(rom).load(before);
      assert.equal(Buffer.compare(before,g.state()),0);minute++
    }
    g.step(n-slice)
  }
  if(i%120===0){
    const id=sha(g.state());
    if(pass===1||long)checkpoints.push(id);
    else assert.equal(checkpoints[i/120],id);
    images.add(sha(g.screen))
  }
  i++;
 }
 assert.equal(g.cycles,end);assert(images.size>20);assert(changes>500);
 const result=g.state();
 if(long)console.log(JSON.stringify({dots:g.cycles,frames:g.frames,changes,distinctSampledImages:images.size,checkpoints:checkpoints.length,sequence:sha(checkpoints.join('')),bytes:result.length,sha256:sha(result)}));
 else console.log(JSON.stringify({pass,dots:g.cycles,frames:g.frames,changes,distinctSampledImages:images.size,bytes:result.length,sha256:sha(result)}));
 return result;
}
console.log(JSON.stringify({wasm:sha(bytes),game:sha(rom)}));
if(long){run(process.argv[3]==='split'?2:1);process.exitCode=0}
else {
const a=run(1),b=run(2);assert.equal(Buffer.compare(a,b),0);
assert.throws(()=>create(rom).load(a.map((x,i)=>i===100?x^1:x)));
console.log('Matched '+checkpoints.length+' intermediate states and every final byte. A damaged save was rejected.');
}
