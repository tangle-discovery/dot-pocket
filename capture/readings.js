// A second measurement path. The cartridge and the live machine supply the
// bytes. Only the range and the comparison value come from the reference.
const ranges=@@RANGES@@;
let liveValue=null;
const valueHex=bytes=>Array.from(bytes,x=>x.toString(16).padStart(2,'0')).join('');
function word(v){return v.toString(16).padStart(4,'0')}
function readSnapshot(machine){
 // This reader targets the shipped wasm32 snapshot. Reject other encodings.
 // machine.js header (24), bridge.c clockwork (40), gb.h header (8).
 const state=machine.state(),d=new DataView(state.buffer,state.byteOffset,state.byteLength);
 if(d.getUint32(64,true)!==0x53414d45||d.getUint32(68,true)!==15)throw Error('Unknown snapshot layout.');
 return {state,d};
}
async function measureBytes(machine,rom,row,c){
 const name=c.oracle;
 if(['FF82','FF80','C003','8000'].includes(name)){
  const x=name==='8000'?machine.vram[0]:machine.read(parseInt(name,16));
  return [valueHex([x]),'$'+name,[x]];
 }
 if(name==='registers'||name==='HALT with IE=0'){
  const {d}=readSnapshot(machine);
  const pc=d.getUint16(82,true);
  if(name==='registers'){
   const words=[74,76,78].map(i=>word(d.getUint16(i,true)));
   return [words.join(''),'BC  DE  HL',words.flatMap(x=>[parseInt(x.slice(0,2),16),parseInt(x.slice(2),16)])];
  }
  const halted=d.getUint8(94),ie=d.getUint8(85);
  return [halted&&ie===0?word(pc):'CPU awake or interrupt enabled','PC · HALT · IE',[pc>>8,pc&255,halted,ie]];
 }
 if(name==='VRAM SHA256'){
  const v=machine.vram.slice(0,8192);
  return [await digest(v),'VRAM · 8,192 bytes',v];
 }
 if(!['cart RAM','DMA dump','dump SHA256','palette dump'].includes(name))return;
 const {state}=readSnapshot(machine);
 // transfer() appends the two 160 x 144 32-bit LCDs after all cartridge RAM.
 const count=[0,2048,8192,32768,131072,65536][rom[0x149]];
 const end=state.length-2*160*144*4;
 const n=name==='cart RAM'?4:name==='palette dump'?64:ranges[row.rom]?.[c.model];
 if(!count||!n||n>count)throw Error('Missing cartridge memory range.');
 const data=state.slice(end-count,end-count+n);
 return [name==='cart RAM'?valueHex(data):await digest(data),'Cartridge RAM · '+fmt(n)+' bytes',data];
}
function showBytes(result,c,row){
 const [got,label,data]=result;
 liveValue=got;
 const pane=el('bytes'),hex=el('byteText');
 pane.hidden=false;
 el('byteLabel').textContent=label;
 const verdict=el('byteMatch');
 verdict.textContent=got===c.expect?'Matches reference':'Differs from reference';
 verdict.className=got===c.expect?'same':'different';
 const target=el('byteExpected');
 target.textContent='Expected  '+c.expect+'\nRead      '+got;

 const width=pane.clientWidth<425?8:16;
 const raw=el('rawCompare'),move=el('rawMove'),note=el('rawStatus');
 const map=sourceMap(row,c);
 raw.hidden=!map;move.hidden=true;
 const ticket=active,pos=n=>word(n).toUpperCase(),byte=x=>valueHex([x]).toUpperCase();
 if(!map){
  hex.textContent=Array.from(data.slice(0,48),byte).join(' ')+(data.length>48?' …':'');
  hex.onclick=null;return;
 }
 const input=el('captureFile'),jump=el('jumpByte');
 input.value='';jump.value='';
 el('rawName').textContent=map.filename;
 let revision=0,ref=null,diff=[],current=-1;
 function select(i,center=true){
  current=i;
  jump.value=i<0?'':pos(i);
  if(i>=0&&i<map.span)jump.value='$'+pos(map.address(i));
  const lines=[],start=Math.max(0,Math.floor(i/256)*256),end=Math.min(data.length,start+256);
  for(let j=start;j<end;j+=width){
   const parts=Array.from(data.slice(j,j+width),(n,k)=>{
    const t=j+k,tag=t===i?'mark':ref&&ref[t]!==n?'b':'span';
    return '<'+tag+' data-offset="'+t+'">'+byte(n)+'</'+tag+'>';
   });
   lines.push('<i>'+pos(j)+'</i>  '+parts.join(' '));
  }
  // HTML values are exclusively offsets and hexadecimal octets.
  const top=hex.scrollTop;
  hex.innerHTML=lines.join('\n');
  hex.scrollTop=center?0:top;
  if(center&&i>=0)hex.scrollTop=Math.max(0,hex.querySelector('mark').getBoundingClientRect().top-hex.getBoundingClientRect().top-hex.clientHeight/2);
  const status=el('rawStatus');
  if(i<0){status.textContent='Select a byte or enter a hex offset.';return}
  const which=diff.indexOf(i);
  status.textContent=(which>=0?fmt(which+1)+' of '+fmt(diff.length)+'  ·  ':'')+
   '+'+pos(i)+'  ·  $'+pos(map.address(i))+'  ·  Read '+byte(data[i])+(ref?'  ·  Capture '+byte(ref[i]):'');
 }
 function go(){
  const entry=jump.value.trim();
  const v=entry.replace(/^(\$|\+|0x)/i,'');
  const n=parseInt(v,16),src=entry.startsWith('$')||(!entry.startsWith('+')&&n>=data.length&&n>=map.base&&n<map.base+map.span);
  const i=src?n-map.base:n;
  if(!/^[0-9a-f]{1,4}$/i.test(v)||i<0||i>=data.length||(src&&i>=map.span)){
   note.textContent='Use 0000 to '+pos(data.length-1)+' or a source address with $.';
   return;
  }
  select(i)
 }
 hex.onclick=e=>{const i=e.target.dataset.offset;if(i!==undefined)select(Number(i),false)};
 jump.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();go()}};
 el('goByte').onclick=go;
 el('beforeByte').onclick=()=>select(diff.findLast(i=>i<current)??diff.at(-1));
 el('afterByte').onclick=()=>select(diff.find(i=>i>current)??diff[0]);
 const requested=q.value.split(/\s+/).find(t=>addressHit(row,t));
 if(requested){jump.value='$'+requested.replace('$','');go()}else select(-1);
 input.onchange=async()=>{
  const file=input.files[0];if(!file)return;
  const rev=++revision;
  input.value='';move.hidden=true;ref=null;diff=[];select(current);
  note.textContent='Checking capture…';
  try{
   if(file.size!==data.length)throw Error('The length does not match this check.');
   const verified=new Uint8Array(await file.arrayBuffer());
   if(await digest(verified)!==c.expect)throw Error('The digest does not match this reference.');
   if(active!==ticket||rev!==revision)return;
   ref=verified;
   for(let i=0;i<data.length;i++)if(ref[i]!==data[i])diff.push(i);
   if(!diff.length){
    if(current>=0)select(current);
    else note.textContent='Every byte matches the verified capture.';
    return
   }
   select(current>=0?current:diff[0]);move.hidden=diff.length<2;
  }catch(e){if(active===ticket&&rev===revision)note.textContent=e.message}
 };
}
// Address translations from the dump loops, not from the observed values.
function sourceMap(row,c){
 const n=ranges[row.rom]?.[c.model];
 if(!n)return;
 const stem=row.rom.split('/').pop().split('.')[0],dma=c.oracle==='DMA dump';
 const suffix=c.model==='DMG-B'?'_dmg08':dma?'':'_cgb';
 const filename=stem+suffix+(dma?'.dump':'.bin');
 let base=0,span=n;
 if(dma)base=stem.includes('vramdumper')?0x8000:0xfe00;
 else if(stem==='fexx_ffxx_dumper')base=0xfe00;
 else if(stem==='fexx_read_reset_set_dumper'){base=0xfe00;span=256}
 else if(stem==='ioregs_reset_dumper')base=0xff00;
 else if(stem==='vram_dumper'){base=0x8000;span=8192}
 else if(stem==='wram_dumper'){base=0xc000;span=8192}
 function address(i){
  if(stem==='wram_dumper'&&i>=4096)return 0xd000+(i%4096);
  return base+(i%span);
 }
 return {filename,base,span,address};
}
function addressHit(row,token){
 if(!/^\$?[a-f0-9]{4}$/i.test(token))return false;
 const addr=parseInt(token.replace('$',''),16);
 return row.checks.some(c=>{
  const m=sourceMap(row,c);
  return m&&addr>=m.base&&addr<m.base+m.span;
 });
}
