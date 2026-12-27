// Node 22 and Chromium. Real animation and audio clocks. No HTTP server.
import {spawn} from 'node:child_process'
import {readFileSync,rmSync,mkdtempSync} from 'node:fs'
import {join} from 'node:path'
import assert from 'node:assert/strict'
import {fileURLToPath} from 'node:url'
const html=readFileSync(new URL('../index.html',import.meta.url),'utf8')
assert(Buffer.byteLength(html)<=7*1024*1024,'post exceeds 7 MiB')
const here=mkdtempSync(fileURLToPath(new URL('./.storage-',import.meta.url)))
// Drive DevTools through pipes so the test needs no network or debugging port.
const browser=spawn(process.env.CHROMIUM||'chromium',['--headless','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--hide-scrollbars','--mute-audio','--disable-background-networking','--disable-background-timer-throttling','--no-first-run','--remote-debugging-pipe','--user-data-dir='+join(here,'profile'),'about:blank'],{stdio:['ignore','ignore',process.env.DEBUG?'inherit':'ignore','pipe','pipe']})
let id=0,sessionId,buffer=''
const requests=new Map(), errors=[]
browser.stdio[4].setEncoding('utf8')
browser.stdio[4].on('data',s=>{
 buffer+=s;const msgs=buffer.split('\0');buffer=msgs.pop()
 for(const line of msgs){
  if(!line)continue
  const m=JSON.parse(line)
  if(m.method==='Network.requestWillBeSent'&&/^https?:/.test(m.params.request.url))errors.push('Unexpected network request')
  if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.text)
  const cb=requests.get(m.id)
  if(cb){clearTimeout(cb.timer);requests.delete(m.id);m.error?cb.reject(Error(m.error.message)):cb.resolve(m.result)}
 }
})
function call(method,params={},sid=sessionId){
 return new Promise((resolve,reject)=>{
   const i=++id, timer=setTimeout(()=>{requests.delete(i);reject(Error('DevTools timeout on '+method))},30000)
   requests.set(i,{resolve,reject,timer})
   browser.stdio[3].write(JSON.stringify({id:i,method,params,sessionId:sid})+'\0')
 })
}
async function run(expression){
 const v=await call('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true,userGesture:true})
 if(v.exceptionDetails)throw Error(v.exceptionDetails.exception?.description||v.exceptionDetails.text)
 return v.result.value
}
// The page runs in an iframe. Only the parent retains values across reloads.
// Accept raw bytes or JSON, copy on both boundaries and enforce the private
// save limit. No browser database or real posted account participates.
function host(){
 const values=new Map(),sizes=new Map(),seen=new Set();
 window.reads=0;window.writes=0;window.peak=0;window.missed=0;window.documents=0;
 window.saved=values;
 const matches=(a,b)=>a?.byteLength===b?.byteLength && b?.length>0 && b.every((x,i)=>a[i]===x);
 window.hasBytes=b=>Array.from(values.values()).some(a=>matches(a,b));
 window.witnesses=[];
 window.bridge={
   open(){seen.clear();documents++},
   get(key){
    if(window.rejectOneRead&&key.endsWith('-ram')){
     window.rejectOneRead=false;throw Error('Transient read failure')
    }
    reads++;seen.add(key);return structuredClone(values.get(key))},
   set(key,value){
    if(!seen.has(key))missed++;
    writes++;
    if(value===undefined){values.delete(key);sizes.delete(key);return}
    const bytes=ArrayBuffer.isView(value)||Object.prototype.toString.call(value)==='[object ArrayBuffer]';
    const copy=bytes?new Uint8Array(value).slice():JSON.parse(JSON.stringify(value));
    const n=bytes?copy.length:new TextEncoder().encode(JSON.stringify(copy)).length;
    const used=[...sizes.values()].reduce((a,b)=>a+b,0)-(sizes.get(key)||0)+n;
    peak=Math.max(peak,used);
    if(used>32000000)throw Error('32 MB per reader exceeded');
    values.set(key,copy);sizes.set(key,n);
   }
 };
}
function child(){
 if(window===parent)return;
 parent.bridge.open();
 window.disco={mine:{
   async get(k){return structuredClone(parent.bridge.get(k))},
   async set(k,v){parent.bridge.set(k,v)}
 }};
 window.addEventListener('pagehide',()=>{
   if(window.pocket)parent.leaving={bytes:pocket.machine.state(),cycles:pocket.machine.cycles};
 });
}
// An original 32 KiB MBC1+RAM+battery ROM. It enables external RAM, increments
// its first byte once, mirrors that value in work RAM and then loops.
function cart(){
 const rom=Buffer.alloc(32768);
 rom.set([0xc3,0x50,0x01],0x100);
 rom.set(Buffer.from('CELL TEST'),0x134);
 rom[0x147]=3;rom[0x149]=2;
 for(let i=0x134;i<=0x14c;i++)rom[0x14d]-=rom[i]+1;
 rom.set([0x3e,10,0xea,0,0,0xfa,0,0xa0,0x3c,0xea,0,0xa0,0xea,0,0xc0,0x18,0xfe],0x150);
 rom.writeUInt16BE(rom.reduce((a,x)=>a+x,0)&65535,0x14e);
 return rom.toString('base64')
}
const game=code=>run('frames[0].eval('+JSON.stringify(code)+')');
const pause=ms=>new Promise(r=>setTimeout(r,ms));
async function until(code,label,ms=5000){
 const start=Date.now();
 while(Date.now()-start<ms){
  if(await run(code))return;
  await pause(50)
 }
 throw Error('Timed out waiting for '+label);
}
const ready=n=>until('documents==='+n+' && !!frames[0]?.pocket','player '+n,15000);
async function click(selector){
 const [x,y]=await game('(()=>{const el=document.querySelector('+JSON.stringify(selector)+');if(!el||el.disabled)throw Error("Control unavailable: "+'+JSON.stringify(selector)+');el.scrollIntoView({block:"nearest"});const r=el.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()');
 for(const type of ['mousePressed','mouseReleased'])await call('Input.dispatchMouseEvent',{type,x,y,button:'left',clickCount:1})
}
async function openBook(){
 await game(`parent.dialogClosed=false;document.querySelector('#book').addEventListener('close',()=>parent.dialogClosed=true,{once:true});true`);
 await click('#saves');
 await until('frames[0].document.querySelectorAll("#book[open] .slot").length===3','three slots');
}
async function closeBook(){
 if(await game("document.querySelector('#book').open"))await click('#book .close');
 await until('dialogClosed&&!frames[0].document.querySelector("#book").open','close slots');
}
async function holdPause(){
 if(!await game('pocket.paused'))await click('#pause');
 await until('frames[0].pocket.paused','pause');
}
async function move(){
 if(await game('pocket.paused'))await click('#pause');
 await click('[data-bit="16"]');
 const cycles=await game('pocket.machine.cycles');
 await until('frames[0].pocket.machine.cycles>'+cycles+'+70224*8','game progress')
}
async function drop(){
 await game(`(()=>{const dt=new DataTransfer();dt.items.add(new File([Uint8Array.from(atob('${cart()}'),c=>c.charCodeAt(0))],'cell.gb'));window.dispatchEvent(new DragEvent('drop',{dataTransfer:dt}));return true})()`);
 await until('frames[0].pocket.machine.battery()?.length===8192','MBC1 drops');
 const b=await game('pocket.machine.battery()[0]');
 assert.equal(await game('pocket.machine.read(0xc000)'),b);
 return b
}
async function test(){
 const {targetId}=await call('Target.createTarget',{url:'about:blank'});
 sessionId=(await call('Target.attachToTarget',{targetId,flatten:true})).sessionId;
 await call('Page.enable');await call('Runtime.enable');
 await call('Emulation.setDeviceMetricsOverride',{width:1200,height:850,deviceScaleFactor:1,mobile:false});
 await call('Network.enable');
 await call('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:0,uploadThroughput:0});
 await call('Page.addScriptToEvaluateOnNewDocument',{source:'('+child.toString()+')()'});
 await run('('+host.toString()+')()');
 await run(`(()=>{const frame=document.createElement('iframe');
  frame.style='position:fixed;inset:0;width:100%;height:100%;border:0';
  frame.srcdoc=${JSON.stringify(html)};document.body.append(frame);return true})()`);
 await ready(1);
 assert(await run('reads>0'),'page must read on open');
 console.log((await call('Browser.getVersion')).product,'offline frame opened');
 assert(await game('!!document.querySelector("#saves")'),'named saves missing');
 const n=await game('pocket.machine.state().length');
 await move();
 const initial=await run('writes');
 await until(`writes>${initial} && Array.from(saved.values()).some(v=>v?.length===${n})`,'automatic save',12500);
 await until('typeof saved.get("card")==="string"&&saved.get("card").length>0','Continue card');
 await run('window.firstAuto=Array.from(saved.values()).find(v=>v?.length==='+n+');true');
 await until('!hasBytes(firstAuto) && Array.from(saved.values()).some(v=>v?.length==='+n+')','second automatic snapshot without another input',12000);
 const beforePause=await run('writes');
 await move();await holdPause();
 await until('writes>'+beforePause+' && hasBytes(frames[0].pocket.machine.state())','pause snapshot');
 console.log('Two automatic snapshots, Continue card and byte-exact pause passed.');
 const names=['Slope','Flag','Pine'];
 for(let i=0;i<3;i++){
  if(i){await move();await holdPause()}
  await openBook();
  await run(`witnesses[${i}]=frames[0].pocket.machine.state();true`);
  const row='document.querySelectorAll("#book .slot")['+i+']';
  await game(row+'.querySelector("input").select();true');
  await call('Input.insertText',{text:names[i]});
  await click('#slots .slot:nth-child('+(i+1)+') .write');
  await until(`Array.from(saved.values()).filter(a=>a?.length===${n}&&witnesses[${i}].every((v,j)=>v===a[j])).length>=2`,'separate slot '+(i+1));
  await closeBook();
 }
 await openBook();
 const palette=await game(`(()=>{const p=document.querySelector('#palette');p.selectedIndex=(p.selectedIndex+1)%p.options.length;p.dispatchEvent(new Event('change',{bubbles:true}));return p.value})()`);
 assert(palette,'palette setting');
 if(!await game('document.querySelector("#resume").checked'))await click('#resume');
 await closeBook();await move();
 await run('frames[0].location.reload();true');
 await ready(2);
 assert(await run('!!window.leaving && hasBytes(leaving.bytes)'),'leave must save the final frame');
 assert(await run('frames[0].pocket.machine.cycles>=leaving.cycles'),'automatic resume lost progress');
 console.log('Reload retained final pagehide snapshot and resumed.');
 for(let i=2;i>=0;i--){
  await holdPause();await openBook();
  assert.equal(await game('document.querySelector("#palette").value'),palette);
  const row='document.querySelectorAll("#book .slot")['+i+']';
  assert.equal(await game(row+'.querySelector("input").value'),names[i]);
  await click('#slots .slot:nth-child('+(i+1)+') .read');
  await until(`(()=>{const a=frames[0].pocket.machine.state();return witnesses[${i}].every((v,j)=>a[j]===v)})()`,'restore slot '+(i+1));
  await closeBook()
 }
 console.log('Three named slots restored in reverse order, every byte matched. Palette retained.');
 await openBook();
 await click('#slots .slot:nth-child(2) .erase');
 await until('!hasBytes(witnesses[1]) && hasBytes(witnesses[2])','slot deletion without removing another slot');
 await closeBook();
 const initialByte=await drop();await move();await holdPause();
 await until('hasBytes(frames[0].pocket.machine.battery())','separate battery bytes');
 await click('#help');await click('#reset');
 await until('frames[0].pocket.machine.battery()?.[0]==='+((initialByte+1)&255),'cartridge RAM on restart');
 await openBook();await click('#resume');await closeBook();
 await run('frames[0].location.reload();true');
 await ready(3);
 await openBook();
 assert(!await game('document.querySelector("#resume").checked'),'resume preference');
 await closeBook();
 const after=await drop();
 assert.equal(after,(initialByte+2)&255,'battery data must load before first CPU instruction, even with resume off');
 await move();await holdPause();
 await until('hasBytes(frames[0].pocket.machine.state())','pause after battery restore');
 await run('window.rejectOneRead=true;frames[0].location.reload();true');
 await ready(4);
 const protectedCount=await run('writes');
 await move();await holdPause();await openBook();await click('#saveNow');
 await run('new Promise(resolve=>setTimeout(resolve,150))');
 assert.equal(await run('writes'),protectedCount,'cold startup after a read error must leave existing saves intact');
 assert(await game('document.querySelector("#saveReport").textContent.length>0'),'show save failure');
 console.log('A failed read blocked overwrites on automatic and explicit save.');
 const stats=await run('({reads,writes,missed,peak})');
 assert.equal(stats.missed,0,'writes must follow reads on each page load');
 assert(stats.peak<=32000000);
 assert.deepEqual(errors,[]);
 console.log('Isolated slot deletion and MBC1 battery across restart and reload passed. Resume preference retained.');
 console.log(JSON.stringify(stats));
 console.log('Local stand-in only. A posted page still needs verification.')
}
try{await test()}
catch(e){console.error(e.message,errors);process.exitCode=1}
finally{
 browser.kill();
 if(browser.exitCode==null&&browser.signalCode==null)await new Promise(r=>browser.once('exit',r));
 rmSync(here,{recursive:true,force:true})
}
