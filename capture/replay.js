// Run only the supplied cartridge. Stored results and live pictures stay separate.
const byHash=@@HASHES@@, archiveHash='@@ZIPSUM@@', inputPlans=@@PRESS@@;
const wasm=Uint8Array.from(atob('@@MACHINE@@'),x=>x.charCodeAt(0));
const statusLine=el('status'), screen=el('replay'), openFile=el('openFile');
let create=null, source=null, active=0, coords=null, differences=[], currentPixel=0;
const pauseFrame=()=>new Promise(done=>requestAnimationFrame(done));
async function digest(b){
 if(!crypto.subtle)throw Error('File verification needs a browser with Web Crypto enabled.');
 const bytes=new Uint8Array(await crypto.subtle.digest('SHA-256',b));
 return [...bytes].map(x=>x.toString(16).padStart(2,'0')).join('');
}
// Only called on the pinned ZIP after its full digest matches. Decode entries on demand.
function directory(bytes){
 const u=new DataView(bytes.buffer),word=i=>u.getUint16(i,true),long=i=>u.getUint32(i,true);
 const files=new Map(),decoder=new TextDecoder();
 let end=bytes.length-22;
 while(end>=0&&long(end)!==0x06054b50)end--;
 if(end<0)throw Error('Missing archive directory.');
 let at=long(end+16);
 for(let count=word(end+10);count>0;count--){
  const n=word(at+28),path=decoder.decode(bytes.subarray(at+46,at+46+n));
  const base=long(at+42),offset=base+30+word(base+26)+word(base+28);
  files.set(path,[offset,long(at+20),word(at+10)]);
  at+=46+n+word(at+30)+word(at+32);
 }
 return async path=>{
  if(!files.has(path))throw Error('The archive has no matching file.');
  const [a,n,mode]=files.get(path),b=bytes.subarray(a,a+n);
  if(mode===0)return b;
  const stream=new Blob([b]).stream().pipeThrough(new DecompressionStream('deflate-raw'));
  return new Uint8Array(await new Response(stream).arrayBuffer());
 }
}
let observedGlyphs=null;
function surface(width=160,height=144){
 el('lcds').className=height===8?(width<=16?'short':'long'):'';
 for(const id of ['actual','ref','diff']){
  const panel=el(id);
  panel.width=width;panel.height=height;panel.style.aspectRatio=width+'/'+height;
 }
}
function stop(){
 observedGlyphs=liveValue=null;el('bytes').hidden=true;
 active++;
 screen.hidden=true;coords=null;el('measure').textContent='';el('selectedPixel').hidden=el('walk').hidden=true;differences=[];
}
async function choose(file){
 if(!file)return;
 stop();const ticket=active;
 statusLine.textContent='Checking file…';source=null;
 try{
  if(file.size>8388608||file.size<0x150)throw Error('Choose a ROM from v7.0 or the complete release ZIP.');
  const bytes=new Uint8Array(await file.arrayBuffer()),id=await digest(bytes);
  if(ticket!==active)return;
  if(!create)create=Pocket.compile(wasm);
  if(id===archiveHash){
   source={read:directory(bytes)};
   statusLine.textContent='Verified v7.0 ZIP. Select a square or open a row to replay a check.';
   q.value='';result.value='';suite.value='';filter();
   const row=rows.find(r=>r.suite==='age-test-roms'&&r.checks[0].oracle==='png'&&!r.checks[0].pass)||rows.find(r=>r.suite==='cgb-acid2');
   if(row){pick(rows.indexOf(row),false);await replay(row,0,false);}
  }else{
   const indices=byHash[id];
   if(!indices)throw Error('This file is outside the pinned collection. Choose a v7.0 test ROM or its release ZIP.');
   const i=indices.find(i=>rows[i].rom.endsWith('/'+file.name))??indices[0];
   source={row:rows[i],read:async()=>bytes};
   statusLine.textContent='Verified v7.0 cartridge. Open the ZIP instead to see reference PNGs.';
   pick(i,false);await replay(rows[i],0,false);
  }
 }catch(e){if(ticket===active){statusLine.textContent=e.message;filter()}}
}
function pick(i,auto=true){
 if(!rows[i])return;
 q.value=rows[i].rom;suite.value=result.value='';filter();highlight(i);
 if(auto&&source&&(!source.row||source.row===rows[i])){
  const ci=rows[i].checks.findIndex(c=>!c.pass);replay(rows[i],ci<0?0:ci,true);
 }else if(auto)stop();
}
openFile.onchange=()=>{choose(openFile.files[0]);openFile.value=''};
document.addEventListener('dragover',e=>{e.preventDefault()});
document.addEventListener('drop',e=>{e.preventDefault();choose(e.dataTransfer.files[0])});
el('closeReplay').onclick=stop;
function pixels(raw,row,c){
 const image=new ImageData(new Uint8ClampedArray(raw),160,144);
 if(row.suite==='gambatte'&&c.model.startsWith('CGB')){
  const d=image.data;
  for(let i=0;i<d.length;i+=4){
   const r=d[i]>>3,g=d[i+1]>>3,b=d[i+2]>>3;
   d[i]=(r*13+g*2+b)>>1;d[i+1]=2*(g*3+b);d[i+2]=(r*3+g*2+b*11)>>1;
  }
 }
 return image;
}
const canvas=(id)=>el(id).getContext('2d',{willReadFrequently:true});
async function reference(row,c,actual,ticket){
 const b=await source.read(row.rom.slice(0,row.rom.lastIndexOf('/')+1)+c.expect);
 const png=await createImageBitmap(new Blob([b],{type:'image/png'}),{colorSpaceConversion:'none'});
 if(ticket!==active){png.close();return}
 if(png.width!==160||png.height!==144)throw Error('Unexpected image dimensions.');
 const ref=canvas('ref');ref.drawImage(png,0,0);png.close();
 const expected=ref.getImageData(0,0,160,144),diff=new ImageData(160,144);
 const mask=row.suite==='gambatte'?248:255;
 const normalize=c.expect==='mgb_oam_dma_halt_sprites_expected.png';
 // Use the same declared palette mappings as scorer/score.py.
 const recolour={'oam_bug-cgb.png':{[0xf8f8f8]:0xffffff},'scxly-cgb.png':{[0x0f380f]:0,[0x98c00f]:0xffffff},'mbc3-tester-cgb.png':{[0x7bff4a]:0x7bff31}}[c.expect];
 const white=c.expect==='oam_bug-dmg.png';
 let changed=0;
 for(let i=0;i<diff.data.length;i+=4){
  let equal=true;
  if(recolour){
   const d=expected.data,v=recolour[d[i]<<16|d[i+1]<<8|d[i+2]];
   if(v!==undefined)d.set([v>>16,(v>>8)&255,v&255],i);
  }
  for(let k=i;k<i+3;k++){
   if(white&&expected.data[k]>=253)expected.data[k]=255;
   if(normalize)expected.data[k]=expected.data[k]===176?170:expected.data[k]===104?85:expected.data[k];
   if((actual.data[k]&mask)!==(expected.data[k]&mask))equal=false;
  }
  if(!equal){changed++;differences.push(i/4);}
  diff.data.set(equal?[31,37,53,255]:[255,101,98,255],i);
 }
 ref.putImageData(expected,0,0);canvas('diff').putImageData(diff,0,0);
 coords=[actual.data,expected.data];el('compare').hidden=false;
 if(changed)walk(0);
 el('live').textContent=fmt(changed)+(changed===1?' pixel differs':' pixels differ')+(mask===248?' at five bits per channel.':'.')+(normalize||recolour||white?' Reference palette adjusted.':'')+' Select a pixel to read its colour.';
}
// The verified ZIP contains a full hexadecimal font in this tagged test.
// Only the upper-left row of 8 by 8 tiles is scored. A question mark
// means this exact masked pattern has no match among the sixteen glyphs.
async function digits(c,actual,ticket){
 const file='gambatte/tima/tc00_late_tc01_8_dmg08_cgb04c_outFF.gbc';
 source.font??=source.read(file).then(data=>data.slice(0x7a00,0x7b00));
 const font=await source.font;
 if(ticket!==active)return;
 const width=c.expect.length*8, height=8;
 surface(width,height);
 const lcd=new ImageData(width,height), expected=new ImageData(width,height), diff=new ImageData(width,height);
 let observed='';
 for(let n=0;n<c.expect.length;n++){
  const wanted=parseInt(c.expect[n],16);
  let possible=0xffff;
  for(let y=0;y<8;y++)for(let x=0;x<8;x++){
   const pos=y*width+n*8+x, i=4*pos, a=4*(y*160+n*8+x);
   const shade=g=>font[g*16+y*2]&(128>>x)?0:248;
   const same=v=>(actual.data[a]&248)===v&&(actual.data[a+1]&248)===v&&(actual.data[a+2]&248)===v;
   const v=shade(wanted),equal=same(v);
   for(let g=0;g<16;g++)if((possible&1<<g)&&!same(shade(g)))possible&=~(1<<g);
   lcd.data.set(actual.data.subarray(a,a+4),i);
   expected.data.set([v,v,v,255],i);
   if(!equal)differences.push(pos);
   diff.data.set(equal?[31,37,53,255]:[255,101,98,255],i);
  }
  observed+=possible?(31-Math.clz32(possible)).toString(16).toUpperCase():'?';
 }
 observedGlyphs=observed;
 for(const [id,img] of [['actual',lcd],['ref',expected],['diff',diff]])canvas(id).putImageData(img,0,0);
 coords=[lcd.data,expected.data];el('compare').hidden=false;
 if(differences.length)walk(0);
 el('live').textContent='Expected '+c.expect+'. LCD '+observed+'. Top-left '+width+' × 8 pixels, five bits per channel. '+fmt(differences.length)+(differences.length===1?' pixel differs.':' pixels differ.')+(observed.includes('?')?' ? means no glyph matched.':'');
}
function inspect(e){
 if(!coords)return;
 const {width,height}=el('diff');
 const r=e.currentTarget.getBoundingClientRect(),x=Math.floor((e.clientX-r.left)/r.width*width),y=Math.floor((e.clientY-r.top)/r.height*height);
 if(x<0||y<0||x>=width||y>=height)return;
 showPixel(x,y);
}
function walk(i){
 currentPixel=(i+differences.length)%differences.length;
 const index=differences[currentPixel];
 el('walk').hidden=differences.length<2;
 el('position').textContent='Mismatch '+fmt(currentPixel+1)+' of '+fmt(differences.length);
 const w=el('diff').width;showPixel(index%w,Math.floor(index/w));
}
el('prevPixel').onclick=()=>walk(currentPixel-1);
el('nextPixel').onclick=()=>walk(currentPixel+1);
function showPixel(x,y){
 const {width,height}=el('diff');
 const p=el('selectedPixel');p.hidden=false;p.style.left=100*(x+.5)/width+'%';p.style.top=100*(y+.5)/height+'%';
 const i=(y*width+x)*4,colour=d=>'#'+[...d.slice(i,i+3)].map(v=>v.toString(16).padStart(2,'0')).join('');
 el('measure').textContent='('+x+', '+y+')   LCD '+colour(coords[0])+(observedGlyphs?'   Font ':'   PNG ')+colour(coords[1]);
}
for(const id of ['actual','ref','diff'])el(id).onpointermove=el(id).onclick=inspect;
async function replay(row,ci,scroll=true){
 stop();const ticket=active,c=row.checks[ci],live=el('live');
 screen.hidden=false;el('compare').hidden=el('lcdwrap').hidden=true;
 el('romLabel').textContent=c.model+' • '+row.rom;live.textContent='Starting…';
 if(scroll)screen.scrollIntoView({block:'nearest'});
 try{
  if(!c.dots)throw Error('This check has no recorded time.');
  if(!Object.hasOwn(Pocket.models,c.model))throw Error('This chip is available only in the command-line runner.');
  const data=await source.read(row.rom);if(ticket!==active)return;
  const machine=create(data,c.model);
  const plan=inputPlans[row.rom]?.[ci]||[];
  let step=0;
  while(machine.cycles<c.dots){
   const end=Math.min(machine.cycles+70224*18,c.dots);
   while(step<plan.length&&plan[step][0]<=end){
    const [at,mask]=plan[step++];machine.step(at-machine.cycles).press(mask)
   }
   machine.step(end-machine.cycles);
   if(machine.cycles<c.dots){
    live.textContent='Replaying '+Math.floor(100*machine.cycles/c.dots)+'%';
    await pauseFrame();if(ticket!==active)return;
   }
  }
  const reading=await measureBytes(machine,data,row,c);
  if(ticket!==active)return;
  if(reading)showBytes(reading,c,row);
  live.textContent=fmt(c.dots)+' dots.'+(reading?' Live bytes sampled at the recorded time.':'');
  if(!machine.frames){
   live.textContent+=' No complete LCD frame yet.';
   return;
  }
  const actual=pixels(machine.screen,row,c);
  surface();el('lcdwrap').hidden=false;canvas('actual').putImageData(actual,0,0);
  if(!source.row&&c.oracle==='png')await reference(row,c,actual,ticket);
  if(!source.row&&['glyphs','interrupt digits'].includes(c.oracle))await digits(c,actual,ticket);
 }catch(e){if(ticket===active)live.textContent=e.message}
}
