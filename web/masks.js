"use strict";

const masks=(()=>{
 const defaults={alphaThreshold:128,outlineOffset:0,outlineSmooth:0,objectArea:0,preserveHoles:true,largestOnly:false};
 const keys=Object.keys(defaults);
 function sync(){
  const mode=$('outlineType').value;
  $('outlineSmoothValue').value=$('outlineSmooth').value;
  $('cornerPanel').hidden=mode!=='rounded';
  $('maskControls').hidden=mode!=='alpha';
  for(const field of $('maskControls').querySelectorAll('input')){
   field.disabled=mode!=='alpha';
  }
  $('offsetChoice').hidden=Number($('outlineOffset').value)<=0;
  $('alphaHint').hidden=!$('outlineType').querySelector('[value=alpha]').disabled;
 }
 function setup(){
  $('outlineType').onchange=()=>{
   sync();corners.clip();markDirty();
  };
  for(const id of keys){
   const el=$(id);
   el.addEventListener(el.type==='checkbox'?'change':'input',()=>{
    sync();
    markDirty();
   });
  }
  sync();
 }
 function settings(){
  const s={outlineType:$('outlineType').value,offsetColor:state.offsetColor||state.backColor||'#0B0B0A'};
  for(const id of keys){
   const el=$(id);
   s[id]=el.type==='checkbox'?el.checked:Number(el.value);
  }
  return s;
 }
 function restore(s,available){
  const mode=s.outlineType||(s.cornerRadii?.some(Boolean)?'rounded':'rectangle');
  $('outlineType').querySelector('[value=alpha]').disabled=!available;
  $('outlineType').value=mode==='alpha'&&!available?'rectangle':mode;
  state.offsetColor=s.offsetColor||s.backColor;
  for(const id of keys){
   const el=$(id),value=s[id]??defaults[id];
   if(el.type==='checkbox')el.checked=value;
   else el.value=value;
  }
  sync();
 }
 function dimensions(s,stats){
  const result={...s};
  if(stats?.outline){
   [result.width,result.height]=stats.outline.size;
  }
  return result;
 }
 function key(s){
  if(s.outlineType==='alpha')return JSON.stringify([s.width,s.height,...keys.map(k=>s[k]),s.frameWidth]);
  return '';
 }
 function syncStage(preview){
  const outline=preview?.stats.outline;
  const layer=$('pixelDraft'),grid=$('pixelGrid');
  const view=outline?.viewport||[0,0,1,1];
  const [x0,y0,x1,y1]=view;
  const dx=x1-x0,dy=y1-y0;
  layer.style.width=100/dx+'%';layer.style.height=100/dy+'%';
  layer.style.left=-100*x0/dx+'%';layer.style.top=-100*y0/dy+'%';
  grid.style.backgroundPosition=layer.style.left+' '+layer.style.top;
  for(const el of [layer,grid]){
   el.style.maskImage=preview?.editMask?'url(data:image/png;base64,'+preview.editMask+')':'';
   el.style.maskSize=el===layer?'100% 100%':100/dx+'% '+100/dy+'%';
  }
 }
 function paint(x,y,preview){
  const outline=preview.stats.outline;
  if(!outline)return [x,y];
  const [x0,y0,x1,y1]=outline.viewport;
  const px=x0+x*(x1-x0),py=y0+y*(y1-y0);
  if(px<0||py<0||px>=1||py>=1)return null;
  return [px,py];
 }
 return {setup,settings,restore,dimensions,key,paint,sync,syncStage};
})();
