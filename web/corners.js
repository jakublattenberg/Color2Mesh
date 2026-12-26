"use strict";

// Clockwise in the image, independent of how the finished part faces the bed.
const corners=(()=>{
 const keys=['topLeft','topRight','bottomRight','bottomLeft'];
 const controls=[];
 const linked=()=>$('cornersLinked').checked;
 let radii=[0,0,0,0];
 const dimensions=()=>[Number($('width').value),Number($('height').value)];
 function sides(width,height){return [width,height,width,height]}
 function limit(i,width,height){
  if(linked())return Math.min(width,height)/2;
  const lengths=sides(width,height);
  const previous=(i+3)%4;
  return Math.max(0,Math.round(1e8*Math.min(lengths[previous]-radii[previous],lengths[i]-radii[(i+1)%4]))/1e8);
 }
 function normalized(width,height){
  if(linked())return Array(4).fill(Math.min(radii[0],Math.min(width,height)/2));
  let scale=1;
  for(const [i,side] of sides(width,height).entries()){
   const sum=radii[i]+radii[(i+1)%4];
   if(sum>side)scale=Math.min(scale,side/sum);
  }
  return radii.map(r=>Math.floor(r*scale*1e8+1e-6)/1e8);
 }
 function settings(width,height){
  return {cornersLinked:linked(),cornerRadii:normalized(width,height)};
 }
 function sync(){
  const [width,height]=dimensions();
  if(!(width>0&&height>0))return;
  radii=normalized(width,height);
  for(const [i,{root,input,range}] of controls.entries()){
   root.hidden=linked()&&i!==0;
   input.max=range.max=limit(i,width,height);
   if(Number(input.value)!==radii[i]||!input.value)input.value=radii[i];
   range.value=radii[i];
  }
  controls[0].caption.dataset.i18n=linked()?'allCorners':keys[0];
  controls[0].caption.textContent=t(controls[0].caption.dataset.i18n);
 }
 function restore(s){
  $('cornersLinked').checked=s.cornersLinked??true;
  radii=s.cornerRadii||[0,0,0,0];
  sync();
 }
 function clip(){
  const [w,h]=dimensions();
  if(!(w>0&&h>0))return;
  const values=$('outlineType').value==='rounded'?normalized(w,h):[0,0,0,0];
  const percent=n=>values.map(r=>100*r/n+'%').join(' ');
  $('previewImage').parentElement.style.clipPath=values.some(Boolean)?
   'inset(0 round '+percent(w)+' / '+percent(h)+')':'';
 }
 function contains(x,y,s,border=0){
  if(s.outlineType&&s.outlineType!=='rounded')return true;
  const left=x*s.width,top=y*s.height;
  const right=s.width-left,bottom=s.height-top;
  if(Math.min(left,right,top,bottom)<border)return false;
  return (s.cornerRadii||[]).every((r,i)=>{
   if(r<=border)return true;
   const u=i===1||i===2?right:left;
   const v=i>=2?bottom:top;
   return Math.hypot(Math.max(0,r-u),Math.max(0,r-v))<=r-border;
  });
 }
 function changed(){
  sync();clip();markDirty();
 }
 function edit(i,value){
  const [w,h]=dimensions();
  if(!(w>0&&h>0))return;
  radii[i]=Math.max(0,Math.min(limit(i,w,h),value));
  changed();
 }
 function setup(){
  for(const [i,key] of keys.entries()){
   const root=document.createElement('div'), label=document.createElement('label');
   const caption=document.createElement('span'), input=document.createElement('input'), range=document.createElement('input');
   root.className='radius-control';
   caption.id='cornerLabel'+i;caption.dataset.i18n=key;
   input.id='radius'+i;range.id='radiusRange'+i;
   label.htmlFor=input.id;
   input.type='number';range.type='range';
   for(const field of [input,range]){
    field.min=0;field.step='any';field.value=0;
    field.setAttribute('aria-labelledby',caption.id);
   }
   label.append(caption,' (mm)');
   input.oninput=()=>{if(input.value!=='')edit(i,input.valueAsNumber)};
   input.onchange=()=>{if(input.value===''||input.valueAsNumber!==radii[i])edit(i,Number(input.value))};
   range.oninput=()=>edit(i,Math.min(Number(range.max),Math.round(range.valueAsNumber*100)/100));
   range.onchange=()=>{if(range.valueAsNumber!==radii[i])range.oninput()};
   root.append(label,input,range);
   $('radiusControls').append(root);
   controls.push({root,input,range,caption});
  }
  $('cornersLinked').onchange=changed;
  $('radiusMax').onclick=()=>{
   const r=Math.min(...dimensions())/2;
   if(Number.isFinite(r)&&r>0){radii=Array(4).fill(r);changed()}
  };
  $('radiusReset').onclick=()=>{radii.fill(0);changed()};
  sync();
 }
 return {setup,sync,settings,clip,restore,contains};
})();
