/* One compiled module, isolated consoles. Usable in browsers and Node. */
(function(root){
"use strict";
const buttons=['right','left','up','down','a','b','select','start'];
const models={'DMG-0':0,'DMG-B':2,'DMG-blob':3,'MGB':256,'CGB-0':512,'CGB-A':513,'CGB-B':514,'CGB-C':515,'CGB-D':516,'CGB-E':517,'AGB-A':519};
const fail=()=>8;
const wasi={random_get:fail,clock_time_get:fail,fd_close:fail,fd_fdstat_get:fail,fd_prestat_get:fail,fd_prestat_dir_name:fail,fd_seek:fail,fd_write:fail,fd_read:fail,proc_exit:()=>{throw Error('Console halted')}};
function tag(bytes){
  let a=0x811c9dc5;
  for(let i=0;i<bytes.length;i++)a=Math.imul(a^bytes[i],16777619);
  return a>>>0;
}
function compile(bytes){
 const mod=new WebAssembly.Module(bytes);
 return function create(rom,model){
  if(rom instanceof ArrayBuffer)rom=new Uint8Array(rom);
  if(!(rom instanceof Uint8Array)||rom.length<0x150||rom.length>8388608)throw Error('Choose a Game Boy cartridge up to 8 MiB.');
  if(!model)model=(rom[0x143]&128)?'CGB-E':'DMG-B';
  if(!Object.hasOwn(models,model))throw Error('Unknown chip revision');
  let peer=null;
  const w=new WebAssembly.Instance(mod,{wasi_snapshot_preview1:wasi,cable:{edge:out=>{
    if(!peer)return 1;
    const reply=peer.linkOut();peer.linkIn(out);return reply;
  }}}).exports;
  w._initialize();
  const base=w.reserve(rom.length);
  if(!base)throw Error('Cartridge allocation failed.');
  new Uint8Array(w.memory.buffer,base,rom.length).set(rom);
  if(!w.boot(models[model]))throw Error('Could not boot this cartridge.');
  const size=w.save();
  if(!size)throw Error('Cartridge save too large.');
  const id=tag(rom), buf=w.memory.buffer,packet=new Uint8Array(buf,w.packet(),size);
  const identity=[0x31544f44,id,rom.length,models[model],size];
  let samples=0;
  const batteryBytes=w.battery(0);
  const machine={
   model,id,hasBattery:batteryBytes>0,screen:new Uint8ClampedArray(buf,w.lcd(),92160),
   vram:new Uint8Array(buf,w.tiles(),models[model]<512?8192:16384),
   hits:new Uint8Array(buf,w.hits(),512),trace:on=>w.trace(+!!on),
   channels:new Uint8Array(buf,w.channels(),8192),get cursor(){return w.cursor()},
   volume:w.volume,amplitude:w.amplitude,read:w.read,
   get audio(){return new Int16Array(buf,w.sound(),samples*2)},
   get frames(){return w.frames()>>>0},
   get cycles(){return Number(w.time())},
   get buttons(){return w.buttons()},
   step(cycles){
    if(!Number.isSafeInteger(cycles)||cycles<0)throw RangeError('Use a whole number of LCD dots.');
    do{const n=Math.min(cycles,0x10000000);samples=w.step(n);cycles-=n}while(cycles);
    return machine;
   },
   press(input){
    if(typeof input==='string')input=[input];
    if(Array.isArray(input))input=input.reduce((m,k)=>{
      const b=buttons.indexOf(String(k).toLowerCase());
      if(b<0)throw Error('Unknown key '+k);
      return m|1<<b;
    },0);
    if(!Number.isInteger(input)||input<0||input>255)throw RangeError('Use a button mask from 0 to 255.');
    w.press(input);return machine;
   },
   battery(){
    if(!batteryBytes)return null;
    w.battery(0);return packet.slice(0,batteryBytes);
   },
   loadBattery(bytes){
    if(bytes instanceof ArrayBuffer)bytes=new Uint8Array(bytes);
    if(!batteryBytes||!(bytes instanceof Uint8Array)||bytes.length!==batteryBytes)
      throw Error('Battery data does not fit this cartridge.');
    packet.set(bytes);w.battery(1);return machine;
   },
   state(){
    w.save();
    const out=new Uint8Array(24+size);
    const header=new Uint32Array(out.buffer,0,6);
    header.set(identity);header[5]=tag(packet);out.set(packet,24);
    return out;
   },
   load(data){
    if(data instanceof ArrayBuffer)data=new Uint8Array(data);
    if(!(data instanceof Uint8Array)||data.length!==size+24)throw Error('Incompatible save size.');
    const h=new Uint32Array(data.buffer.slice(data.byteOffset,data.byteOffset+24),0,6),p=data.subarray(24);
    if(identity.some((v,i)=>v!==h[i])||tag(p)!==h[5])throw Error('Save is damaged or belongs to another cartridge.');
    packet.set(p);
    if(w.load()!==size)throw Error('Incompatible machine state.');
    samples=0;
    return machine;
   },
   linkOut:w.lineOut,linkIn:bit=>w.lineIn(+!!bit),
   connect(other){peer=other;return machine}
  };
  return machine;
 };
}
// Both peers share one schedule. In a tie let the receiving machine
// arm its input before polling the clock-producing machine.
function cable(clock,external){
 if(!clock||!external||clock===external||clock.cycles!==external.cycles)
   throw Error('Use two consoles at the same dot.');
 const peers=[clock,external];
 const both=()=>{
   if(clock.cycles!==external.cycles)throw Error('Pair clocks disagree.');
 };
 const link={
  clock,external,
  step(n){
   both();
   if(!Number.isSafeInteger(n)||n<0)throw RangeError('Use a whole number of LCD dots.');
   for(let i=0;i<n;i++){external.step(1);clock.step(1)}
   return link
  },
  state(){both();return peers.map(m=>m.state())},
  load(states){
   if(!Array.isArray(states)||states.length!==2)throw Error('Use two states.');
   const old=peers.map(m=>m.state());
   try{peers.forEach((m,i)=>m.load(states[i]));both()}
   catch(e){peers.forEach((m,i)=>m.load(old[i]));throw e}
   return link
  },
  disconnect(){peers.forEach(m=>m.connect(null))}
 };
 clock.connect(external);external.connect(clock);
 return link
}
const api={compile,buttons,models,cable};
if(typeof module!=='undefined' && module.exports)module.exports=api;
else root.Pocket=api;
})(globalThis);
