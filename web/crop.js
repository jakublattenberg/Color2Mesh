"use strict";

// Integer coordinates in the oriented source. The UI only scales them for display.
const cropGeometry=(()=>{
 const clamp=(n,lo,hi)=>Math.max(lo,Math.min(hi,Math.round(n)));
 function size(maxW,maxH,ratio,units=Infinity){
  const [a,b]=ratio;
  const limit=Math.min(maxW/a,maxH/b);
  // Keep the ratio exact when it fits. Tiny sources are limited to whole pixels.
  const scale=limit<1?limit:clamp(units,1,Math.floor(limit));
  return {width:clamp(a*scale,1,maxW),height:clamp(b*scale,1,maxH)};
 }
 function fit(bounds,ratio){
  const {width,height}=size(bounds.width,bounds.height,ratio);
  return {x:Math.floor((bounds.width-width)/2),y:Math.floor((bounds.height-height)/2),width,height};
 }
 function drag(bounds,start,handle,dx,dy,ratio){
  const {x,y,width,height}=start;
  if(handle==='move')return {...start,x:clamp(x+dx,0,bounds.width-width),y:clamp(y+dy,0,bounds.height-height)};
  const east=handle.includes('e'),south=handle.includes('s');
  const horizontal=east||handle.includes('w'),vertical=south||handle.includes('n');
  const cx=x+width/2,cy=y+height/2;
  const maxW=horizontal?(east?bounds.width-x:x+width):2*Math.min(cx,bounds.width-cx);
  const maxH=vertical?(south?bounds.height-y:y+height):2*Math.min(cy,bounds.height-cy);
  let w=horizontal?width+(east?dx:-dx):width;
  let h=vertical?height+(south?dy:-dy):height;
  if(ratio){
   const [a,b]=ratio;
   const units=((horizontal?w*a:0)+(vertical?h*b:0))/((horizontal?a*a:0)+(vertical?b*b:0));
   ({width:w,height:h}=size(maxW,maxH,ratio,units));
  }else{
   w=clamp(w,1,maxW);h=clamp(h,1,maxH);
  }
  return {x:horizontal?(east?x:x+width-w):Math.round(cx-w/2),
          y:vertical?(south?y:y+height-h):Math.round(cy-h/2),width:w,height:h};
 }
 return {fit,drag};
})();

function setupCrop(apply){
 const dialog=$('cropDialog'), area=$('cropArea'), image=$('cropImage'), box=$('cropBox'), mode=$('cropMode');
 let bounds,rect,gesture;
 // Reflect both ways. Store rectangles in full, original pixel coordinates.
 function reflected(area){
  if(!area)return null;
  return {...area,x:state.flipX?bounds.width-area.x-area.width:area.x,
                  y:state.flipY?bounds.height-area.y-area.height:area.y};
 }
 const ratio=()=>mode.value.includes(':')?mode.value.split(':').map(Number):null;
 for(const edge of ['nw','n','ne','e','se','s','sw','w']){
  const grip=document.createElement('span');
  grip.dataset.edge=edge;
  box.append(grip);
 }
 function render(){
  const {x,y,width,height}=rect;
  box.style.left=100*x/bounds.width+'%';
  box.style.top=100*y/bounds.height+'%';
  box.style.width=100*width/bounds.width+'%';
  box.style.height=100*height/bounds.height+'%';
  $('cropSize').textContent=width+' × '+height+' px';
  $('cropEdits').hidden=!editsForPreview().length||unchanged();
 }
 function fit(){
  if(!dialog.open)return;
  const scale=Math.min(Math.max(1,area.clientWidth-34)/bounds.width,Math.max(1,area.clientHeight-34)/bounds.height);
  $('cropStage').style.width=bounds.width*scale+'px';
  $('cropStage').style.height=bounds.height*scale+'px';
 }
 function unchanged(){
  const previous=reflected(state.source.crop)||bounds;
  return Object.keys(bounds).every(key=>previous[key]===rect[key]);
 }
 function restore(){
  mode.value='none';
  rect={...bounds};
  render();
 }
 new ResizeObserver(fit).observe(area);
 $('crop').onclick=()=>{
  const source=state.source;
  if(!source||$('crop').disabled)return;
  bounds={x:0,y:0,width:source.width,height:source.height};
  rect=reflected(source.crop||bounds);
  showFlips(image);
  mode.value=source.crop?(source.crop.aspect||'free'):'none';
  image.src='data:image/png;base64,'+source.original;
  $('cropError').textContent='';
  $('cropError').hidden=true;
  dialog.showModal();
  fit();render();
 };
 mode.onchange=()=>{
  if(mode.value==='none')return restore();
  if(ratio())rect=cropGeometry.fit(bounds,ratio());
  render();
 };
 $('cropReset').onclick=restore;
 function point(event){
  const r=image.getBoundingClientRect();
  return {x:(event.clientX-r.left)*bounds.width/r.width,y:(event.clientY-r.top)*bounds.height/r.height};
 }
 box.onpointerdown=event=>{
  if(gesture||event.button!==0||state.loading)return;
  event.preventDefault();
  box.setPointerCapture(event.pointerId);
  gesture={id:event.pointerId,edge:event.target.dataset.edge||'move',start:rect,point:point(event)};
 };
 box.onpointermove=event=>{
  if(gesture?.id!==event.pointerId)return;
  const p=point(event);
  const {start,edge,point:origin}=gesture;
  if(mode.value==='none')mode.value='free';
  rect=cropGeometry.drag(bounds,start,edge,p.x-origin.x,p.y-origin.y,ratio());
  render();
 };
 box.onlostpointercapture=()=>{gesture=null};
 box.onkeydown=event=>{
  const delta={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[event.key];
  if(!delta||state.loading)return;
  event.preventDefault();
  const step=event.shiftKey?10:1;
  rect=cropGeometry.drag(bounds,rect,event.altKey?'se':'move',delta[0]*step,delta[1]*step,ratio());
  if(mode.value==='none')mode.value='free';
  render();
 };
 dialog.onclose=()=>{gesture=null;image.removeAttribute('src')};
 dialog.oncancel=event=>{if(state.loading)event.preventDefault()};
 $('cropCancel').onclick=()=>dialog.close();
 $('cropConfirm').onclick=async()=>{
  const full=rect.width===bounds.width&&rect.height===bounds.height;
  const crop=full?null:reflected(rect);
  if(crop&&ratio())crop.aspect=mode.value;
  if(unchanged()){
   state.source.crop=crop;
   dialog.close();return;
  }
  for(const field of dialog.querySelectorAll('button,select'))field.disabled=true;
  $('cropError').hidden=false;
  showMessage('cropError','preparingPreview');
  try{
   await apply(crop);
   dialog.close();
  }catch(error){showMessage('cropError',error)}
  finally{for(const field of dialog.querySelectorAll('button,select'))field.disabled=false}
 };
}
