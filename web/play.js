const $=id=>document.getElementById(id);
function bytes(s){
 if(Uint8Array.fromBase64)return Uint8Array.fromBase64(s);
 const text=atob(s),out=new Uint8Array(text.length);
 for(let i=0;i<out.length;i++)out[i]=text.charCodeAt(i);
 return out
}
const lcd=$('lcd').getContext('2d',{alpha:false});
let machine,source,title,index=-1,build,epoch=0,paused=false,rewinding=false,muted=true,edited=false;
let frames=0,historyQ=[],stamp=0,lastSave=0,dots=0;
let last=0,elapsed=0,messageTimer,rateTime=0,rateFrames=0,backTime=0,playingSince=0;
let ac,bus,until=0,dropouts=0,scheduled=new Set();
const buttons=[...document.querySelectorAll('[data-bit]')],touch=new Map(),keys=new Set();
const keymap={ArrowUp:4,ArrowDown:8,ArrowLeft:2,ArrowRight:1,KeyW:4,KeyS:8,KeyA:2,KeyD:1,KeyX:16,KeyZ:32,Enter:128,ShiftLeft:64,ShiftRight:64,Backspace:64};
let waitingInput=false,pendingButtons=0,tapA=0,reading,changing=false,requested;
let padMask=0,backPad=false,backKey=false,backTouch=false,mask=0;
const DOTS=70224,PERIOD=1000*DOTS/4194304;
function notice(t,ms=2300){
 clearTimeout(messageTimer);$('notice').textContent=t;$('notice').hidden=false;
 messageTimer=setTimeout(()=>$('notice').hidden=true,ms)
}
function pressed(el,on){el.setAttribute('aria-pressed',String(on))}
function update(){
 let m=padMask;
 for(const k of keys)m|=keymap[k];
 for(const v of touch.values())m|=v;
 if(m!==mask){
   if(m&&waitingInput&&!$('guide').open&&!$('book').open)pause(false);
   // A complete tap can fit between two animation callbacks.
   if(!paused&&!rewinding)pendingButtons|=m&~mask&240;
   mask=m;
   for(const el of buttons)el.classList.toggle('held',!!(el.dataset.bit&m));
   $('pad').style.setProperty('--dx',((m&1?2:0)-(m&2?2:0))+'px');
   $('pad').style.setProperty('--dy',((m&8?2:0)-(m&4?2:0))+'px');
   if(m)edited=active=true;
 }
 const rewind=backTouch||backKey||backPad;
 if(rewind!==rewinding){
  rewinding=rewind;stopSound();backTime=0;
  document.body.classList.toggle('back',rewind);$('rewind').classList.toggle('held',rewind);
  if(rewind&&!historyQ.length)notice('Rewind fills as you play.',1200)
 }
}
function release(){
 pendingButtons=tapA=0;touch.clear();keys.clear();padMask=0;backTouch=backKey=backPad=false;update()
}
function handlePad(e){
 const r=$('pad').getBoundingClientRect(),x=(e.clientX-r.left)/r.width-.5,y=(e.clientY-r.top)/r.height-.5;
 const min=Math.max(.105,.47*Math.max(Math.abs(x),Math.abs(y)));
 touch.set(e.pointerId,(x>min?1:x<-min?2:0)|(y>min?8:y<-min?4:0));update()
}
function finger(el,action){
 el.onpointerdown=e=>{
  e.preventDefault();el.setPointerCapture(e.pointerId);action(e,true);
 };
 el.onlostpointercapture=e=>action(e,false)
}
finger($('pad'),(e,on)=>{if(on)handlePad(e);else{touch.delete(e.pointerId);update()}});
$('pad').onpointermove=e=>{if($('pad').hasPointerCapture(e.pointerId))handlePad(e)};
for(const el of buttons)if(el.dataset.bit>=16)finger(el,(e,on)=>{
 if(on)touch.set(e.pointerId,+el.dataset.bit);else touch.delete(e.pointerId);update()
});
// The play triangle, retry symbol and ships are drawn by the bundled
// games. Make their screens an extra A button, even for a very short tap.
finger($('lcd'),(e,on)=>{
 if(index<0){if(on&&waitingInput)pause(false);return}
 if(on){if(paused)pause(false);touch.set(e.pointerId,16);tapA=3}
 else touch.delete(e.pointerId);
 update()
});
finger($('rewind'),(e,on)=>{backTouch=on;update()});
function poll(){
 let pads;
 try{pads=navigator.getGamepads?.()}catch{return} // Frame policy may deny gamepads.
 let m=0,b=false;
 for(let i=0;pads&&i<pads.length;i++){
  const g=pads[i];if(!g)continue;
  const down=k=>g.buttons[k]?.pressed;
  m|=(down(15)||g.axes[0]>.42?1:0)|(down(14)||g.axes[0]<-.42?2:0)|(down(12)||g.axes[1]<-.42?4:0)|(down(13)||g.axes[1]>.42?8:0)|(down(0)?16:0)|(down(1)||down(2)?32:0)|(down(8)?64:0)|(down(9)?128:0);
  b||=down(6)
 }
 if(m!==padMask||b!==backPad){padMask=m;backPad=b;update()}
}
function key(e,on){
 if(e.ctrlKey||e.metaKey||e.altKey||$('guide').open||$('book').open)return;
 const k=e.code;
 if(k in keymap){
  if(k==='Enter'&&document.activeElement?.matches('button:focus-visible'))return;
  e.preventDefault();if(on)keys.add(k);else keys.delete(k);update()
 }else if(k==='KeyR'){backKey=on;update()}
 else if(on&&!e.repeat){
  
  const id={KeyK:'saves',KeyM:'sound',KeyI:'scope',Space:'pause',Slash:'help',KeyO:'file',Escape:$('lab').hidden?'':'scope'}[k];
  if(id){e.preventDefault();$(id).click()}
 }
}
// Leave Tab focus alone. A pointer click should never steal Start.
document.addEventListener('click',e=>{
 if(e.detail>0)e.target.closest?.('button')?.blur()
},true);
window.onkeydown=e=>key(e,true);window.onkeyup=e=>key(e,false);
window.onblur=()=>{release();persist()};
document.addEventListener('visibilitychange',()=>{last=0;if(document.hidden){persist();stopSound();release()}});
window.onpagehide=()=>persist();
// Stereo packets use the emulated rate. Adjust scheduling slightly for drift
// between the browser audio clock and its animation clock.
function stopSound(){
 if(ac){
  const t=ac.currentTime;
  bus.gain.cancelScheduledValues(t);bus.gain.setTargetAtTime(0,t,.004);
  for(const s of scheduled)s.stop(t+.025);
  scheduled.clear()
 }
 until=0
}
async function enableAudio(){
  if(!ac){ac=new AudioContext({latencyHint:'interactive'});bus=ac.createGain();bus.gain.value=0;bus.connect(ac.destination)}
  await ac.resume()
}
$('sound').onclick=async()=>{
 try{
  if(muted)await enableAudio();
  muted=!muted;pressed($('sound'),!muted);changeSettings();
  if(muted)stopSound()
 }catch{notice('Audio unavailable in this browser.')}
};
function playSound(data){
 if(!ac||muted||paused||rewinding||!data.length||ac.state!=='running')return;
 const now=ac.currentTime;
 if(until<now+.004){
   if(until)dropouts++;
   until=now+.068;bus.gain.cancelScheduledValues(now);bus.gain.setTargetAtTime(.65,until,.008)
 }
 const ahead=until-now;
 const buf=ac.createBuffer(2,data.length/2,48000);
 for(let c=0;c<2;c++){
  const dest=buf.getChannelData(c);
  for(let j=0;j<dest.length;j++)dest[j]=data[2*j+c]/32768
 }
 const src=ac.createBufferSource();src.buffer=buf;src.connect(bus);
 const rate=1+Math.max(-.008,Math.min(.008,(ahead-.07)*.16));
 src.playbackRate.value=rate;src.start(until);until+=buf.duration/rate;
 scheduled.add(src);src.onended=()=>scheduled.delete(src)
};
function waitForPlay(message){
 release();pause(true);waitingInput=true;
 notice(message+' · Press a button to play',3600)
}
function pause(p){
 if(!p&&waitingInput){
   waitingInput=false;clearTimeout(messageTimer);$('notice').hidden=true
 }
 paused=p;pressed($('pause'),p);document.body.classList.toggle('paused',p);
 $('pause').dataset.tip=(p?'Play':'Pause')+' · Space';
 $('pause').setAttribute('aria-label',p?'Play':'Pause');
 last=0;elapsed=0;if(p)stopSound()
}
const tinted=new ImageData(160,144),inks=new Uint32Array(tinted.data.buffer);
const tints=[[],[0xff242819,0xff45633e,0xff74a5a2,0xff9edcf0],[0xff222134,0xff354a8c,0xff518dec,0xff9ae3ff]];
function draw(){
 if(machine.model==='DMG-B'&&prefs.palette){
  const shade=tints[prefs.palette],data=machine.screen;
  for(let i=0;i<inks.length;i++)inks[i]=shade[data[i*4]>>6];
  lcd.putImageData(tinted,0,0)
 }else lcd.putImageData(new ImageData(machine.screen,160,144),0,0);
 if(!$('lab').hidden)inspect()
}
async function mount(rom,label,num=-1,reset=false){
 if(num<0&&(!rom||rom.length%16384||rom.length<32768||rom.length>8388608)){
  notice('Choose an uncompressed .gb or .gbc cartridge (32 KiB to 8 MiB).',3800);return
 }
 let next;
 try{
   if(num<0){
    let sum=0;
    for(let i=0x134;i<0x14d;i++)sum=(sum-rom[i]-1)&255;
    if(sum!==rom[0x14d])throw Error('Invalid Game Boy header. Use an uncompressed ROM.')
   }
   next=build(rom)
 }catch(e){notice(e.message,5000);return}
 const resetBattery=reset&&machine?machine.battery():null;
 if(!reset)persist();
 const n=++epoch;changing=true;pause(true);release();
 await reading;
 if(n!==epoch)return;
 let saved;
 const record=await pull(next);
 if(!reset&&prefs.resume)saved=record.snap;
 if(n!==epoch)return;
 changing=false;names=record.labels;
 if(saved)try{next.load(saved)}catch{saved=undefined;protectSaves()}
 const battery=resetBattery||record.battery;
 if(!saved&&battery)try{next.loadBattery(battery)}catch{protectSaves()}
 active=reset||!!saved||num<0;lastRecorded=-1;
 machine=next;source=rom;title=label;index=num;historyQ=[];frames=0;rateFrames=0;rateTime=lastSave=performance.now();
 edited=reset;pause(false);
 if(document.activeElement?.matches('#shelf button'))document.activeElement.blur();
 switchBank(0);machine.trace(!$('lab').hidden);
 $('chip').textContent=machine.model;
 [...$('shelf').children].forEach((b,i)=>pressed(b,i===num));
 if(!saved){for(let i=0;i<8;i++)machine.step(DOTS)}
 else waitForPlay('Restored')
 draw();if(reset)persist();
}
function fatal(e){
 pause(true);
 $('notice').hidden=false;clearTimeout(messageTimer);$('notice').textContent='Console stopped. '+e.message;
}
function runFrame(){
 const held=mask|pendingButtons|(tapA>0?16:0);
 pendingButtons=0;if(tapA>0)tapA--;
 if(machine.buttons!==held)machine.press(held);
 machine.step(DOTS);frames++;rateFrames++;
 playSound(machine.audio);
 if(!(frames%6)){
  if(historyQ.length>=160)historyQ.shift();
  historyQ.push(machine.state())
 }
}
function animate(t){
 requestAnimationFrame(animate);
 if(!machine||changing||document.hidden||$('guide').open||$('book').open)return;
 try{
  poll();
  if(rewinding){
   if(historyQ.length&&t>=backTime){
    machine.load(historyQ.pop());edited=true;draw();backTime=t+43
   }
   last=0;return
  }
  if(paused)return;
  elapsed+=last?Math.max(0,Math.min(100,t-last)):PERIOD;
  last=t;
  let n=0;
  while(elapsed>=PERIOD&&n<5){runFrame();elapsed-=PERIOD;n++}
  if(n)draw();
  if(t-rateTime>1000){$('fps').textContent=(rateFrames*1000/(t-rateTime)).toFixed(1)+' fps';rateTime=t;rateFrames=0}
  if(t-lastSave>6000&&(active||edited||machine.hasBattery))persist()
 }catch(e){fatal(e)}
}
$('pause').onclick=()=>{pause(!paused);if(paused&&machine){active=true;persist()}};
$('file').onclick=()=>$('rom').click();
async function openFile(f){
 if(!f)return;
 if($('guide').open||$('book').open)return report('Close the menu before opening a cartridge.');
 if(f.size>8388608)return notice('Cartridge exceeds 8 MiB.');
 try{
  const data=new Uint8Array(await f.arrayBuffer());
  if(!$('guide').open&&!$('book').open)await (requested=mount(data,f.name))
 }catch(e){notice('Cannot open file. '+e.message)}
}
$('rom').onchange=e=>{openFile(e.target.files[0]);e.target.value=''};
window.ondragover=e=>{e.preventDefault();document.body.classList.add('drop')};
window.ondragleave=e=>{if(!e.relatedTarget)document.body.classList.remove('drop')};
window.ondrop=e=>{e.preventDefault();document.body.classList.remove('drop');openFile(e.dataTransfer.files[0])};
$('scope').onclick=()=>{
 const active=$('lab').hidden;$('lab').hidden=!active;pressed($('scope'),active);
 if(!active)$('enlarge').setAttribute('aria-expanded','false');
 sizeLab();
 machine?.trace(active);
 if(machine&&active)inspect()
};
$('enlarge').onclick=()=>{
 const b=$('enlarge');
 b.setAttribute('aria-expanded',String(b.getAttribute('aria-expanded')!=='true'));
 sizeLab()
};
$('lab').querySelector('.close').onclick=$('scope').onclick;
$('tick').onclick=()=>{if(machine){pause(true);runFrame();draw()}};
$('restart').onclick=()=>{if(machine)mount(source,title,index,true)};
let wasPaused=false;
$('help').onclick=()=>{
 if(changing||!machine)return;
 release();wasPaused=paused;pause(true);persist();
 $('hints').textContent=index<0?title:games[index]?.hint;
 $('privacy').textContent=storageLabel()+'Open Saves for slots and settings.';
 $('guide').showModal()
};
$('guide').onclose=()=>pause(wasPaused);
$('guide').querySelector('.close').onclick=()=>$('guide').close();
$('save').onclick=()=>{$('guide').close();persist(true)};
$('reset').onclick=()=>{$('guide').close();$('restart').click()};
