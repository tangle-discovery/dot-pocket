// Offline screen recorder. Usage: node capture.mjs shots.json [everyNthFrame]
// Node 22+, Chromium, ffmpeg. All paths are relative to the shot list.
import {spawn,spawnSync} from 'node:child_process'
import {readFileSync,writeFileSync,mkdirSync,rmSync,mkdtempSync} from 'node:fs'
import {join,resolve,dirname} from 'node:path'
import {pathToFileURL} from 'node:url'
import {once} from 'node:events'
const [source,everyN='1']=process.argv.slice(2)
const spec=JSON.parse(readFileSync(source,'utf8')), dir=dirname(resolve(source)), every=+everyN
const page=pathToFileURL(resolve(dir,spec.page)).href, out=process.env.CAPTURE_OUT?resolve(process.env.CAPTURE_OUT):resolve(dir,spec.out)
mkdirSync(out,{recursive:true})
const here=mkdtempSync(join(out,'.capture-'))
const {width=432,height=540,scale=2.5,fps=30,poster=0,crf=17}=spec
const file=n=>join(here,String(n).padStart(5,'0')+'.png')
const ff=(...args)=>{const r=spawnSync('ffmpeg',['-v','error','-y',...args],{stdio:'inherit'});if(r.status!==0)throw Error('ffmpeg could not complete')}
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
async function snap(file,clip=null){
 const {data}=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false,...(clip?{clip}:{})})
 writeFileSync(file,Buffer.from(data,'base64'))
}
// The page still runs its own animation and rendering code, with a fixed presentation clock.
function clock(){
 let t=0,id=0
 const next=new Map()
 window.requestAnimationFrame=f=>{next.set(++id,f);return id}
 window.cancelAnimationFrame=i=>next.delete(i)
 performance.now=()=>t
 window.recordTick=ms=>{
  t+=ms
  const frames=[...next.keys()]
  for(const id of frames){const f=next.get(id);next.delete(id);if(f)f(t)}
 }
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
async function shoot(scene){
 sessionId=undefined
 const {browserContextId}=await call('Target.createBrowserContext')
 const {targetId}=await call('Target.createTarget',{url:'about:blank',browserContextId})
 sessionId=(await call('Target.attachToTarget',{targetId,flatten:true})).sessionId
 await call('Page.enable');await call('Runtime.enable')
 await call('Emulation.setDeviceMetricsOverride',{width,height:scene.height||height,deviceScaleFactor:scale,mobile:!!spec.mobile})
 await call('Page.addScriptToEvaluateOnNewDocument',{source:'('+clock.toString()+')()'})
 await call('Page.navigate',{url:page+(scene.hash||'')})
 const start=Date.now()
 while(Date.now()-start<10000){
  const ready=await run('typeof recordTick==="function"&&document.readyState==="complete"').catch(()=>false)
  if(ready)break
 }
 if(!await run('typeof recordTick==="function"&&document.readyState==="complete"'))throw Error('Page did not load')
 for(let i=0;i<120&&spec.ready&&!await run(spec.ready);i++)await run('recordTick(1000/60)')
 if(spec.ready&&!await run(spec.ready))throw Error('Runner was not ready')
 if(scene.hideRate)await run('document.querySelector("#fps").style.visibility="hidden"')
 const count=Math.round(fps*scene.seconds),warm=Math.round(fps*(scene.warm||0))
 for(let j=-warm;j<count;j++){
  for(const [t,kind,what] of scene.actions||[]){
   if(Math.round(t*fps)!==j)continue
   if(kind==='game'){
    const selector='[aria-label="Play '+what+'"]';
    const selected='document.querySelector('+JSON.stringify(selector)+').getAttribute("aria-pressed")==="true"';
    if(!await run(selected))await click(selector);
    for(let i=0;i<300&&!await run(selected);i++)await run('recordTick(1)');
    if(!await run(selected))throw Error('Could not switch cartridge');
   }
   else if(kind==='click')await click(what)
   else if(kind==='down'||kind==='up')await key(what,kind==='down')
   else if(kind==='log')console.log(await run(what))
   else throw Error('Unexpected operation')
  }
  await run('recordTick('+500/fps+');recordTick('+500/fps+')')
  if(errors.length)throw Error(errors.join(' / '))
  if(spec.cover&&j===0){
   await run('document.querySelectorAll("#shelf,#tools").forEach(x=>x.style.visibility="hidden")');
   const [x,y,w,h]=await run('(()=>{const r=document.querySelector("#device").getBoundingClientRect();return [r.x,r.y,r.width,r.height]})()')
   const ratio=w/400, hCrop=420*ratio, wCrop=hCrop*1200/630;
   await snap(join(out,'start.png'),{x:x+(w-wCrop)/2,y:y-17*ratio,width:wCrop,height:hCrop,scale:1200/wCrop/scale})
   n++;break;
  }
  if(j>=0&&j%every===0){
   const top=(scene.reframes||[]).reduce((y,[at,pixel])=>j>=Math.round(at*fps)?pixel:y,scene.top||0)
   await snap(file(n++),scene.height?{x:0,y:top,width,height,scale:1}:null)
   if(spec.crop&&spec.crop.at===n-1){
    const rect=await run('(()=>{const r=document.querySelector('+JSON.stringify(spec.crop.selector)+').getBoundingClientRect();return [r.x,r.y,r.width,r.height]})()')
    const [x,y,w,h]=rect,ratio=w/1200
    await snap(join(out,'start.png'),{x,y:y+(h-ratio*630)*spec.crop.position,width:w,height:ratio*630,scale:1/ratio/scale})
   }
  }
 }
 sessionId=undefined;await call('Target.disposeBrowserContext',{browserContextId})
}
let n=0
try{
 for(const scene of spec.scenes)await shoot(scene)
 const input=['-framerate',String(fps),'-i',join(here,'%05d.png')]
 if(spec.cover){console.log('Cover ready')}else if(every>1){
  const across=Math.min(6,n)
  ff(...input,'-vf','scale=230:-2,tile='+across+'x'+Math.ceil(n/across)+':padding=4','-frames:v','1',join(out,'sheet.png'))
 }else{
  ff(...input,'-an','-c:v','libx264','-threads','2','-preset','fast','-crf',String(crf),'-pix_fmt','yuv420p','-movflags','+faststart',join(out,'film.mp4'))
  writeFileSync(join(out,'film.png'),readFileSync(file(Math.round(poster*fps))))
 }
 console.log(n+' frames recorded')
}finally{
 browser.kill()
 if(browser.exitCode===null&&browser.signalCode===null)await once(browser,'exit')
 rmSync(here,{recursive:true,force:true})
}
