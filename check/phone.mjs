// Node 22 and Chromium. Real animation and audio clocks. No HTTP server.
import {spawn} from 'node:child_process'
import {readFileSync,writeFileSync,rmSync,mkdtempSync} from 'node:fs'
import {join} from 'node:path'
import assert from 'node:assert/strict'
import {fileURLToPath} from 'node:url'
const rate=Number(process.argv[2]||4)
const duration=process.argv.includes('--minute')?60:6
const width=390,height=844
const here=mkdtempSync(fileURLToPath(new URL('./.phone-',import.meta.url)))
const page=new URL('../index.html',import.meta.url).href
// Drive DevTools through pipes so the recording needs no network or debugging port.
const browser=spawn(process.env.CHROMIUM||'chromium',['--headless','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--hide-scrollbars','--mute-audio','--disable-background-networking','--disable-background-timer-throttling','--no-first-run','--remote-debugging-pipe','--user-data-dir='+join(here,'profile'),'about:blank'],{stdio:['ignore','ignore',process.env.DEBUG?'inherit':'ignore','pipe','pipe']})
let id=0,sessionId,buffer=''
const requests=new Map(), errors=[]
browser.stdio[4].setEncoding('utf8')
browser.stdio[4].on('data',s=>{
 buffer+=s;const msgs=buffer.split('\0');buffer=msgs.pop()
 for(const line of msgs){
  if(!line)continue
  const m=JSON.parse(line)
  if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.text)
  const cb=requests.get(m.id)
  if(cb){clearTimeout(cb.timer);requests.delete(m.id);m.error?cb.reject(Error(m.error.message)):cb.resolve(m.result)}
 }
})
function call(method,params={},sid=sessionId){
 return new Promise((resolve,reject)=>{
   const i=++id, timer=setTimeout(()=>{requests.delete(i);reject(Error('DevTools timeout on '+method))},30000+1000*duration)
   requests.set(i,{resolve,reject,timer})
   browser.stdio[3].write(JSON.stringify({id:i,method,params,sessionId:sid})+'\0')
 })
}
async function run(expression){
 const v=await call('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true,userGesture:true})
 if(v.exceptionDetails)throw Error(v.exceptionDetails.exception?.description||v.exceptionDetails.text)
 return v.result.value
}
async function key(code,down){
 const key=code.startsWith('Key')?code.slice(3).toLowerCase():code==='Space'?' ':code
 const vk={ArrowLeft:37,ArrowRight:39,ArrowUp:38,ArrowDown:40,ShiftLeft:16,Enter:13,Space:32,Backspace:8}[code]||(key.length===1?key.toUpperCase().charCodeAt(0):0)
 await call('Input.dispatchKeyEvent',{type:down?'rawKeyDown':'keyUp',code,key,windowsVirtualKeyCode:vk,nativeVirtualKeyCode:vk})
}
async function click(selector){
 const [x,y]=await run('(()=>{const a=document.querySelector('+JSON.stringify(selector)+');if(!a)throw Error("control unavailable");const r=a.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()')
 for(const type of ['mousePressed','mouseReleased'])await call('Input.dispatchMouseEvent',{type,x,y,button:'left',clickCount:1})
}
const sleep=ms=>new Promise(r=>setTimeout(r,ms))
async function tap(selector,ms=140){
 const [x,y]=await run('(()=>{const r=document.querySelector('+JSON.stringify(selector)+').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()')
 await call('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x,y}]})
 await sleep(ms)
 await call('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]})
}
// Observe the page's stereo mix in Chromium after its gain envelope.
// This diagnostic holds a 512 Hz square wave in both speakers.
function monitor(){
 const gain=AudioContext.prototype.createGain
 AudioContext.prototype.createGain=function(){
   window.output=gain.call(this);return window.output
 }
}
async function checkSignal(seconds){
 const mix=window.output, ctx=mix.context;
 const url='data:text/javascript;charset=utf-8,'+encodeURIComponent(`
 class Meter extends AudioWorkletProcessor{
  constructor(){super();this.n=this.silence=this.max=this.peak=this.cuts=this.disagreements=this.prior=this.longest=0;this.shortest=Infinity}
  process(inputs){
   const [l,r]=inputs[0];
   if(!l&&!this.n)return true;
   for(let i=0;i<(l?.length||128);i++){
    const a=l?l[i]:0;
    if(!this.n&&Math.abs(a)<.005)continue
    this.n++
    this.peak=Math.max(this.peak,Math.abs(a))
    if(r&&r[i]!==a)this.disagreements++
    if(Math.abs(a)<.0001)this.silence++
    else this.silence=0
    this.max=Math.max(this.max,this.silence)
    if(a>.01&&this.last<-.01){
     if(this.prior){
      const period=this.n-this.prior
      this.longest=Math.max(this.longest,period)
      this.shortest=Math.min(this.shortest,period)
     }
     this.prior=this.n;this.cuts++
    }
    if(Math.abs(a)>.01)this.last=a
    if(this.n===${seconds}*sampleRate)this.port.postMessage({hz:sampleRate,samples:this.n,peak:this.peak,unequalStereo:this.disagreements,maxNearSilentSamples:this.max,risingEdges:this.cuts,minPeriod:this.shortest,maxPeriod:this.longest})
   }
   return true
  }
 }
 registerProcessor('meter',Meter)`)
 await ctx.audioWorklet.addModule(url);
 const meter=new AudioWorkletNode(ctx,'meter');
 mix.connect(meter);meter.connect(ctx.destination);
 return new Promise((resolve,reject)=>{
  meter.port.onmessage=e=>{meter.disconnect();resolve(e.data)}
  setTimeout(()=>reject(Error('Signal window incomplete')),8000+seconds*1000)
 })
}
async function testAudio(){
 // Enable APU and two speakers. Pulse 2, 50 percent duty, max level,
 // frequency value 1792. No external music or firmware.
 const rom=Buffer.alloc(32768)
 rom.set([0xc3,0x50,0x01],0x100)
 rom[0x14d]=0xe7
 const program=[]
 for(const [reg,value] of [[0x26,0],[0x26,128],[0x24,119],[0x25,34],[0x16,128],[0x17,240],[0x18,0],[0x19,135]]){
  program.push(0x3e,value,0xe0,reg)
 }
 rom.set([...program,0x18,0xfe],0x150)
 await run(`(()=>{const dt=new DataTransfer();dt.items.add(new File([Uint8Array.from(atob('${rom.toString('base64')}'),c=>c.charCodeAt(0))],'pulse.gb'));window.dispatchEvent(new DragEvent('drop',{dataTransfer:dt}));return true})()`)
 await sleep(500)
 await tap('#sound',60)
 await sleep(300)
 const [start,t0,r0]=await run('[pocket.dropouts, performance.now(),pocket.machine.cycles]')
 const result=await run('('+checkSignal.toString()+')('+duration+')')
 const [end,t1,r1]=await run('[pocket.dropouts,performance.now(),pocket.machine.cycles]')
 result.gaps=end-start
 result.elapsedMs=Math.round(t1-t0)
 result.speed=+((r1-r0)/4194304*1000/(t1-t0)).toFixed(4)
 console.log(JSON.stringify(result))
 assert(result.peak>.01&&result.peak<1,'missing or clipped signal')
 assert.equal(result.gaps,0,'scheduling gap')
 assert.equal(result.unequalStereo,0,'channels differ')
 assert(result.minPeriod>result.hz/512*.8&&result.maxPeriod<result.hz/512*1.2,'irregular pulse at output')
 assert(result.maxNearSilentSamples<result.hz*.002,'dropout longer than one cycle')
 assert(Math.abs(result.risingEdges/duration-512)<6,'pitch error beyond scheduling tolerance')
}
try{
 const {targetId}=await call('Target.createTarget',{url:'about:blank'})
 sessionId=(await call('Target.attachToTarget',{targetId,flatten:true})).sessionId
 await call('Page.enable');await call('Runtime.enable')
 await call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:2,mobile:true})
 await call('Emulation.setTouchEmulationEnabled',{enabled:true})
 await call('Emulation.setCPUThrottlingRate',{rate})
 await call('Network.enable')
 await call('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:0,uploadThroughput:0})
 if(process.argv.includes('--audio'))await call('Page.addScriptToEvaluateOnNewDocument',{source:'('+monitor.toString()+')()'})
 // Local stand-in exercises the requested read/write contract without a service.
 await call('Page.addScriptToEvaluateOnNewDocument',{source:`
 window.calls=[];const values=new Map();
 window.disco={mine:{async get(k){calls.push('get');return values.get(k)},async set(k,v){calls.push('set');values.set(k,structuredClone(v))}}};
 window.mockPad=null;
 Object.defineProperty(navigator,'getGamepads',{value:()=>[mockPad]});
 `})
 await call('Page.navigate',{url:page})
 for(let i=0;i<100;i++){
  if(await run('Boolean(window.pocket?.frames)').catch(()=>false))break
  await sleep(80)
 }
 const version=await call('Browser.getVersion',{},undefined);
 const start=await run('pocket.readyMs')
 console.log(JSON.stringify({browser:version.product,width,height,rate,readyMs:Math.round(start)}))
 assert(await run("calls.includes('get')"))
 if(process.argv.includes('--audio'))await testAudio();
 else {
 await tap('#sound',50);await sleep(100)
 assert.equal(await run('pocket.muted'),false)
 await tap('[data-bit="16"]')
 const measure=()=>run('[performance.now(),pocket.frames,pocket.machine.cycles,pocket.dropouts]')
 const init=await measure()
 await key('ArrowRight',true);await sleep(620)
 assert(await run("!!(pocket.machine.buttons&1)"))
 await key('ArrowRight',false);
 await run('mockPad={buttons:[{pressed:true}],axes:[-1,0]};true')
 await sleep(480);assert.equal(await run("pocket.machine.buttons"),18)
 await run('mockPad=null')
 await sleep(duration===60?59000:9000)
 const end=await measure()
 const seconds=(end[0]-init[0])/1000
 const speed=(end[2]-init[2])/4194304/seconds
 console.log(JSON.stringify({seconds:+seconds.toFixed(3),fps:+((end[1]-init[1])/seconds).toFixed(2),speed:+speed.toFixed(4),audioSchedulingGaps:end[3]-init[3]}))
 if(process.argv.includes('--stall')){
   // A deliberate 135 ms main-thread block exceeds the 68 ms sound queue.
   // Observe recovery separately from the normal-speed measurement.
   const start=await measure()
   await run('(()=>{const deadline=performance.now()+135;while(performance.now()<deadline){};return true})()')
   await sleep(500)
   const after=await measure()
   await sleep(3500)
   const steady=await measure()
   const recovery=(steady[2]-after[2])*1000/4194304/(steady[0]-after[0])
   console.log(JSON.stringify({intentionalStallMs:135,initialGaps:after[3]-start[3],furtherGaps:steady[3]-after[3],speedAfter:+recovery.toFixed(4)}))
   assert(after[3]>start[3],'expected a gap from the control')
   assert(steady[3]===after[3]&&Math.abs(1-recovery)<.02,'did not recover')
 }
 assert(await run("calls.includes('set')"))
 const beforeRewind=await measure()
 await key('KeyR',true);await sleep(700);await key('KeyR',false)
 assert(await run('pocket.machine.cycles')<beforeRewind[2])
 await click('#scope')
 assert(await run("!document.getElementById('lab').hidden"))
 await sleep(200)
 assert(await run('pocket.machine.hits.some(Boolean)'))
 assert(await run("document.querySelector('#lab').classList.contains('dock')"))
 const thumbs=await run(`['[data-bit="2"]','[data-bit="16"]'].map((s,id)=>{
   const r=document.querySelector(s).getBoundingClientRect()
   return {x:r.x+r.width/2,y:r.y+r.height/2,id}
 })`)
 await call('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:thumbs})
 await sleep(240);assert.equal(await run('pocket.machine.buttons'),18)
 await call('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]})
 await click('#enlarge');await sleep(180)
 assert(await run("document.querySelector('#enlarge').getAttribute('aria-expanded')==='true'"))
 await click('#lab .close')
 console.log('Docked inspector kept Left and A available and expanded on request.')
 await key('Space',true);await key('Space',false)
 await sleep(200);assert(await run('pocket.paused'))
 const id=await run('pocket.machine.id')
 await tap('#shelf button:nth-child(2)');await sleep(500)
 assert.notEqual(await run('pocket.machine.id'),id)
 await tap('#shelf button:first-child');await sleep(500)
 assert.equal(await run('pocket.machine.id'),id)
 assert(await run('pocket.machine.cycles>4194304*2'))
 // A restored game should wait for the player. On rotation even a short
 // jump must survive until the player has a thumb back on the controls.
 assert(await run('pocket.paused'))
 const position=await run('pocket.machine.cycles')
 await sleep(300);assert.equal(await run('pocket.machine.cycles'),position)
 await tap('[data-bit="1"]',90)
 await sleep(150);assert(await run('!pocket.paused'))
 await call('Emulation.setDeviceMetricsOverride',{width:height,height:width,deviceScaleFactor:2,mobile:true})
 await sleep(300)
 assert(await run('pocket.paused'))
 const still=await run('pocket.machine.cycles')
 await sleep(300);assert.equal(await run('pocket.machine.cycles'),still)
 const contacts=await run(`['[data-bit="2"]','[data-bit="16"]'].map((s,id)=>{
   const r=document.querySelector(s).getBoundingClientRect()
   return {x:r.x+r.width/2,y:r.y+r.height/2,id}
 })`)
 await call('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:contacts})
 await sleep(300);assert.equal(await run('pocket.machine.buttons'),18)
 await call('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]})
 await sleep(160);assert.equal(await run('pocket.machine.buttons'),0)
 console.log('Restored snapshot held still. Rotation held still. Two landscape touches gave Left + A, then released.')
 const data=readFileSync(new URL('../games/Bloom.gb',import.meta.url)).toString('base64')
 await run(`(()=>{const dt=new DataTransfer();dt.items.add(new File([Uint8Array.from(atob('${data}'),c=>c.charCodeAt(0))],'sample.gb'));window.dispatchEvent(new DragEvent('drop',{dataTransfer:dt}));return true})()`)
 await sleep(380);assert.equal(await run('pocket.machine.model'),'DMG-B')
 assert.deepEqual(errors,[])
 console.log('Touch, keys, simulated standard gamepad, rewind, memory activity, pause, private save bridge, cartridge switch and file drop passed.')
 assert(start<2000,'startup beyond two seconds')
 assert(speed>=0.99&&speed<=1.01,'speed outside 1%')
 }
}finally{
 browser.kill();await new Promise(r=>browser.exitCode==null&&browser.signalCode==null?browser.once('exit',r):r());rmSync(here,{recursive:true,force:true})
}
