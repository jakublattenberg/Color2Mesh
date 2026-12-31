// The accordion is a display preference. Its state never enters a conversion or project.
"use strict";

function setupSettingsPanel(){
 const toggles=[...document.querySelectorAll('.section-toggle')];
 const preferenceKey='c2m-settings-sections';
 function setOpen(toggle,open){
  toggle.setAttribute('aria-expanded',String(open));
  $(toggle.getAttribute('aria-controls')).hidden=!open;
  toggle.querySelector('.section-chevron use').setAttribute('href',open?'#icon-chevron-up':'#icon-chevron-down');
 }
 function remember(){
  storeSet(preferenceKey,Object.fromEntries(toggles.map(button=>[button.id,button.getAttribute('aria-expanded')==='true'])));
 }
 function toggleAll(open){
  for(const button of toggles)setOpen(button,open);
  remember();
 }
 function reveal(field){
  const body=field?.closest('.section-body');
  if(!body?.hidden)return;
  const toggle=body.closest('.panel').querySelector('.section-toggle');
  setOpen(toggle,true);
  toggle.scrollIntoView({block:'nearest'});
  field.scrollIntoView({block:'nearest'});
 }
 function revealError(error){
  const key=typeof error==='string'?error:error?.messageKey;
  if(!key)return;
  // Reveal the offending section for validation failures only. These temporary
  // openings do not overwrite the user's saved arrangement.
  const fields={
   frameSize:'frameWidth',depthTooLarge:'depth',positiveDimensions:'width',invalidDepth:'depth',
   invalidMask:'outlineType',emptyMask:'alphaThreshold',alphaUnavailable:'outlineType',
   invalidRadii:'outlineType',outlineTooLarge:'outlineOffset',
   invalidDetectionMode:'detectionMode',invalidStyle:'style',
   filamentAllLocked:'filamentMode',filamentMatchShortage:'filamentMode',
   filamentLocks:'count',filamentAdaptNeedsTwo:'filamentMode'
  };
  if(Object.hasOwn(fields,key))reveal($(fields[key]));
  if(key==='settingRange'||key==='invalidSetting'||key==='invalidNumbers'){
   const id=error.messageArgs?.[0];
   const invalid=numericSettings.find(k=>{
    const field=$(k);
    return field.validity.badInput||field.validity.rangeUnderflow||field.validity.rangeOverflow;
   });
   if(invalid||numericSettings.includes(id))reveal($(invalid||id));
  }
 }
 function matchingPresetName(){
  const id=$('preset').value;
  const custom=id.startsWith('custom:');
  const entries=custom?state.custom[Number(id.slice(7))]?.colors:builtin[id];
  const matches=Array.isArray(entries)&&entries.length===state.rows.length&&entries.every((entry,i)=>{
   const row=state.rows[i];
   const name=entry.label?t(entry.label):entry.name||entry.color;
   return cs(entry.color)===cs(row.target)&&rowName(row)===name;
  });
  return id&&matches?selected('preset'):'';
 }
 function selected(id){return $(id).selectedOptions[0]?.textContent||''}
 function summary(section,parts,colors=[]){
  const root=$(section+'Summary'),label=parts.filter(Boolean).join(' · ');
  const key=JSON.stringify([label,colors]);
  if(root.dataset.value===key)return;
  root.dataset.value=key;
  root.replaceChildren();
  for(const color of colors){
   const chip=document.createElement('i');
   chip.className='chip-color';
   chip.style.backgroundColor=color;
   chip.title=color;
   chip.setAttribute('role','img');
   chip.setAttribute('aria-label',color);
   root.append(chip);
  }
  root.append(label);
 }
 function update(){
  if(!numberFormat)return;
  const actual=state.rows.filter(row=>!row.manual).length;
  const desired=$('count').value;
  let counts=selected('count');
  if(desired==='auto'&&actual)counts=plural('colors',actual);
  if(desired!=='auto'&&actual&&actual!==Number(desired)){
   counts=t('countLimit',Number(desired))+' · '+t('detectedTotal',actual);
  }
  const mode=$('filamentMode').value;
  const method=mode==='auto'?selected('detectionMode'):'';
  const setName=mode==='library'&&$('filamentSet').value?selected('filamentSet'):'';
  summary('detection',[selected('filamentMode'),method,setName,counts]);
  const colors=state.rows.map(row=>row.target);
  summary('palette',[colors.length?plural('colors',colors.length):t('noPaletteYet'),matchingPresetName()],colors);
  summary('presets',[t('availablePalettes',$('preset').options.length-1)]);

  const width=Number($('width').value),height=Number($('height').value);
  const size=['width','height','thickness'].map(id=>$(id).value?num(Number($(id).value)):'—').join(' × ')+' mm';
  const type=$('outlineType').value,offset=Number($('outlineOffset').value);
  const shape=[selected('outlineType')];
  if(type==='rounded'){
   const radius=corners.settings(width,height).cornerRadii[0];
   shape.push($('cornersLinked').checked?'R '+num(radius)+' mm':t('customCorners'));
  }
  if(type==='alpha')shape.push(t('offsetSummary',(offset>0?'+':'')+num(offset)));
  summary('outline',shape);
  const offsetApplied=type==='alpha'&&offset&&!state.dirty&&state.preview?.stats.outline;
  const finalSize=offsetApplied?$('outlineSize').textContent:'';
  summary('dimensions',[size,finalSize]);
  const frame=Number($('frameWidth').value);
  const frameActive=frame>0&&type!=='alpha';
  const chips=state.rows.length?[state.backColor,frameActive?state.frameColor:''].filter(Boolean):[];
  summary('backing',[frameActive?t('frameSummary',frame):t('frameOff'),selected('orientation')],chips);
  summary('printing',[selected('detailPreset'),t('nozzleSummary',Number($('nozzle').value)),
   $('autoPitch').checked?'':t('pitchSummary',Number($('pitch').value))]);
 }
 function setup(){
  const saved=storeGet(preferenceKey,{});
  // Old layouts could show saved palettes while the colour editor was closed.
  if(saved.presetsHeading===true)saved.paletteHeading=true;
  for(const button of toggles){
   if(typeof saved[button.id]==='boolean')setOpen(button,saved[button.id]);
   button.onclick=()=>{
    setOpen(button,button.getAttribute('aria-expanded')!=='true');
    remember();
   };
  }
  $('expandAll').onclick=()=>toggleAll(true);
  $('collapseAll').onclick=()=>toggleAll(false);
  const column=document.querySelector('.settings-column');
  column.addEventListener('invalid',event=>reveal(event.target),true);
  column.addEventListener('change',update);
  column.addEventListener('input',event=>{if(event.target.type==='number'||event.target.type==='range')update()});
 }
 setup();
 return {update,revealError};
}
