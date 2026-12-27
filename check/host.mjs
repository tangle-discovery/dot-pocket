// Second host for replay.cjs --hours split. Drives the actual installed player.
import {spawn} from 'node:child_process'
import {readFileSync,rmSync,mkdtempSync} from 'node:fs'
import {join} from 'node:path'
import assert from 'node:assert/strict'
import {fileURLToPath} from 'node:url'
const here=mkdtempSync(fileURLToPath(new URL('./.host-',import.meta.url)))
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
import {createHash} from 'node:crypto'
const sha=x=>createHash('sha256').update(x).digest('hex')
const game=readFileSync(new URL('../games/Orbit.gbc',import.meta.url))
const bytes=readFileSync(new URL('../core/machine.wasm',import.meta.url))
const html=readFileSync(new URL('../index.html',import.meta.url),'utf8')
assert(html.includes(bytes.toString('base64')))
assert(html.includes(game.toString('base64')))
const hours=!process.argv.includes('--short')
try{
 const {targetId}=await call('Target.createTarget',{url:'about:blank'})
 sessionId=(await call('Target.attachToTarget',{targetId,flatten:true})).sessionId
 await call('Page.enable')
 await call('Runtime.enable')
 await call('Network.enable')
 await call('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:0,uploadThroughput:0})
 await call('Page.navigate',{url:page})
 const deadline=Date.now()+15000
 while(!await run('!!window.pocket')){
  if(Date.now()>=deadline)throw Error('Player did not start')
  await new Promise(r=>setTimeout(r,50))
 }
 console.error((await call('Browser.getVersion')).product)
 console.log(JSON.stringify({wasm:sha(bytes),game:sha(game)}))
 // Run one segment per call. Chromium can service the UI between segments.
 await run(`(()=>{
   document.querySelector('#pause').click();
   const rom=Uint8Array.from(atob('${game.toString('base64')}'),c=>c.charCodeAt(0))
   const m=pocket.create(rom)
   const end=${(hours?7200:600)*4194304}
   let i=0, changes=0
   const marks=[], images=new Set()
   function hex(bytes){return Array.from(new Uint8Array(bytes),v=>v.toString(16).padStart(2,'0')).join('')}
   async function digest(bytes){return hex(await crypto.subtle.digest('SHA-256',bytes))}
   window.nextSegment=async()=>{
     const limit=Math.min(end,m.cycles+70224*240)
     while(m.cycles<limit){
       let mask=[0,1,0,8,2,4,0,2,1,4,8][Math.floor(i/28)%11]
       if(i%93<78)mask|=16
       if(i%600===40)mask|=128
       if(mask!==m.buttons){m.press(mask);changes++}
       m.step(Math.min(70224,end-m.cycles))
       if(i%120===0){marks.push(await digest(m.state()));images.add(await digest(m.screen))}
       i++
     }
     if(m.cycles<end)return null
     const state=m.state()
     return {dots:m.cycles,frames:m.frames,changes,distinctSampledImages:images.size,checkpoints:marks.length,
       sequence:await digest(new TextEncoder().encode(marks.join(''))),bytes:state.length,sha256:await digest(state)}
   }
 })()`)
 let count=0,result
 while(!(result=await run('nextSegment()'))){
  if(++count%100===0)console.error(count*240,'frames complete')
 }
 assert.equal(result.dots,(hours?7200:600)*4194304)
 assert(result.distinctSampledImages>20&&result.changes>500)
 assert.deepEqual(errors,[])
 console.log(JSON.stringify(result))
}finally{
 browser.kill()
 if(browser.exitCode==null&&browser.signalCode==null)await new Promise(r=>browser.once('exit',r))
 rmSync(here,{recursive:true,force:true})
}
