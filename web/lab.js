const tiles=$('tiles').getContext('2d'),tileImage=tiles.createImageData(128,192),colors=new Uint32Array(tileImage.data.buffer);
const map=$('ram').getContext('2d'),waves=$('waves').getContext('2d');
let tileBank=0;
function switchBank(b){
 tileBank=b;
 $('bank').disabled=machine.vram.length<16384;
 $('bank').textContent=$('bank').disabled?'Tiles':'Tiles · '+b+' ⇄';
 $('tileId').textContent='8000–97FF'
}
$('bank').onclick=()=>{switchBank(1-tileBank);inspect()};
$('tiles').onpointermove=$('tiles').onpointerdown=e=>{
 const rect=e.target.getBoundingClientRect();
 const tile=Math.floor((e.clientY-rect.top)*24/rect.height)*16+Math.floor((e.clientX-rect.left)*16/rect.width);
 if(tile>=0&&tile<384)$('tileId').textContent=(32768+tile*16).toString(16).toUpperCase()+' · '+tile
};
function inspect(){
 const v=machine.vram.subarray(tileBank*8192),h=machine.hits;
 const ink=[0xff21150d,0xff92684d,0xffdbc459,0xffc9f8ff];
 for(let tile=0;tile<384;tile++){
  const p=(tile&15)*8+(tile>>4)*1024;
  for(let y=0;y<8;y++){
   const l=v[tile*16+y*2],hi=v[tile*16+y*2+1];
   for(let x=0;x<8;x++)colors[p+y*128+x]=ink[((l>>(7-x))&1)|((hi>>(7-x))&1)*2]
  }
 }
 tiles.putImageData(tileImage,0,0);
 for(let i=0;i<256;i++){
  let r=h[i],w=h[256+i];
  map.fillStyle=w?'rgb('+(65+w*.72)+' 85 76)':r?'rgb(52 '+(80+r*.55)+' '+(118+r*.53)+')':'#252944';
  map.fillRect(i%16*8,(i>>4)*8,7,7);
  h[i]=Math.floor(r*.8);h[i+256]=Math.floor(w*.83)
 }
 const channels=machine.channels,ptr=machine.cursor;
 const width=waves.canvas.width,mini=width<288,x0=mini?22:67;
 waves.clearRect(0,0,288,88);waves.font='12px monospace';
 ['Pulse 1','Pulse 2','Wave','Noise'].forEach((name,i)=>{
  const y=21*i+19;
  waves.fillStyle=waves.strokeStyle=['#58d5e4','#88d984','#ffdc64','#ff7b7b'][i];
  waves.fillText(mini?['P1','P2','W','N'][i]:name,mini?3:5,y-4);
  waves.beginPath();waves.moveTo(x0,y);
  // Preserve both extremes of short pulses when four samples share a column.
  for(let k=0;k<196;k++){
   const j=((ptr-784+4*k)&2047)*4+i;
   const a=channels[j],b=channels[(j+4)&8191],c=channels[(j+8)&8191],d=channels[(j+12)&8191];
   const x=mini?x0+k*(width-x0-2)/196:x0+k;
   waves.lineTo(x,y-Math.max(a,b,c,d));waves.lineTo(x,y-Math.min(a,b,c,d))
  }
  waves.stroke();if(!mini)waves.fillText(machine.volume(i).toString(16).toUpperCase(),272,y-4)
 })
}
$('ram').onpointermove=$('ram').onpointerdown=e=>{
 const rect=e.target.getBoundingClientRect(),page=(Math.floor((e.clientY-rect.top)*16/rect.height)*16+Math.floor((e.clientX-rect.left)*16/rect.width)).toString(16).padStart(2,'0').toUpperCase();
 $('address').textContent=page+'00–'+page+'FF'
};
function cartridge(game,i){
 const button=document.createElement('button');button.className='cart';
 button.innerHTML='<span class="ridge"><b>DOT POCKET</b></span><canvas width="110" height="86"></canvas>';
 button.title=game.hint;button.setAttribute('aria-label','Play '+game.name);
 const ctx=button.querySelector('canvas').getContext('2d'),scene=new Image();
 scene.onload=()=>{
 ctx.imageSmoothingEnabled=false;
 ctx.drawImage(scene,game.name==='Orbit'?42:0,game.name==='Bloom'?24:14,game.name==='Orbit'?118:160,game.name==='Orbit'?90:119,0,0,110,86);
 if(game.name==='Bloom'){ctx.globalCompositeOperation='multiply';ctx.fillStyle='#aeef7a';ctx.fillRect(0,0,110,86);ctx.globalCompositeOperation='source-over'}
 ctx.fillStyle=['#204fae','#271c59','#327457'][i];ctx.fillRect(0,58,110,28);
 ctx.fillStyle=['#ff6c47','#ee5984','#ffbe4d'][i];ctx.fillRect(0,57,110,3);
 ctx.fillStyle='#fff7ce';ctx.textAlign='center';ctx.font='italic 1000 19px Arial, sans-serif';ctx.letterSpacing='1px';ctx.fillText(game.name.toUpperCase(),54,80);
 };scene.src='data:image/png;base64,'+game.art;
 button.onclick=()=>{if(index!==i||changing)requested=mount(game.data,game.name,i);else notice(game.hint)};
 $('shelf').append(button)
}
async function init(){
 reading=initStorage();
 layout();window.addEventListener('resize',layout);
 if(window.ResizeObserver)new ResizeObserver(layout).observe(document.body);
 build=Pocket.compile(bytes(embedded));
 for(let i=0;i<games.length;i++){
  const game=games[i];game.data=bytes(game.data);cartridge(game,i)
 }
 await reading;
 const n=prefs.resume&&games[prefs.last]?prefs.last:0,first=games[n];
 await (requested||mount(first.data,first.name,n));
 if(!requested&&prefs.resume&&prefs.last===-1)notice('Reopen your cartridge to resume.',3200);
 window.pocket={readyMs:performance.now(),get machine(){return machine},get dropouts(){return dropouts},get rewind(){return historyQ.length},get muted(){return muted},get paused(){return paused},get frames(){return frames},create:build};
 requestAnimationFrame(animate)
}
init().catch(fatal);
