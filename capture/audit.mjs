// Run the delivered viewer on local files and check live PNG comparisons.
import {spawn,spawnSync} from 'node:child_process'
import {readFileSync,mkdtempSync,rmSync} from 'node:fs'
import {join,resolve} from 'node:path'
import {once} from 'node:events'
import {fileURLToPath} from 'node:url'
import assert from 'node:assert/strict'
const args=process.argv.slice(2), archive=args.find(x=>!x.startsWith('--')), rgb=args.includes('--rgb'),glyphs=args.includes('--glyphs')
const captures=args.find(x=>x.startsWith('--captures='))?.slice(11)
const memory=args.includes('--memory')||!!captures
if(!archive)throw Error('Usage: node capture/audit.mjs game-boy-test-roms-v7.0.zip [--all] [--rgb | --glyphs | --memory]')
if(+rgb + +glyphs + +memory>1)throw Error('Run each audit separately.')
const html=new URL('../bench.html',import.meta.url)
const saved=JSON.parse(readFileSync(new URL('../score.json',import.meta.url)))
const data=readFileSync(html,'utf8').split('const rows=')[1].split(', el=id')[0]
assert.deepEqual(JSON.parse(data),saved,'Rebuild bench.html after the latest score.')
const selected=[],seen=new Set()
for(const [i,r] of saved.entries())for(const [j,c] of r.checks.entries()){
 if(memory){
  if(captures&&!['DMA dump','dump SHA256'].includes(c.oracle))continue
  if(['SGB','SGB2'].includes(c.model)||!['FF82','FF80','C003','8000','registers','HALT with IE=0','VRAM SHA256','cart RAM','DMA dump','dump SHA256','palette dump'].includes(c.oracle))continue
 }else if(glyphs?!['glyphs','interrupt digits'].includes(c.oracle):c.oracle!=='png')continue
 const key=[r.suite,c.model,c.pass].join('/')
 if(!args.includes('--all')&&(c.dots>16000000||seen.has(key)))continue
 seen.add(key)
 selected.push([i,j])
}
const here=mkdtempSync(fileURLToPath(new URL('./.audit-',import.meta.url)))
if(rgb)try{
 const worker=fileURLToPath(new URL('native.py',import.meta.url))
 const result=spawnSync(process.env.PYTHON||'python3',[worker,resolve(archive),here],
  {input:JSON.stringify(selected),stdio:['pipe','inherit','inherit']})
 if(result.error)throw result.error
 assert.equal(result.status,0,'Could not reproduce native LCD frames.')
}catch(e){rmSync(here,{recursive:true,force:true});throw e}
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
   const i=++id, timer=setTimeout(()=>{requests.delete(i);reject(Error('DevTools timeout on '+method))},180000)
   requests.set(i,{resolve,reject,timer})
   browser.stdio[3].write(JSON.stringify({id:i,method,params,sessionId:sid})+'\0')
 })
}
async function run(expression){
 const v=await call('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true,userGesture:true})
 if(v.exceptionDetails)throw Error(v.exceptionDetails.exception?.description||v.exceptionDetails.text)
 return v.result.value
}

try{
 const {targetId}=await call('Target.createTarget',{url:'about:blank'})
 sessionId=(await call('Target.attachToTarget',{targetId,flatten:true})).sessionId
 await call('Page.enable');await call('Runtime.enable')
 await call('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true})
 await call('Emulation.setTouchEmulationEnabled',{enabled:true})
 await call('Network.enable')
 await call('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:0,uploadThroughput:0})
 await call('Page.navigate',{url:html.href})
 const until=Date.now()+30000
 while(!await run('document.readyState==="complete"&&!!document.querySelector("#openFile")&&typeof replay==="function"').catch(()=>false)){
  if(Date.now()>until)throw Error('Viewer did not open')
 }
 const {root}=await call('DOM.getDocument')
 const input=await call('DOM.querySelector',{nodeId:root.nodeId,selector:'#openFile'})
 await call('DOM.setFileInputFiles',{nodeId:input.nodeId,files:[resolve(archive)]})
 const loaded=await run(`new Promise(resolve=>{
  const deadline=performance.now()+30000
  function poll(){
   if(source&&coords)resolve(true)
   else if(performance.now()>deadline)resolve(false)
   else requestAnimationFrame(poll)
  }
  poll()
 })`)
 assert(loaded,'Please provide the pinned v7.0 archive.')
 // Even if the initial demonstration passes, exercise navigation
 // with the first failed picture or glyph check in this sweep.
 if(!await run('differences.length>1')){
  await run(`(async()=>{
   const wants=c=>!c.pass&&c.oracle==='${glyphs?'glyphs':'png'}'
   const row=rows.find(r=>r.checks.some(wants))
   if(row)await replay(row,row.checks.findIndex(wants),false)
  })()`)
 }
 if(await run('differences.length>1')){
  const [x,y]=await run(`(()=>{
   const b=el('nextPixel');b.scrollIntoView({block:'center'})
   const r=b.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]
  })()`)
  await call('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x,y}]})
  await call('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]})
  await run('new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)))')
  assert(await run('currentPixel===1'),'Could not select the next differing pixel by touch.')
 }
 await run("el('clear').click();scrollTo(0,0)")
 assert.equal(await run('matches.length'),saved.length)
 let count=0, misses=0, diverged=0
 for(const [i,j] of selected){
  const r=saved[i], c=r.checks[j]
  const actual=await run(`(async()=>{
   await replay(rows[${i}],${j},false)
   if(${memory})return liveValue??el('live').textContent
   if(${glyphs})return observedGlyphs??el('live').textContent
   return coords?(differences.length?differences.length+' mismatches':'all pixels'):el('live').textContent
  })()`)
  if(captures){
   const stem=r.rom.split('/').pop().replace(/\.gbc?$/,'')
   const file=c.oracle==='DMA dump'?join('oamdma',stem+(c.model==='DMG-B'?'_dmg08':'')+'.dump'):
                                     stem+(c.model==='DMG-B'?'_dmg08':'_cgb')+'.bin'
   const picker=await call('DOM.querySelector',{nodeId:root.nodeId,selector:'#captureFile'})
   await call('DOM.setFileInputFiles',{nodeId:picker.nodeId,files:[resolve(captures,file)]})
   const result=await run(`new Promise((done,reject)=>{
     const end=performance.now()+5000
     function check(){
       const status=el('rawStatus').textContent
       if(status.includes('matches the verified capture'))return done('match')
       if(status.includes('Capture ')){
         const first=status
         if(!el('rawMove').hidden){
           el('afterByte').click()
           if(first===el('rawStatus').textContent)return reject(Error('Next difference failed'))
           el('beforeByte').click()
           if(first!==el('rawStatus').textContent)return reject(Error('Previous difference failed'))
         }
         const mark=el('byteText').querySelector('mark').getBoundingClientRect(),view=el('byteText').getBoundingClientRect()
         if(mark.top<view.top||mark.bottom>view.bottom)return reject(Error('Highlighted byte outside view'))
         return done(first)
       }
       if(performance.now()>end)return reject(Error(status))
       requestAnimationFrame(check)
     }
     check()
   })`)
   assert.equal(result==='match',c.pass)
   console.log(file,result)
  }
  if(rgb){
   const native=readFileSync(join(here,i+'-'+j+'.rgb'))
   const live=Buffer.from(await run(`(()=>{
    if(!coords)throw Error(el('live').textContent)
    let raw=''
    const data=coords[0]
    for(let n=0;n<data.length;n+=4)raw+=String.fromCharCode(data[n],data[n+1],data[n+2])
    return btoa(raw)
   })()`),'base64')
   assert.equal(live.length,native.length)
   if(!live.equals(native)){
    const px=Math.floor(live.findIndex((v,n)=>v!==native[n])/3)
    const colour=buf=>'#'+buf.subarray(px*3,px*3+3).toString('hex')
    console.log(r.rom,c.model,'first RGB difference at',px%160,Math.floor(px/160),'native',colour(native),'browser',colour(live))
    diverged++
   }
  }
  count++
  if(process.env.PROGRESS&&count%100===0)console.error(count,'of',selected.length)
  if(actual!==c.got){
   console.log(r.rom,c.model,'native',c.got,'browser',actual)
   misses++
  }
 }
 if(memory)console.log(count,'register or memory readings,',misses,'differences between native and browser output.')
 else if(glyphs)console.log(count,'glyph readings,',misses,'differences between native and browser output.')
 else console.log(count,'PNG comparisons,',misses,'differences between native and browser mismatch counts.')
 if(rgb)console.log(count,'full RGB comparisons,',diverged,'frames with a difference between native and browser output.')
 assert(count>0)
 assert.equal(diverged,0)
 assert.equal(misses,0)
 assert.deepEqual(errors,[])
}finally{
 browser.kill()
 if(browser.exitCode===null&&browser.signalCode===null)await once(browser,'exit')
 rmSync(here,{recursive:true,force:true})
}
