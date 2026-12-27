// The post owns identity. Only game state and preferences cross this boundary.
// Read once before any write to a key, and serialize updates over cartridge changes.
const privateAPI=globalThis.disco?.mine;
const dbKey='dot-settings-v1', directoryKey='dot-files-v1';
const prefs={muted:true,palette:0,resume:true,last:0};
const saveKey=g=>'dot-v1-'+g.id.toString(16)+'-'+g.model.toLowerCase();
const seen=new Set();
let directory={},saving=Promise.resolve(),lastRecorded=-1,active=false;
let slots=[],names=[],storageFailed=false,openedId=0;
const volatileSaves=new Map();
let tabOnly=false,readFailed=false;
const protectedMessage='Could not read saves. Reload to retry. Existing saves are protected.';
function protectSaves(){
 readFailed=storageFailed=true;report(protectedMessage)
}
function storageLabel(){
 return storageFailed?'Storage unavailable. ':privateAPI?'Private to this reader. ':tabOnly?'Until reload or close. ':'Stored in this browser. '
}
const localDB=()=>{
 if(!localDB.db)localDB.db=new Promise((res,rej)=>{
  const req=indexedDB.open('DotPocket',1);
  req.onupgradeneeded=()=>req.result.createObjectStore('carts');
  req.onsuccess=()=>res(req.result);req.onerror=()=>rej(req.error)
 });
 return localDB.db
};
async function storeGame(key,...values){
 const writing=values.length>0,value=values[0];
 if(privateAPI)return writing?disco.mine.set(key,value):disco.mine.get(key);
 let db;
 if(!tabOnly)try{db=await localDB()}catch{tabOnly=true}
 if(tabOnly){
  if(!writing)return structuredClone(volatileSaves.get(key));
  if(value===undefined)volatileSaves.delete(key);else volatileSaves.set(key,structuredClone(value));
  return
 }
 return new Promise((res,rej)=>{
  const tx=db.transaction('carts',writing?'readwrite':'readonly'),s=tx.objectStore('carts');
  const q=writing?(value===undefined?s.delete(key):s.put(value,key)):s.get(key);
  tx.oncomplete=()=>res(q.result);tx.onabort=()=>rej(tx.error)
 })
}
async function readValue(k){
 try{
  const v=await storeGame(k);
  seen.add(k);return v
 }catch(e){protectSaves();throw e}
}
async function put(k,v){
 if(!seen.has(k))await readValue(k);
 if(readFailed)throw Error('protected');
 await storeGame(k,v)
}
async function writeBytes(key,data){
 // Leave room for settings, the directory, slot names and the Continue card.
 const n=data?.byteLength||0;
 const used=Object.values(directory).reduce((a,b)=>a+b,0)-(directory[key]||0);
 if(n+used>30_000_000)throw Error('quota');
 await put(key,data);
 if(n)directory[key]=n;else delete directory[key]
}
function report(s){
 if($('book').open)$('saveReport').textContent=s;else notice(s)
}
function enqueue(work){
 saving=saving.then(work).catch(e=>{
  if(readFailed)report(protectedMessage);
  else if(e?.message==='quota')report('Save space full. Clear an unused slot.');
  else if(!storageFailed)report('Saving unavailable. Keep this tab open.');
  storageFailed=true;return false
 });
 return saving
}
async function initStorage(){
 try{
  const [s,list]=await Promise.all([readValue(dbKey),readValue(directoryKey),readValue('card')]);
  if(list&&typeof list==='object')directory=list;
  if(s){
   prefs.muted=s.muted!==false;prefs.resume=s.resume!==false;
   prefs.last=Number.isInteger(s.last)?s.last:0;
   prefs.palette=[0,1,2].includes(s.palette)?s.palette:0
  }
 }catch{storageFailed=true}
 $('resume').checked=prefs.resume;$('palette').value=prefs.palette;
 if(!prefs.muted){
  muted=false;pressed($('sound'),true);
  const wake=e=>{
   if(!muted&&e.target.closest?.('#sound')==null)enableAudio().catch(()=>{muted=true;pressed($('sound'),false)});
   window.removeEventListener('pointerdown',wake,true);window.removeEventListener('keydown',wake,true)
  };
  window.addEventListener('pointerdown',wake,true);window.addEventListener('keydown',wake,true)
 }
}
function changeSettings(){
 prefs.resume=$('resume').checked;
 prefs.palette=+$('palette').value;prefs.muted=muted;
 const value={...prefs};enqueue(()=>put(dbKey,value));
 if(machine)draw()
}
$('resume').onchange=$('palette').onchange=changeSettings;
async function pull(g){
 await saving;
 const key=saveKey(g);
 try{
  const [snap,battery,labels]=await Promise.all([readValue(key),readValue(key+'-ram'),readValue(key+'-names')]);
  return {snap,battery,labels:labels||[]}
 }catch{storageFailed=true;return {labels:[]}}
}
function persist(explicit=false){
 if(readFailed){
  if(explicit)report(protectedMessage);
  return saving
 }
 if(!machine||(!explicit&&!active&&!edited&&!machine.hasBattery))return saving;
 if(!explicit&&lastRecorded===machine.cycles&&!edited)return saving;
 const n=epoch,key=saveKey(machine),name=index<0?'My cartridge':title;
 const snap=machine.state(),battery=machine.battery();
 active=true;edited=false;lastSave=performance.now();lastRecorded=machine.cycles;
 prefs.last=index;
 const settings={...prefs};
 return enqueue(async()=>{
   if(battery)await writeBytes(key+'-ram',battery);
   await writeBytes(key,snap);
   if(privateAPI)await put('card',name+' · Dot Pocket');
   await put(dbKey,settings);
   await put(directoryKey,{...directory});
   storageFailed=false;
   if(n===epoch){
    $('autosave').textContent=battery?'Progress and battery saved':'Progress saved';
    if(explicit)report('Saved')
   }
   return true
 })
}
function slotName(i){return 'Slot '+(i+1)}
function showSlots(){
 for(let i=0;i<3;i++){
  const row=slots[i],v=names[i];
  row.querySelector('input').value=v?.name||'';
  row.querySelector('.read').disabled=row.querySelector('.erase').disabled=!v;
  row.querySelector('.read').title=v?'Load '+v.name:'Empty slot'
 }
}
for(let i=0;i<3;i++){
 const row=document.createElement('div');row.className='slot';
 row.innerHTML='<input type="text" autocomplete="off" maxlength="22" aria-label="Name '+slotName(i)+'" placeholder="'+slotName(i)+'"><button class="write">Save</button><button class="read">Load</button><button class="erase" aria-label="Clear '+slotName(i)+'">×</button>';
 $('slots').append(row);slots.push(row);
 const act=fn=>async()=>{
  if(!machine)return;
  const key=saveKey(machine),id=epoch;
  const lock=Array.from($('slots').querySelectorAll('button'));
  for(const b of lock)b.disabled=true;
  try{await fn(key,key+'-slot-'+i,id)}
  finally{
   for(const b of lock)b.disabled=false;
   if(id===epoch)showSlots()
  }
 };
 row.querySelector('input').onkeydown=e=>{
  if(e.key==='Enter'&&!e.isComposing){e.preventDefault();row.querySelector('.write').click()}
 };
 row.querySelector('.write').onclick=act(async(key,k,id)=>{
  const label=row.querySelector('input').value.trim()||slotName(i);
  const value=machine.state(),updated=names.slice();updated[i]={name:label};
  await enqueue(async()=>{
   await writeBytes(k,value);await put(key+'-names',updated);await put(directoryKey,{...directory});
   if(id===epoch){names=updated;report('Saved · '+label)}
  })
 });
 row.querySelector('.read').onclick=act(async(key,k,id)=>{
  await saving;
  try{
   const v=await readValue(k);if(epoch!==id)return;
   machine.load(v);edited=active=true;lastRecorded=-1;historyQ=[];draw();
   wasPaused=true;$('book').close();waitForPlay('Loaded · '+names[i].name);
   persist()
  }catch{report('Could not read that slot.')}
 });
 row.querySelector('.erase').onclick=act(async(key,k,id)=>{
  const updated=names.slice();updated[i]=null;
  await enqueue(async()=>{
   await writeBytes(k,undefined);await put(key+'-names',updated);await put(directoryKey,{...directory});
   if(id===epoch){names=updated;report('Cleared · '+slotName(i))}
  })
 })
}
$('saves').onclick=()=>{
 if(!machine||changing)return;
 release();wasPaused=paused;pause(true);persist();openedId=epoch;
 $('bookTitle').textContent=title;
 $('autosave').textContent=machine.hasBattery?'Progress + battery':'Automatic save';
 $('saveReport').textContent=readFailed?protectedMessage:storageFailed?'Storage is unavailable here.':'';
 $('storageNote').textContent=storageLabel()+
 'Saves while playing and on pause. Reopen your own cartridge to continue.';
 showSlots();$('book').showModal()
};
$('book').querySelector('.close').onclick=()=>$('book').close();
$('book').onclose=()=>{if(epoch===openedId)pause(wasPaused);$('saves').blur()};
$('saveNow').onclick=()=>persist(true);
