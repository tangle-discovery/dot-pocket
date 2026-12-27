// All scenery lives on one low-resolution plane. Resized only on layout changes.
function backdrop(){
 let seed=501;
 const rand=()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296);
 const canvas=$('sky'),c=canvas.getContext('2d'),u=Math.max(2,Math.round(innerHeight/270));
 const W=canvas.width=Math.round(innerWidth/u),H=canvas.height=Math.round(innerHeight/u);
 const rect=(color,x,y,w=1,h=1)=>{c.fillStyle=color;c.fillRect(Math.floor(x),Math.floor(y),Math.ceil(w),Math.ceil(h))};
 const disc=(color,x,y,r)=>{for(let i=-r;i<=r;i++){const a=Math.round(Math.sqrt(r*r-i*i));rect(color,x-a,y+i,2*a+1)}};
 const sky=c.createLinearGradient(0,0,0,H);
 ['#131539','#24295e','#393d86','#5655ac','#a272bd','#f39e9b'].forEach((v,i)=>sky.addColorStop(i*.2,v));
 rect(sky,0,0,W,H);
 function star(x,y,n){
  rect('#a4a7ed',x-n,y,2*n+1);rect('#acabff',x,y-n,1,n*2+1);
  rect('#fff1c4',x,y);
 }
 for(let i=0;i<W*H/400;i++){
  const x=rand()*W,y=rand()*H*.81,t=rand();
  if(t>.955)star(x,y,rand()<.7?1:2);else rect(t>.72?'#f8dda5':t>.43?'#959bdd':'#6869b8',x,y);
 }
 for(const [sx,sy,N] of [[.135,.195,39],[.855,.43,23],[.33,.09,15]]){
  const x=Math.floor(W*sx),y=Math.floor(H*sy);
  for(let j=1;j<N;j++)rect(j<N*.18?'#e9e4ff':j<N*.5?'#9294ed':'#6168b0',x+j,y-Math.floor(j*.51));
  star(x,y,2)
 }
 const mx=Math.floor(.836*W),my=Math.floor(.155*H),r=Math.max(8,Math.floor(H*.042));
 for(let i=3;i>=1;i--)disc('#ffdd7c08',mx,my,r+i*4);
 for(let y=-r;y<=r;y++)for(let x=-r;x<=r;x++){
  const d=x*x+y*y;
  if(d<=r*r && ((x-r*.53)**2+(y+r*.32)**2>r*r*.89))rect(d>(r-2)**2?'#ffd384':'#fff1b1',mx+x,my+y);
 }
 star(mx+r+4,my+4,1);star(mx-1,my-8,1);
 function cloud(x,y,w,color){
  rect(color,x,y,w);
  for(let i=0;i<10;i++){
    const a=rand(),z=1+Math.floor(Math.sin(a*3.14)*rand()*w*.11);
    rect(color,x+w*a-z,y-z,z*3,z);
  }
 }
 for(let i=0;i<25;i++)cloud(rand()*W,H*(.52+rand()*.29),rand()*W*.15+6,'#ffa5be26');
 // Mountain ridges and clusters of spruce in the lower corners
 for(let layer=0;layer<4;layer++){
  const col=['#785fa6','#4a4688','#2f3164','#181d43'][layer];
  for(let x=0;x<W;x++){
   const h=Math.abs(x/W-.5)*2;
   const y=Math.floor(H*(.85+.079*layer-.16*h*h)+Math.sin(x*.03+layer*4)*6+Math.sin(x*.079+layer*3)*4+Math.sin(x*.155)*2+rand()*2);
   rect(col,x,y,1,H);
   if(layer>0&&rand()<.22){
    const tall=Math.floor((4+rand()*5)*layer*(1+h*.7));
    rect(col,x,y-tall,1,tall+3);
    for(let j=2;j<tall;j++){
      const d=Math.floor(j*.22*(.52+(j%Math.ceil(tall*.17))/Math.ceil(tall*.17)*.6));
      rect(col,x-d,y-tall+j,2*d+1);
    }
   }
  }
 }
}
let lastPortrait=innerHeight>innerWidth;
function sizeLab(){
 const mobile=document.body.classList.contains('mobile');
 const lab=$('lab'),small=lab.classList.contains('overlay');
 const expanded=small&&$('enlarge').getAttribute('aria-expanded')==='true';
 const dock=small&&!expanded;
 lab.classList.toggle('dock',dock);
 $('enlarge').setAttribute('aria-label',expanded?'Shrink inspector':'Expand inspector');
 // The small panel replaces the games tray. Keep the whole console free
 // for play and let the player expand it to study individual addresses.
 const width=dock?(mobile?144:innerHeight<430?74:96):288;
 if(waves.canvas.width!==width){
  waves.canvas.width=width;
  if(machine&&!lab.hidden)inspect()
 }
}
function layout(){
 if(innerWidth<90||innerHeight<120)return;
 const w=innerWidth,h=innerHeight,root=document.body;
 const portrait=h>w;
 if(lastPortrait!==portrait&&machine&&active&&!paused&&!changing&&(w<660||h<660)){
  waitForPlay('Paused');persist()
 }
 lastPortrait=portrait;
 const mobile=w<660&&h>w*.95;
 const wide=w/h>=1.34&&h<610;
 const t=Math.max(32,Math.min(52,(w-68)/7,(h-100)/7));
 const cart=Math.min(.71,(w-60)/393,h/1140);
 const s=wide?Math.min((h-35)/410,(w-42)/1040):mobile?Math.min((w-24)/410,(h-95-148*cart)/696):
   Math.min(1.45,(h-55)/686,(w-40)/752);
 const off=mobile?Math.max(6,cart*75-23):4;
 root.classList.toggle('mobile',mobile);root.classList.toggle('wide',wide);
 for(const [k,v] of Object.entries({s,offset:off+'px',cart:cart+'px',tool:t+'px'}))root.style.setProperty('--'+k,v);
 const lab=$('lab');
 lab.className=wide?'overlay':w/2>325*s+362?'':w/2>211*s+359?'compact':'overlay';
 root.style.setProperty('--overlay',mobile?Math.round(Math.min(h*.205,Math.max(0,h/2-247)))+'px':'0px');
 const span=mobile?h/2-348*s+off:w/2-(wide?395:200)*s;
 root.style.setProperty('--space',Math.floor(span)+'px');
 sizeLab();
 backdrop();
}
