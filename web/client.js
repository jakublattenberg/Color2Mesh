"use strict";
const $=id=>document.getElementById(id);

// Only local Lucide shapes are referenced. Translate the label inside the control separately.
function uiIcon(name){
 const ns='http://www.w3.org/2000/svg';
 const svg=document.createElementNS(ns,'svg'),use=document.createElementNS(ns,'use');
 svg.setAttribute('class','icon');
 svg.setAttribute('viewBox','0 0 24 24');
 svg.setAttribute('aria-hidden','true');
 svg.setAttribute('focusable','false');
 use.setAttribute('href','#icon-'+name);
 svg.append(use);
 return svg;
}
for(const el of document.querySelectorAll('[data-icon]'))el.prepend(uiIcon(el.dataset.icon));

const token=document.querySelector('meta[name=app-token]')?.content;
const state={flipX:false,flipY:false,source:null,rows:[],preview:null,mode:'processed',zoom:1,rev:0,timer:null,dirty:true,verified:false,exporting:false,loading:false,custom:[],edits:[],painting:false,closing:false};
let regionSelection={regions:[],overlay:null}, selecting=false;
let pixelView, pixelRequest;
let pixelDraft=[], manualPixelRefresh=false;
const settingsPanel=setupSettingsPanel();
const builtin={
 portrait:[{color:'#FCFCFB',label:'white'},{color:'#0B0B0A',label:'black'},{color:'#880203',label:'bloodRed'},{color:'#FABB8B',label:'skin'},{color:'#888686',label:'grey'}],
 mono:[{color:'#FFFFFF',label:'white'},{color:'#000000',label:'black'}]
};
const labelByColor=Object.fromEntries(builtin.portrait.map(c=>[c.color,c.label]));
function storeGet(k,def){try{return JSON.parse(localStorage.getItem(k))??def}catch{return def}}
function storeSet(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch{}}
let language='en', numberFormat, pluralRules;
const liveMessages=new Map();
function t(key,...args){
 const message=translations[key]?.[language==='en'?1:0]||key;
 return message.replace(/\{(\d+)\}/g,(_,i)=>typeof args[i]==='number'?num(args[i]):String(args[i]??''));
}
function plural(key,count){
 const form=pluralRules.select(count);
 return t(form==='one'?key+'One':form==='few'?key+'Few':key,count);
}
function showMessage(id,message,...args){
 if(id==='exportStatus'||id==='toast'||id==='filamentStatus')settingsPanel.revealError(message);
 if(typeof message!=='string'){
  args=message.messageArgs||[];
  message=message.messageKey||'requestError';
 }
 liveMessages.set(id,[message,args]);
 renderMessage(id,message,args);
}
function renderMessage(id,message,args){
 if((message==='invalidSetting'||message==='settingRange')&&args.length)args=[t(args[0]),...args.slice(1)];
 $(id).textContent=t(message,...args);
}
function uiError(key){return Object.assign(Error(key),{messageKey:key})}
function responseError(data){
 return Object.assign(Error(data.error),{messageKey:data.messageKey,messageArgs:data.messageArgs});
}
function rowName(row){return row?.name??(row?.label?t(row.label,row.number):'')}
function setTheme(theme){
 document.documentElement.dataset.theme=theme;
 const button=$('theme'),label=theme==='dark'?'toLightTheme':'toDarkTheme';
 button.querySelector('use').setAttribute('href',theme==='dark'?'#icon-sun':'#icon-moon');
 button.dataset.i18nTitle=button.dataset.i18nAriaLabel=label;
 button.title=t(label);
 button.setAttribute('aria-label',t(label));
 storeSet('c2m-theme',theme);
}
setTheme(storeGet('c2m-theme','dark')==='light'?'light':'dark');
$('theme').onclick=()=>setTheme(document.documentElement.dataset.theme==='dark'?'light':'dark');
function toast(message,...args){if(state.closing)return;showMessage('toast',message,...args);$('toast').hidden=false;clearTimeout(toast.timer);toast.timer=setTimeout(()=>$('toast').hidden=true,5500)}
let browserWorker, nextRequest=0;
const pendingRequests=new Map();
const offlineReady = !token && navigator.serviceWorker ? setupOffline() : null;
function stopBrowserWorker(key){
 browserWorker?.terminate();
 browserWorker=null;
 for(const {reject} of pendingRequests.values())reject(uiError(key));
 pendingRequests.clear();
}
async function browserApi(operation,body,extra){
 if(operation==='shutdown'){
  stopBrowserWorker('closed');
  return {ok:true};
 }
 if(!browserWorker)await offlineReady;
 if(state.closing)throw uiError('closed');
 if(!browserWorker){
  browserWorker=new Worker(new URL('web/browser-worker.js',document.baseURI),{type:'module'});
  browserWorker.onmessage=({data})=>{
   const pending=pendingRequests.get(data.id);
   if(!pending)return;
   pendingRequests.delete(data.id);
   if(data.error)pending.reject(responseError(data));
   else if(data.bytes)pending.resolve({
    blob:new Blob([data.bytes],{type:data.contentType}),
    triangles:data.headers['X-Mesh-Triangles'],materials:data.headers['X-Mesh-Materials']
   });
   else pending.resolve(data.result);
  };
  browserWorker.onerror=()=>stopBrowserWorker('browserStartError');
 }
 const id=++nextRequest;
 const filename=decodeURIComponent(extra['X-Filename']||'obrazek');
 return new Promise((resolve,reject)=>{
  pendingRequests.set(id,{resolve,reject});
  try{browserWorker.postMessage({id,operation,body,filename})}
  catch(error){pendingRequests.delete(id);reject(error)}
 });
}
async function api(path,body={},binary=false,extra={}){
 if(!token)return browserApi(path,body,extra);
 const isRaw=body instanceof Blob||body instanceof ArrayBuffer;
 const response=await fetch('/api/'+path,{method:'POST',headers:{'X-Color2Mesh-Token':token,'Content-Type':isRaw?'application/octet-stream':'application/json',...extra},body:isRaw?body:JSON.stringify(body)});
 if(!response.ok){
  const data=await response.json().catch(()=>({error:response.statusText}));
  throw responseError(data);
 }
 if(binary)return {blob:await response.blob(),triangles:response.headers.get('X-Mesh-Triangles'),materials:response.headers.get('X-Mesh-Materials')};
 return await response.json();
}
function busy(flag,msg='working'){if(state.closing)return;$('busyOverlay').hidden=!flag;showMessage('busyLabel',msg)}
function cs(v){return String(v).toUpperCase()}
function num(v){return numberFormat.format(v)}
function sizeText(s){return [s.width,s.height,s.thickness].map(num).join(' × ')+' mm'}
const numericSettings=['width','height','thickness','depth','pitch','minArea','nozzle','frameWidth'];
function currentSettings(){
 const s={};
 for(const k of numericSettings)s[k]=Number($(k).value);
 s.backColor=state.backColor||'#0B0B0A';s.orientation=$('orientation').value;s.smooth=$('smooth').checked;
 s.autoPitch=$('autoPitch').checked;s.style=$('style').value;
 Object.assign(s,corners.settings(s.width,s.height),masks.settings());
 s.flipX=state.flipX;s.flipY=state.flipY;
 s.frameColor=state.frameColor||'#FFA000';
 if(state.paletteDistance)s.paletteDistance=state.paletteDistance;
 return s;
}
function validateSettings(s){
 for(const k of numericSettings)if(!Number.isFinite(s[k])||s[k]<0)throw uiError('invalidNumbers');
 if(s.width<1||s.height<1||s.thickness<.05||s.depth<.05)throw uiError('positiveDimensions');
 if(s.depth>s.thickness)throw uiError('depthTooLarge');
 if(s.frameWidth*2>=Math.min(s.width,s.height))throw uiError('frameSize');
}
function uniqueTargets(){return [...new Set(state.rows.map(r=>cs(r.target)))]}
function refreshPaintTargets(){
 const select=$('paintTarget'), selected=select.value;
 select.replaceChildren(...uniqueTargets().map(color=>{
  const name=rowName(state.rows.find(row=>cs(row.target)===color));
  return new Option(name ? name+' · '+color : color,color);
 }));
 if([...select.options].some(option=>option.value===selected))select.value=selected;
 renderPaintSwatches();
}
// The existing target select remains the single selection for every painting mode.
function renderPaintSwatches(){
 const select=$('paintTarget');
 $('paintSwatches').replaceChildren(...Array.from(select.options,option=>{
  const button=document.createElement('button');
  button.type='button';
  button.value=option.value;
  button.style.backgroundColor=option.value;
  button.title=option.textContent;
  button.setAttribute('aria-label',option.textContent);
  return button;
 }));
 syncPaintSwatches();
}
function syncPaintSwatches(){
 const select=$('paintTarget');
 for(const swatch of $('paintSwatches').children){
  swatch.disabled=select.disabled;
  swatch.setAttribute('aria-pressed',String(swatch.value===select.value));
 }
}
$('paintSwatches').onclick=event=>{
 const swatch=event.target.closest('button');
 if(!swatch||swatch.disabled)return;
 $('paintTarget').value=swatch.value;
 $('paintTarget').dispatchEvent(new Event('change',{bubbles:true}));
};
$('paintTarget').addEventListener('change',syncPaintSwatches);

const paletteColorFields={backColor:'backChoice',frameColor:'frameColor',offsetColor:'offsetColor'};
function refreshPaletteChoices(){
 const colors=uniqueTargets();
 const options=colors.map(color=>{
  const row=state.rows.find(r=>cs(r.target)===color);
  return [rowName(row)||color,color];
 });
 for(const [key,id] of Object.entries(paletteColorFields)){
  const choice=$(id);
  if(!colors.length){
   choice.replaceChildren(new Option(t('backingNoPalette'),''));
   choice.disabled=true;
   continue;
  }
  const current=state[key]||(key==='backColor'?'#0B0B0A':'#FFA000');
  state[key]=choosePaletteColor(colors,current);
  choice.replaceChildren(...options.map(([label,color])=>new Option(label,color)));
  choice.disabled=false;
  choice.value=state[key];
 }
}
function renderDiagram(){
 const s=currentSettings(),base=Math.max(0,s.thickness-s.depth);const f=Math.max(.02,Math.min(1,s.depth/Math.max(.05,s.thickness)));
 $('crossFront').style.height=Math.max(3,46*f)+'px';$('crossBack').style.height=Math.max(0,46*(1-f))+'px';$('crossBack').style.minHeight='0px';
 $('crossBack').style.background=s.backColor;$('crossFront').replaceChildren();
 for(const c of uniqueTargets().length?uniqueTargets():['#FCFCFB','#0B0B0A','#880203','#FABB8B','#888686']){let div=document.createElement('div');div.style.background=c;$('crossFront').append(div)}
 $('frontLabel').textContent=t('frontDepth',s.depth);$('backLabel').textContent=t('backDepth',base);
 $('backHex').textContent=state.rows.length?s.backColor:'—';$('backSwatch').style.background=state.rows.length?s.backColor:'';
 $('metricSize').textContent=sizeText(s);
}
$('paletteRows').addEventListener('input',()=>{state.autoPalette=false});
$('paletteRows').addEventListener('change',()=>{state.autoPalette=false});
function materialRoles(colour,preview){
 if(!preview)return [];
 const roles=[], {settings:s,stats}=preview;
 if(stats.imageColors?.includes(colour))roles.push('colourImage');
 if(s.depth<s.thickness&&s.backColor===colour)roles.push('backing');
 if(!stats.outline&&s.frameWidth>0&&s.frameColor===colour)roles.push('colourFrame');
 for(const [role,color] of Object.entries(stats.geometryRoles||{}))if(color===colour)roles.push(role);
 return roles;
}
function hasReferences(colour){
 const referenced=edit=>edit.to===colour||edit.from===colour||edit.regions?.some(r=>r.from===colour);
 const s=currentSettings();
 return materialRoles(colour,state.preview).length||
  (s.frameWidth>0&&s.frameColor===colour)||
  (s.outlineType==='alpha'&&s.outlineOffset>0&&s.offsetColor===colour)||
  (s.backColor===colour&&(s.depth<s.thickness||(s.outlineType==='alpha'&&!s.preserveHoles)))||
  editsForPreview().some(referenced)||regionSelection.regions.some(r=>r.from===colour);
}
function removeRow(row){
 const i=state.rows.indexOf(row);
 if(i<0||state.dirty||state.loading||state.painting||state.exporting||state.detecting)return;
 if(!row.manual&&state.rows.filter(r=>!r.manual).length<2){toast('keepOne');return}
 if(row.locked||state.preview.stats.sourceUsage[i]||
    (!state.rows.some(r=>r!==row&&r.target===row.target)&&hasReferences(row.target))){
  toast('colourInUse');return;
 }
 state.rows.splice(i,1);
 if(state.filamentBaseline&&!state.filamentBaseline.adapted)state.filamentBaseline.palette.splice(i,1);
 state.preview.stats.sourceUsage.splice(i,1);
 state.autoPalette=false;
 setAppliedPreset('');paletteRows();
 paletteOnly();
}
function paletteOnly(){
 // No uploaded source, preview or geometry is replaced by palette bookkeeping.
 const stats=state.preview?.stats;
 if(stats){
  while(stats.sourceUsage.length<state.rows.length)stats.sourceUsage.push(0);
  renderStats(state.preview);
 }
 syncControls();
}
// Priority colour selection is a palette edit, not a local repaint.
let priorityPicker=null;
function setRowTarget(row,color){
 const previous=row.target;
 const used=hasReferences(previous)&&!state.rows.some(r=>r!==row&&r.target===previous);
 row.target=cs(color);delete row.filament;
 if(row.manual)row.source=row.target;
 if(!uniqueTargets().includes(previous)){
  for(const key of Object.keys(paletteColorFields))if(state[key]===previous)state[key]=row.target;
  if(used){
   const replace=value=>value===previous?row.target:value;
   state.edits=mapEditColors(state.edits,replace);
   pixelDraft=mapEditColors(pixelDraft,replace);
  }
 }
 return used;
}
function togglePriorityLock(row){
 if(state.dirty||state.detecting||state.loading||state.painting||state.exporting)return;
 row.locked=!row.locked;paletteRows();syncControls();
}
function renderPriorityPicker(){
 const button=$('priorityPicker'),active=!!priorityPicker;
 button.setAttribute('aria-pressed',String(active));
 $('priorityPickerHint').hidden=!active;
 if(active)showMessage('priorityPickerHint',priorityPicker.row?'priorityPickImage':'priorityPickRow');
 $('paletteRows').classList.toggle('priority-picking',active&&!priorityPicker.row);
 $('previewImage').classList.toggle('priority-sample',active&&!!priorityPicker.row&&state.mode==='original');
}
function cancelPriorityPicker(){
 if(!priorityPicker)return;
 priorityPicker=null;renderPriorityPicker();
}
function canPickPriority(){
 return !!state.source&&!!state.preview&&!state.dirty&&!state.loading&&!state.detecting&&
        !state.painting&&!state.exporting&&!selecting&&!pixelRefreshPending()&&
        $('filamentMode').value==='auto'&&state.rows.some(row=>!row.manual);
}
$('priorityPicker').onclick=()=>{
 if(priorityPicker){cancelPriorityPicker();return}
 if(!canPickPriority())return;
 priorityPicker={sourceId:state.source.id,row:null};
 renderPriorityPicker();toast('priorityPickRow');
};
document.addEventListener('keydown',event=>{
 if(event.key==='Escape'&&priorityPicker){event.preventDefault();cancelPriorityPicker()}
});
function choosePriorityRow(row,event){
 if(!priorityPicker||priorityPicker.row)return;
 event.preventDefault();
 if(row.manual||!canPickPriority()){cancelPriorityPicker();return}
 priorityPicker.row=row;state.mode='original';showImage();renderPriorityPicker();
 toast('priorityPickImage');
 if(matchMedia('(max-width:760px)').matches)$('dropArea').scrollIntoView({block:'center'});
}
function samplePriorityColor(event){
 if(!priorityPicker)return false;
 const row=priorityPicker.row,img=event.currentTarget;
 if(!row){toast('priorityPickRow');return true}
 if(!canPickPriority()||!state.rows.includes(row)||state.source.id!==priorityPicker.sourceId||state.mode!=='original'){
  cancelPriorityPicker();return true;
 }
 if(!img.complete||!img.naturalWidth)return true;
 const rect=img.getBoundingClientRect(),scale=Math.min(rect.width/img.naturalWidth,rect.height/img.naturalHeight);
 const width=img.naturalWidth*scale,height=img.naturalHeight*scale;
 const x=(event.clientX-rect.left-(rect.width-width)/2)/width;
 const y=(event.clientY-rect.top-(rect.height-height)/2)/height;
 if(x<0||x>=1||y<0||y>=1)return true;
 let col=Math.min(img.naturalWidth-1,Math.floor(x*img.naturalWidth)),line=Math.min(img.naturalHeight-1,Math.floor(y*img.naturalHeight));
 if(state.flipX)col=img.naturalWidth-1-col;
 if(state.flipY)line=img.naturalHeight-1-line;
 const canvas=document.createElement('canvas');canvas.width=1;canvas.height=1;
 const ctx=canvas.getContext('2d',{willReadFrequently:true});
 if(!ctx)return true;
 ctx.drawImage(img,col,line,1,1,0,0,1,1);
 const rgba=ctx.getImageData(0,0,1,1).data;
 const threshold=state.preview.settings.outlineType==='alpha'?Math.max(1,state.preview.settings.alphaThreshold):1;
 if(rgba[3]<threshold){toast('priorityTransparent');return true}
 const color='#'+Array.from(rgba.slice(0,3),v=>v.toString(16).padStart(2,'0')).join('').toUpperCase();
 const sameTarget=!row.filament&&row.target===row.source;
 cancelPriorityPicker();row.source=color;row.locked=true;
 if(sameTarget)setRowTarget(row,color);
 state.autoPalette=false;setAppliedPreset('');paletteRows();state.mode='processed';showImage();markDirty();
 toast('priorityPicked',color);
 return true;
}
function paletteRows(){
 const root=$('paletteRows');root.replaceChildren();
 state.rows.forEach((row,i)=>{
  const div=document.createElement('div');div.className='palette-row';
  const src=document.createElement('input');src.type='color';src.value=row.source.toLowerCase();src.title=t('sourceColor',row.source);src.setAttribute('aria-label',t('sourceColor',i+1));
  src.addEventListener('click',event=>choosePriorityRow(row,event));
  src.addEventListener('change',()=>{row.source=cs(src.value);filamentUI.renderMatches();markDirty()});
  const manual=document.createElement('button');
  if(row.manual){
   manual.type='button';manual.className='manual-source';manual.title=t('manualOnlyHint');
   manual.textContent=t(row.locked?'manualLocked':'manualOnly');
   manual.setAttribute('aria-pressed',String(!!row.locked));
   manual.setAttribute('aria-label',t('useManual',rowName(row)||row.target));
   manual.onclick=()=>{
    if(state.detecting||state.loading||state.painting||state.exporting)return;
    togglePriorityLock(row);
   };
  }
  const target=document.createElement('input');target.type='color';target.value=row.target.toLowerCase();target.title=t('filamentColor',row.target);target.setAttribute('aria-label',t('filamentColor',i+1));
  target.addEventListener('change',()=>{
   const used=setRowTarget(row,target.value);
   $('paletteCount').textContent=plural('colors',state.rows.length);
   refreshPaletteChoices();refreshPaintTargets();filamentUI.renderMatches();
   if(row.manual&&!used)paletteOnly();
   else markDirty();
  });
  const name=document.createElement('input');name.type='text';name.value=rowName(row);name.maxLength=70;name.placeholder=t('name');name.setAttribute('aria-label',t('filamentName',i+1));
  name.addEventListener('input',()=>{row.name=name.value;refreshPaletteChoices();refreshPaintTargets();paletteOnly()});
  const lock=document.createElement('button');lock.type='button';lock.className='priority-lock';
  lock.append(uiIcon(row.locked?'lock':'lock-open'));lock.setAttribute('aria-pressed',String(!!row.locked));
  lock.title=t(row.locked?'priorityUnlock':'priorityLock',i+1);lock.setAttribute('aria-label',lock.title);
  lock.onclick=()=>togglePriorityLock(row);
  const del=document.createElement('button');del.className='remove';del.type='button';del.append(uiIcon('x'));del.title=t('removeColor',i+1);del.setAttribute('aria-label',t('removeColor',i+1));del.disabled=state.rows.length===1||!!row.locked;
  del.onclick=()=>removeRow(row);
  div.append(row.manual?manual:src,target,name,lock,del);root.append(div);
 });
 if(!state.rows.length){let p=document.createElement('p');p.className='placeholder';p.textContent=t('paletteEmpty');root.append(p)}
 $('paletteCount').textContent=plural('colors',state.rows.length);$('addColor').disabled=!state.source||state.rows.length>=9;$('savePalette').disabled=!state.rows.length;
 refreshPaletteChoices();refreshPaintTargets();renderDiagram();filamentUI.renderMatches();
 renderPriorityPicker();settingsPanel.update();
}
function resetFilamentPalette(){state.paletteDistance=null;state.filamentBaseline=null}
function setColorCount(value){$('count').value=value;state.activeCount=value}
function targetColorCount(){return $('count').value==='auto'?Math.max(2,state.rows.filter(row=>!row.manual||row.locked).length):Number($('count').value)}
function rowsFromPalette(colors,locked=[],count=9){
 resetFilamentPalette();
 state.autoPalette=true;
 state.rows=paletteRowsFor(colors,locked,count);
 paletteRows();
}
function selectPreset(value){
 const preset=$('preset');
 preset.value=[...preset.options].some(option=>option.value===value)?value:'';
 $('deletePalette').disabled=!preset.value;
 settingsPanel.update();
 $('applyPalette').disabled=!preset.value||!state.source||state.loading||state.painting||state.exporting||!!state.detecting;
}
function setAppliedPreset(value){selectPreset(value);state.appliedPreset=$('preset').value}
function hiddenPresets(){
 const hidden=storeGet('c2m-hidden-palettes',[]);
 return Array.isArray(hidden)?hidden.filter(id=>Object.hasOwn(builtin,id)):[];
}
function loadPresets(){
 const stored=storeGet('c2m-palettes',[]);
 state.custom=(Array.isArray(stored)?stored:[]).filter(p=>p&&typeof p.name==='string'&&Array.isArray(p.colors)&&p.colors.length>=2&&p.colors.length<=9&&p.colors.every(c=>/^#[0-9a-f]{6}$/i.test(c?.color)));
 if(state.custom.some(p=>!p.id)){
  state.custom=state.custom.map(p=>p.id?p:{...p,id:crypto.randomUUID()});
  storeSet('c2m-palettes',state.custom);
 }
 const hidden=hiddenPresets();
 for(const p of [...$('preset').options])if(p.value.startsWith('custom:')||hidden.includes(p.value))p.remove();
 state.custom.forEach((p,i)=>$('preset').add(new Option(p.name,'custom:'+i)));
 filamentUI.refreshLanguage();
}
loadPresets();
$('savePalette').onclick=()=>{
 const name=prompt(t('namePalette'),t('myPalette'));
 if(!name||!name.trim())return;
 const colors=uniqueTargets().map(c=>({color:c,name:rowName(state.rows.find(r=>cs(r.target)===c))||c}));
 if(colors.length<2){toast('paletteMin');return}
 state.custom.push({id:crypto.randomUUID(),name:name.trim().slice(0,60),colors});storeSet('c2m-palettes',state.custom);loadPresets();setAppliedPreset('custom:'+(state.custom.length-1));toast('paletteSaved');
};
$('deletePalette').onclick=()=>{
 const saved=$('preset').value;
 try{
  if(saved.startsWith('custom:')){
   const index=Number(saved.slice(7));
   const remaining=state.custom.filter((_,i)=>i!==index);
   localStorage.setItem('c2m-palettes',JSON.stringify(remaining));
  }else if(Object.hasOwn(builtin,saved)){
   localStorage.setItem('c2m-hidden-palettes',JSON.stringify([...hiddenPresets(),saved]));
  }else return;
 }catch{toast('paletteDeleteError');return}
 if(state.appliedPreset===saved)state.appliedPreset='';
 loadPresets();selectPreset('');toast('paletteDeleted');
};
$('preset').onchange=()=>selectPreset($('preset').value);
$('applyPalette').onclick=()=>{
 const p=$('preset').value;
 const cols=p.startsWith('custom:')?state.custom[Number(p.slice(7))]?.colors:builtin[p];
 if(!cols||!state.source)return;
 resetFilamentPalette();
 state.autoPalette=false;
 state.rows=cols.map(c=>({source:cs(c.color),target:cs(c.color),label:c.label,name:c.label?undefined:c.name||c.color}));
 setAppliedPreset(p);setColorCount(String(cols.length));paletteRows();markDirty();
};
$('addColor').onclick=()=>{
 if($('addColor').disabled||state.rows.length>=9)return;
 const used=new Set(state.rows.flatMap(row=>[row.source,row.target]));
 let candidate=['#FFFFFF','#000000','#FBBB8B','#880203','#888686','#3366AA','#DD9444','#225533','#AA3388'].find(c=>!used.has(c));
 for(let n=1;!candidate;n++){
  const color='#'+n.toString(16).padStart(6,'0').toUpperCase();
  if(!used.has(color))candidate=color;
 }
 state.autoPalette=false;
 const number=Array.from({length:9},(_,i)=>i+1).find(n=>!state.rows.some(r=>r.number===n));
 const row={manual:true,source:candidate,target:candidate,label:'colorName',number};
 state.rows.push(row);
 if(state.filamentBaseline&&!state.filamentBaseline.adapted)state.filamentBaseline.palette.push({...row});
 setAppliedPreset('');paletteRows();paletteOnly();
};
$('count').onchange=()=>filamentUI.sync();
const defaultVividOptions={rareStrength:8,noiseGuard:true};
let appliedDetectionMode='balanced', appliedDetectionOptions={...defaultVividOptions};

function vividOptions(){
 return {rareStrength:Number($('rareStrength').value),noiseGuard:$('noiseGuard').checked};
}
function showVividOptions(options){
 $('rareStrength').value=String(options.rareStrength);
 $('noiseGuard').checked=options.noiseGuard;
 renderDetectionHelp();
}
function renderVividStatus(){
 const vivid=$('detectionMode').value==='vivid';
 $('vividOptions').hidden=!vivid;
 const options=vividOptions();
 const pending=options.rareStrength!==appliedDetectionOptions.rareStrength||
  options.noiseGuard!==appliedDetectionOptions.noiseGuard;
 $('vividPending').hidden=!vivid||!pending;
}
$('rareStrength').onchange=$('noiseGuard').onchange=renderVividStatus;
$('resetVivid').onclick=()=>showVividOptions(defaultVividOptions);

function renderDetectionHelp(){
 renderVividStatus();
 showMessage('detectionHelp',$('detectionMode').selectedOptions[0].dataset.hint);
}
$('detectionMode').onchange=renderDetectionHelp;
async function detectPalette(requested,{reset=false}={}){
 if(!state.source)return;
 const count=requested==='auto'?null:Number(requested);
 const mode=reset?'balanced':$('detectionMode').value;
 const locked=reset?[]:state.rows.filter(row=>row.locked), previous=state.activeCount||'auto';
 if(count!==null&&locked.length>count){setColorCount(previous);filamentUI.sync();toast('filamentLocks');return}
 const sourceId=state.source.id, revision=state.rev, pending={};
 state.detecting=pending;busy(true,'detecting');syncControls();
 try{
  const detectionOptions=vividOptions();
  const fixedRows=locked.map(activateRow).map(row=>({source:row.source,target:row.target}));
  const result=await api('palette',{sourceId,crop:state.source.crop,count,mode,detectionOptions,shape:currentSettings(),fixedRows});
  if(state.closing||sourceId!==state.source?.id||state.detecting!==pending)return;
  if(revision!==state.rev||(!reset&&requested!==$('count').value)){setColorCount(state.activeCount||'auto');return}
  if(reset){
   state.edits=[];clearPixelDraft();
   state.mode='processed';
   $('detectionMode').value=mode;
   renderDetectionHelp();
   filamentUI.setMode('auto');
  }
  appliedDetectionMode=mode;
  if(mode==='vivid')appliedDetectionOptions=detectionOptions;
  renderVividStatus();
  setColorCount(requested);setAppliedPreset('');
  rowsFromPalette(result.palette,locked.map(activateRow),count??Math.max(result.palette.length,locked.length));
  markDirty();
  return true;
 }catch(e){
  if(state.detecting===pending&&!state.closing){setColorCount(previous);toast(e)}
 }finally{
  if(state.detecting===pending){
   state.detecting=null;
   if(!state.closing&&!state.loading){busy(false);syncControls()}
  }
 }
}
function pixelEditing(){
 return state.mode==='processed'&&!!state.preview&&(!state.dirty||pixelDraft.length>0)&&!$('paintControls').hidden&&$('paintMode').value==='pixel';
}
function pixelRefreshPending(){return manualPixelRefresh||pixelDraft.length>0}
function clearPixelDraft(){pixelDraft=[];manualPixelRefresh=false}
function mapEditColors(edits,lookup){
 return edits.map(edit=>{
  const mapped={...edit,to:lookup(edit.to)};
  if(edit.mode==='merge')mapped.regions=edit.regions.map(region=>({...region,from:lookup(region.from)}));
  else mapped.from=lookup(edit.from);
  return mapped;
 });
}
function editsForPreview(){return [...state.edits,...pixelDraft]}
async function loadPixelPreview(id){
 if(pixelRequest===id)return;
 pixelRequest=id;
 try{
  const {image}=await api('pixel-preview',{previewId:id});
  if(!state.closing&&state.preview?.id===id){pixelView={id,image};showImage()}
 }catch(error){if(pixelEditing()&&state.preview?.id===id)toast(error)}
 finally{if(pixelRequest===id)pixelRequest=null}
}
const flipAxes=['flipX','flipY'];
function showFlips(image,original=true){
 image.classList.toggle('flip-x',original&&state.flipX);
 image.classList.toggle('flip-y',original&&state.flipY);
}
function restoreFlips(settings={}){
 for(const axis of flipAxes){
  state[axis]=!!settings[axis];
  $(axis).setAttribute('aria-pressed',String(state[axis]));
 }
}
for(const axis of flipAxes)$(axis).onclick=()=>{
 state[axis]=!state[axis];
 $(axis).setAttribute('aria-pressed',String(state[axis]));
 // Commit queued pixels once in their source grid when changing orientation.
 const pending=pixelRefreshPending();
 markDirty();
 clearTimeout(state.timer);
 if(state.mode==='original')showImage();
 updatePreview(null,pending);
};
function showImage(){
 if(!state.source){$('empty').hidden=false;$('stage').hidden=true;return}
 $('empty').hidden=true;$('stage').hidden=false;
 const pixels=pixelEditing()&&pixelView?.id===state.preview.id;
 masks.syncStage(state.preview);
 if(pixelEditing()&&!pixels)loadPixelPreview(state.preview.id);
 corners.clip();
 const data=state.mode==='original'||!state.preview?(state.preview?.alphaOriginal||state.source.croppedOriginal||state.source.original):pixels?pixelView.image:state.preview.unmasked||state.preview.image;
 const img=$('previewImage');const src='data:image/png;base64,'+data;if(img.src!==src)img.src=src;else fitImage();
 showFlips(img,state.mode==='original'||!state.preview);
 img.classList.toggle('pixel-preview',pixels);
 for(const [mode,id] of [['processed','processedTab'],['original','originalTab']]){
  const active=state.mode===mode;
  $(id).classList.toggle('selected',active);
  $(id).setAttribute('aria-pressed',String(active));
 }
 syncPaintControls();
}
function fitImage(){
 const img=$('previewImage'),area=$('dropArea');
 if(!img.naturalWidth||!img.naturalHeight)return;
 const availW=Math.max(20,area.clientWidth-40),availH=Math.max(20,area.clientHeight-40);
 const fit=Math.min(availW/img.naturalWidth,availH/img.naturalHeight);
 const width=img.naturalWidth*fit*state.zoom,height=img.naturalHeight*fit*state.zoom;
 img.style.width=Math.round(width)+'px';img.style.height=Math.round(height)+'px';
 // The stage follows the viewport via CSS. A fixed pixel size can keep both
 // scrollbars alive after Fit by including their width in the next resize.
 const fitButton=$('zoomFit'),percent=num(Math.round(state.zoom*100))+' %';
 fitButton.querySelector('span').textContent=state.zoom===1?t('fit'):percent;
 fitButton.setAttribute('aria-label',state.zoom===1?t('fitHint'):t('zoomFitPercent',percent));
 syncPixelGrid();
}
$('previewImage').onload=fitImage;
const previewResizeObserver=new ResizeObserver(fitImage);
previewResizeObserver.observe($('dropArea'));
$('zoomIn').onclick=()=>{state.zoom=Math.min(32,state.zoom*1.35);fitImage()};
$('zoomOut').onclick=()=>{state.zoom=Math.max(.5,state.zoom/1.35);fitImage()};
$('zoomFit').onclick=()=>{state.zoom=1;fitImage()};
$('processedTab').onclick=()=>{cancelPriorityPicker();state.mode='processed';showImage()};
$('originalTab').onclick=()=>{state.mode='original';showImage()};
function canPaint(){
 return !$('paintControls').hidden&&state.mode==='processed'&&!!$('paintTarget').value&&
        !!state.preview&&!state.dirty&&!state.exporting&&!state.loading&&!state.painting&&!selecting&&
        ($('paintMode').value==='pixel'?pixelView?.id===state.preview.id:!pixelRefreshPending());
}
function resetSelection(){regionSelection={regions:[],overlay:null}}
function syncPixelGrid(){
 const grid=$('pixelGrid'),img=$('previewImage');
 $('pixelDraft').hidden=!pixelDraft.length||!pixelEditing()||pixelView?.id!==state.preview.id;
 if(!pixelEditing()||pixelView?.id!==state.preview.id||!img.complete){grid.hidden=true;return}
 const [cols,rows]=state.preview.stats.grid;
 const view=state.preview.stats.outline?.viewport||[0,0,1,1];
 const width=img.clientWidth/cols/(view[2]-view[0]),height=img.clientHeight/rows/(view[3]-view[1]);
 grid.hidden=Math.min(width,height)<5;
 grid.style.setProperty('--pixel-width',width+'px');
 grid.style.setProperty('--pixel-height',height+'px');
}
function paintPixel(x,y,target){
 const [w,h]=state.preview.stats.grid;
 const col=Math.floor(x*w),row=Math.floor(y*h);
 const canvas=$('pixelDraft'),ctx=canvas.getContext('2d',{willReadFrequently:true});
 if(!pixelDraft.length){
  canvas.width=w;canvas.height=h;
  ctx.drawImage($('previewImage'),0,0);
 }
 const rgba=ctx.getImageData(col,row,1,1).data;
 const before='#'+[...rgba.slice(0,3)].map(channel=>channel.toString(16).padStart(2,'0')).join('').toUpperCase();
 if(before===target)return;
 ctx.fillStyle=target;ctx.fillRect(col,row,1,1);
 // Save seeds in the same source-relative coordinates as region and merge edits.
 const {flipX,flipY}=state.preview.settings;
 pixelDraft.push({x:((flipX?w-1-col:col)+.5)/w,y:((flipY?h-1-row:row)+.5)/h,from:before,to:target,mode:'pixel',grid:[w,h]});
 syncControls();
}
function syncPaintControls(){
 $('paintToggle').setAttribute('aria-pressed',String(!$('paintControls').hidden));
 const idle=!state.loading&&!state.exporting&&!state.painting;
 const merge=$('paintMode').value==='merge';
 const pixel=$('paintMode').value==='pixel';
 const count=regionSelection.regions.length;
 $('paintToggle').disabled=!state.source||!idle||!state.rows.length;
 syncPaintSwatches();
 $('paintUndo').disabled=$('paintReset').disabled=(!state.edits.length&&!pixelDraft.length)||!idle;
 $('mergeControls').hidden=!merge;
 $('applyMerge').disabled=!count||!canPaint();
 $('clearSelection').disabled=!count&&!selecting;
 $('zoomPixels').hidden=!pixel;
 $('zoomPixels').disabled=!pixelEditing()||pixelView?.id!==state.preview?.id;
 // Both refresh buttons use the same action. Keep one reachable with the tools closed.
 $('refreshPixels').hidden=!pixelRefreshPending();
 $('refresh').hidden=!$('paintControls').hidden&&!$('refreshPixels').hidden;
 $('refreshPixels').disabled=!idle;
 $('previewImage').classList.toggle('paintable',canPaint());
 renderPriorityPicker();
 $('paintStatus').textContent=pixelRefreshPending()?t('pixelRefreshHint'):state.mode==='original'?t('switchResult')
  :merge?(count?t('selectedRegions',count):t('mergeHint')):t(pixel?'pixelHint':'clickRegion');
 const highlight=$('regionHighlight');
 highlight.hidden=!merge||state.mode!=='processed'||state.dirty||$('paintControls').hidden||!regionSelection.overlay;
 if(regionSelection.overlay){
  const src='data:image/png;base64,'+regionSelection.overlay;
  if(highlight.src!==src)highlight.src=src;
 }else highlight.removeAttribute('src');
 syncPixelGrid();
}
$('paintToggle').onclick=()=>{
 const controls=$('paintControls');
 controls.hidden=!controls.hidden;
 $('paintToggle').setAttribute('aria-expanded',String(!controls.hidden));
 if(!controls.hidden)state.mode='processed';
 else resetSelection();
 showImage();
};
$('paintMode').onchange=()=>{resetSelection();showImage()};
$('zoomPixels').onclick=()=>{
 const area=$('dropArea'),[w,h]=state.preview.stats.grid;
 const fit=Math.min(Math.max(20,area.clientWidth-40)/w,Math.max(20,area.clientHeight-40)/h);
 if(fit*state.zoom>=8)return;
 state.zoom=Math.min(32,Math.max(1,8/fit));
 fitImage();
 area.scrollLeft=(area.scrollWidth-area.clientWidth)/2;
 area.scrollTop=(area.scrollHeight-area.clientHeight)/2;
};
$('clearSelection').onclick=()=>{resetSelection();syncPaintControls()};
$('applyMerge').onclick=()=>{
 if(canPaint()&&regionSelection.regions.length){
  updatePreview({mode:'merge',to:$('paintTarget').value,regions:regionSelection.regions});
 }
};
$('paintUndo').onclick=()=>{
 if(pixelDraft.length){
  const {x,y,from,grid:[w,h]}=pixelDraft.pop();
  const ctx=$('pixelDraft').getContext('2d');
  const {flipX,flipY}=state.preview.settings;
  ctx.fillStyle=from;ctx.fillRect(Math.floor((flipX?1-x:x)*w),Math.floor((flipY?1-y:y)*h),1,1);
  syncControls();
  return;
 }
 if(state.edits.pop()?.mode==='pixel'&&$('paintMode').value==='pixel')manualPixelRefresh=true;
 markDirty();
};
$('paintReset').onclick=()=>{
 const defer=pixelRefreshPending()||$('paintMode').value==='pixel';
 pixelDraft=[];
 if(!state.edits.length){syncControls();return}
 if(defer)manualPixelRefresh=true;
 state.edits=[];markDirty();
};
async function selectRegion(point){
 const current=regionSelection, previewId=state.preview.id;
 selecting=true;syncControls();
 try{
  const result=await api('select-regions',{previewId,point,selection:current.regions});
  if(!state.closing&&state.preview?.id===previewId&&regionSelection===current){
   regionSelection={regions:result.selection,overlay:result.overlay};
  }
 }catch(error){if(regionSelection===current)toast(error)}
 finally{selecting=false;if(!state.closing)syncControls()}
}
$('previewImage').onclick=event=>{
 if(samplePriorityColor(event))return;
 const img=event.currentTarget;
 if(!canPaint()||!img.complete||!img.naturalWidth)return;
 const rect=img.getBoundingClientRect();
 const scale=Math.min(rect.width/img.naturalWidth,rect.height/img.naturalHeight);
 const width=img.naturalWidth*scale,height=img.naturalHeight*scale;
 let x=(event.clientX-rect.left-(rect.width-width)/2)/width;
 let y=(event.clientY-rect.top-(rect.height-height)/2)/height;
 if(x<0||x>=1||y<0||y>=1)return;
 const {settings,stats}=state.preview;
 if(stats.outline){
  const mapped=masks.paint(x,y,state.preview);
  if(!mapped)return;
  [x,y]=mapped;
 }else if(!corners.contains(x,y,settings))return;
 if(stats.frame && !stats.outline){
  const [horizontal,vertical]=stats.frame.width;
  if(!corners.contains(x,y,settings,settings.frameWidth)||
     Math.min(x,1-x)*settings.width<horizontal||Math.min(y,1-y)*settings.height<vertical){
   toast('frameEditHint');return;
  }
 }
 const mode=$('paintMode').value;
 if(mode==='merge')selectRegion({x,y});
 else if(mode==='pixel')paintPixel(x,y,$('paintTarget').value);
 else updatePreview({x,y,to:$('paintTarget').value,mode});
};
function syncControls(){
 if(state.closing)return;
 $('outlineDetectionHelp').hidden=!outlineKey(currentSettings());
 const available=!!state.source, busyWithEdit=state.exporting||state.painting;
 const ready=!!state.preview&&!state.dirty&&!busyWithEdit&&!state.loading&&!state.detecting;
 const pending=pixelRefreshPending();
 $('crop').disabled=!available||state.loading||busyWithEdit||!!state.detecting||selecting;
 $('addColor').disabled=!ready||state.rows.length>=9;
 if(priorityPicker&&(!canPickPriority()||state.source?.id!==priorityPicker.sourceId||priorityPicker.row&&!state.rows.includes(priorityPicker.row)))cancelPriorityPicker();
 $('priorityPicker').disabled=!canPickPriority();
 for(const button of $('paletteRows').querySelectorAll('.priority-lock'))button.disabled=!ready||selecting;
 for(const id of flipAxes)$(id).disabled=$('crop').disabled;
 $('originalTab').disabled=$('processedTab').disabled=!available;
 $('export').disabled=$('slicer').disabled=$('downloadPng').disabled=!ready||pending;
 $('refresh').disabled=!available||busyWithEdit||state.loading||!!state.detecting;
 $('saveProject').disabled=!ready;$('openProject').disabled=busyWithEdit||state.loading;
 $('count').disabled=!available||busyWithEdit||state.loading;$('preset').disabled=busyWithEdit||state.loading||!!state.detecting;
 $('applyPalette').disabled=!available||!$('preset').value||$('preset').disabled;
 $('sample').disabled=busyWithEdit||state.loading;$('upload').disabled=busyWithEdit||state.loading;
 const validity=t(pending?'pixelRefresh':ready?(state.verified?'geometryVerified':'previewReady'):available?'waitingUpdate':'waitingImage');
 if($('validity').textContent!==validity)$('validity').textContent=validity;
 syncPaintControls();
 filamentUI.sync();
 settingsPanel.update();
}
function markDirty(){
 if(state.closing)return;
 corners.sync();corners.clip();
 if(pixelDraft.length)manualPixelRefresh=true;
 resetSelection();state.dirty=true;state.rev++;syncControls();renderDiagram();
 clearTimeout(state.timer);if(!state.source||state.exporting||state.painting||pixelRefreshPending())return;
 state.timer=setTimeout(updatePreview,300);
}
async function updatePreview(paint=null,manual=false){
 clearTimeout(state.timer);
 if(state.closing||!state.source||state.exporting||state.loading||state.painting||(!manual&&pixelRefreshPending()))return;
 const rev=state.rev;const sourceId=state.source.id;const settings=currentSettings();
 const applyDraft=manual&&pixelRefreshPending();
 const editing=!!paint||applyDraft;
 try{validateSettings(settings)}catch(e){showMessage('exportStatus',e);busy(false);syncControls();return}
 if(state.rows.length<1)return;
 if(editing){state.painting=true;syncControls()}
 busy(true,paint?'recoloring':'creatingRegions');showMessage('exportStatus','preparingPreview');
 try{
  const previous=state.preview?.settings;
  const shapeChanged=previous && outlineKey(settings)!==outlineKey(previous);
  // Region and pixel edits refer to exact palette colours. Keep their mapping while reshaping.
  const rows=shapeChanged&&!state.edits.length&&!pixelDraft.length?
   await cropPalette(state.source.crop,settings):state.rows;
  if(state.closing||rev!==state.rev||sourceId!==state.source?.id)return;
  const request={sourceId,crop:state.source.crop,sourcePalette:sourceColours(rows),targetPalette:rows.map(r=>r.target),settings,names:filamentNames(rows)};
  const edits=editsForPreview();
  if(edits.length||paint)request.regionEdits=edits;
  if(paint)request.paint=paint;
  const result=await api('preview',request);
  if(state.closing||sourceId!==state.source?.id)return;
  if(rev!==state.rev)return;
  if(paint)state.edits=result.stats.recolor.edits;
  if(rows!==state.rows){
   state.rows=rows;state.backColor=settings.backColor;state.frameColor=settings.frameColor;state.offsetColor=settings.offsetColor;
   paletteRows();
  }
  if(applyDraft){state.edits=result.stats.recolor?.edits||[];clearPixelDraft()}
  resetSelection();state.preview=result;state.dirty=false;state.verified=false;showImage();renderStats(result);
  showMessage('exportStatus','previewValidated');
  if(paint&&!result.stats.recolor.changed)toast(paint.mode==='merge'?'sameFilamentSelection':'sameFilament');
  return true;
 }catch(e){if(!state.closing&&rev===state.rev){toast(e);showMessage('exportStatus',e)}}
 finally{
  if(editing)state.painting=false;
  if(rev===state.rev||(applyDraft&&pixelRefreshPending())){busy(false);syncControls()}
  else if(editing&&state.source&&state.dirty)markDirty();
 }
}
function filamentNames(rows=state.rows){
 const names={};
 for(const row of rows){
  const color=cs(row.target);
  if(!names[color])names[color]=rowName(row)||color;
 }
 return names;
}
function renderStats(p){
 const s=p.settings,stats=p.stats;
 const actualSize=masks.dimensions(s,stats);
 $('metricSize').textContent=sizeText(actualSize);
 $('outlineSize').textContent=stats.outline?t('outlineSize',sizeText(actualSize)):'';
 settingsPanel.update();
 $('metricColors').textContent=plural('materialCount',stats.materials.length);$('metricVolume').textContent=num(stats.totalVolume/1000)+' cm³';
 const grid=stats.grid.map(num).join(' × ');
 $('metricGrid').textContent=grid+' px';
 $('previewInfo').textContent=t('previewInfo',grid,Math.max(...stats.pitch),stats.correctedCorners);
 const root=$('materialList');root.hidden=false;root.replaceChildren();
 for(const v of stats.materials){
  const chip=document.createElement('div');chip.className='material-chip';const sw=document.createElement('i');sw.className='chip-color';sw.style.background=v.color;
  const span=document.createElement('span');span.textContent=(rowName(state.rows.find(r=>cs(r.target)===v.color))||v.color)+' · '+materialRoles(v.color,p).map(key=>t(key)).join(' + ')+' · '+num(v.volume/1000)+' cm³';chip.append(sw,span);root.append(chip);
 }
 for(const color of uniqueTargets()){
  if(stats.materials.some(v=>v.color===color))continue;
  const chip=document.createElement('div'),sw=document.createElement('i');
  chip.className='material-chip';sw.className='chip-color';sw.style.background=color;
  chip.append(sw,(rowName(state.rows.find(r=>r.target===color))||color)+' · '+t('colourUnused'));
  root.append(chip);
 }
 const warns=[];
 if(stats.recolor?.skipped)warns.push(t('skippedEdits',stats.recolor.skipped));
 const limit=Number(state.activeCount);
 const budget=$('filamentBudget');
 budget.hidden=!limit;
 if(limit)budget.textContent=t('filamentBudget',stats.materials.length,limit);
 const frame=$('frameFootprint');
 frame.hidden=!stats.frame;
 if(stats.frame)frame.textContent=t('frameFootprint',...stats.frame.width);
 if(limit&&stats.materials.length>limit){
  const backing=stats.materials.some(material=>material.backingOnly);
  warns.push(t(backing?'filamentBackingLimit':'filamentLimit',stats.materials.length,limit));
 }
 const dimensions=[s.width,s.height];
 // Automatic pitch rounds each dimension to a whole number of cells.
 const finerThanNozzle=stats.pitch.some((pitch,axis)=>pitch<s.nozzle&&
  (!s.autoPitch||stats.grid[axis]>dimensions[axis]/s.nozzle+0.5+1e-9));
 if(finerThanNozzle)warns.push(t('fineLines'));
 if(s.width>=300||s.height>=300)warns.push(t('purgeTower'));
 $('warning').textContent=warns.join(' ');$('warning').hidden=!warns.length;
}
function activeImage(){
 return state.source.crop||state.source;
}
function modelSize(image,longSide){
 const scale=longSide/Math.max(image.width,image.height);
 return {width:Math.max(1,image.width*scale).toFixed(2),height:Math.max(1,image.height*scale).toFixed(2)};
}
function choosePaletteColor(colors,current){
 if(colors.includes(current))return current;
 const channels=[1,3,5].map(i=>parseInt(current.slice(i,i+2),16));
 const distance=color=>channels.reduce((sum,value,i)=>sum+(value-parseInt(color.slice(2*i+1,2*i+3),16))**2,0);
 return colors.reduce((best,color)=>distance(color)<distance(best)?color:best);
}
function sourceColours(rows){return rows.map(r=>r.manual?null:r.source)}
function activateRow(row){
 if(!row.manual)return row;
 const {manual,...active}=row;
 return {...active,source:row.target};
}
function paletteRowsFor(colors,locked,count){
 const available=colors.map(cs).filter(color=>!locked.some(row=>row.source===color||row.target===color));
 return [...locked,...available.slice(0,count-locked.length).map((color,index)=>({
  source:color,target:color,label:labelByColor[color]||'colorName',number:locked.length+index+1
 }))];
}
function outlineKey(settings){
 if(settings.outlineType==='alpha')return masks.key(settings);
 if(settings.outlineType==='rectangle')return '';
 const radii=settings.cornerRadii;
 if(!radii?.some(Boolean))return '';
 return JSON.stringify([settings.width,settings.height,settings.frameWidth,...radii]);
}
async function cropPalette(crop,settings){
 // Automatic detection may only replace generated colours, never user assignments.
 if(!state.autoPalette||state.filamentBaseline||state.rows.some(r=>r.filament))return state.rows;
 const count=state.activeCount==='auto'?null:Number(state.activeCount);
 // Crops and outline changes must never consume the pending controls.
 const mode=appliedDetectionMode;
 const keep=state.rows.filter(row=>row.locked||
  (state.backPinned&&row.target===settings.backColor)||
  (settings.frameWidth>0&&row.target===settings.frameColor)||
  (settings.outlineType==='alpha'&&settings.outlineOffset>0&&row.target===settings.offsetColor));
 const constrained=keep.some(row=>row.locked&&!row.manual);
 const fixedRows=constrained?keep.map(row=>({source:row.manual?null:row.source,target:row.target})):[];
 // Geometry-only rows reserve a slot but cannot attract artwork pixels.
 // If an older project exceeds its count, retain its palette instead of dropping protected rows.
 if(constrained&&(keep.length>(count??9)||keep.every(row=>row.manual)&&keep.length===(count??9)))return state.rows;
 const {palette}=await api('palette',{sourceId:state.source.id,crop,count,mode,detectionOptions:appliedDetectionOptions,shape:settings,fixedRows});
 const rows=paletteRowsFor(palette,keep,count??Math.min(9,palette.length+(constrained?0:keep.length)));
 const colors=rows.map(row=>row.target);
 for(const key of Object.keys(paletteColorFields))settings[key]=choosePaletteColor(colors,settings[key]);
 return rows;
}
async function applyCrop(crop){
 const source=state.source;
 const settings=currentSettings();
 const size=modelSize(crop||source,Math.max(settings.width,settings.height));
 Object.assign(settings,corners.settings(Number(size.width),Number(size.height)));
 settings.width=Number(size.width);settings.height=Number(size.height);
 validateSettings(settings);
 state.loading=true;syncControls();
 try{
  if(settings.outlineType==='alpha'){
   const {hasAlpha}=await api('outline',{sourceId:source.id,crop});
   if(!hasAlpha)settings.outlineType='rectangle';
  }
  const rows=await cropPalette(crop,settings);
  const preview=await api('preview',{sourceId:source.id,crop,includeOriginal:!!crop,settings,
   sourcePalette:sourceColours(rows),targetPalette:rows.map(r=>r.target),names:filamentNames(rows)});
  if(state.closing||state.source!==source)return;
  // Commit only a fully converted selection. Failed attempts leave the current project usable.
  clearTimeout(state.timer);state.rev++;
  resetSelection();clearPixelDraft();
  source.crop=crop;
  masks.restore(settings,preview.hasAlpha);
  source.croppedOriginal=preview.original;
  delete preview.original;
  state.rows=rows;state.edits=[];
  if(state.filamentBaseline)state.filamentBaseline.edits=[];
  state.backColor=settings.backColor;state.frameColor=settings.frameColor;state.offsetColor=settings.offsetColor;
  $('width').value=size.width;$('height').value=size.height;corners.restore(settings);
  state.preview=preview;state.mode='processed';state.zoom=1;state.dirty=false;state.verified=false;
  renderFileMeta();paletteRows();showImage();renderStats(preview);
  showMessage('exportStatus','previewValidated');
 }finally{
  state.loading=false;syncControls();
 }
}
corners.setup();masks.setup();
setupCrop(applyCrop);
setupReleases();
function sourceName(){
 if(!state.source.demo)return state.source.name;
 return t(state.source.name==='Color2Mesh_portrait.png'?'samplePortrait':'sampleFile');
}
function renderFileMeta(){
 if(!state.source)return;
 $('fileMeta').textContent=sourceName()+' · '+num(activeImage().width)+' × '+num(activeImage().height)+' px';
 $('fileMeta').title=sourceName();
}
function restoreProject({source,project,preview}){
 const {settings,palette,view,edits}=project;
 clearTimeout(state.timer);state.rev++;
 resetSelection();clearPixelDraft();
 state.source={...source,demo:view.demo,crop:project.crop||null,croppedOriginal:preview.original};
 delete preview.original;
 state.autoPalette=!palette.some(row=>row.manual)&&(view.autoPalette??false);state.backPinned=view.backPinned??false;
 state.rows=palette;state.edits=edits;
 state.paletteDistance=settings.paletteDistance;state.filamentBaseline=project.filamentBaseline||null;
 const filamentView=project.filamentView;
 $('detectionMode').value=view.detectionMode||'balanced';
 appliedDetectionMode=view.appliedDetectionMode||$('detectionMode').value;
 appliedDetectionOptions={...defaultVividOptions,...view.appliedDetectionOptions};
 showVividOptions({...defaultVividOptions,...view.detectionOptions});
 filamentUI.setMode(filamentView?.mode||'auto');
 $('preserveRegions').checked=view.preserveRegions??true;
 state.preview=preview;state.mode=view.mode;state.zoom=view.zoom;state.verified=false;state.dirty=false;
 for(const key of numericSettings)setNumericValue(key,settings[key]??0);
 restoreFlips(settings);
 corners.restore(settings);masks.restore(settings,preview.hasAlpha);
 state.frameColor=preview.settings.frameColor;
 $('lockAspect').checked=view.lockAspect;$('autoIsland').checked=view.autoIsland;$('smooth').checked=!!settings.smooth;
 $('autoPitch').checked=!!settings.autoPitch;$('style').value=settings.style||'original';syncPitch();
 state.backColor=settings.backColor;$('orientation').value=settings.orientation;
 setColorCount(view.appliedCount??view.count);$('count').value=view.count;setAppliedPreset(view.preset);
 for(const key of ['detailPreset','paintMode'])$(key).value=view[key];
 $('paintControls').hidden=!view.paintOpen;$('paintToggle').setAttribute('aria-expanded',String(view.paintOpen));
 renderFileMeta();paletteRows();showImage();renderStats(preview);
 filamentUI.restoreSet(filamentView?.setId||'');
 if([...$('paintTarget').options].some(option=>option.value===view.paintTarget))$('paintTarget').value=view.paintTarget;
 syncPaintSwatches();
 const newBacking=state.backColor!==settings.backColor;
 showMessage('exportStatus','previewValidated');
 if(newBacking){state.dirty=true;toast('projectBackingChanged',state.backColor)}
 else toast('projectOpened');
}
async function loadSource(request,demo=false,project=false){
 if(state.closing||state.loading||state.exporting||state.painting)return;state.loading=true;state.rev++;clearTimeout(state.timer);
 busy(true,!token&&!browserWorker?'browserStarting':project?'openingProject':'loadingImage');syncControls();
 let failed=false;
 try{
  const result=await request();
  if(state.closing)return;
  if(project){restoreProject(result);return}
  const mode=$('detectionMode').value;
  const size=modelSize(result,Number($('width').defaultValue));
  const shape={...currentSettings(),width:Number(size.width),height:Number(size.height),
   ...corners.settings(Number(size.width),Number(size.height))};
  if(demo&&result.hasAlpha)shape.outlineType='alpha';
  else if(shape.outlineType==='alpha'&&!result.hasAlpha)shape.outlineType='rectangle';
  const {palette}=shape.outlineType==='alpha'||shape.outlineType==='rounded'&&shape.cornerRadii.some(Boolean)||(mode!=='balanced'&&$('filamentMode').value==='auto')?
   await api('palette',{sourceId:result.id,mode,detectionOptions:appliedDetectionOptions,shape}):result;
  if(state.closing)return;
  resetSelection();clearPixelDraft();
  state.backPinned=false;
  restoreFlips();
  appliedDetectionMode=$('filamentMode').value==='auto'?mode:'balanced';
  state.source={...result,demo,crop:null};state.preview=null;state.verified=false;state.mode='processed';state.zoom=1;state.edits=[];
  $('paintControls').hidden=true;$('paintToggle').setAttribute('aria-expanded','false');
  $('paintMode').value='region';
  renderFileMeta();setColorCount('auto');setAppliedPreset('');
  $('width').value=size.width;$('height').value=size.height;
  corners.restore(shape);masks.restore(shape,result.hasAlpha);rowsFromPalette(palette);showImage();$('metricColors').textContent='—';$('metricVolume').textContent='—';$('metricGrid').textContent='—';$('materialList').hidden=true;
  $('frameFootprint').hidden=true;$('filamentBudget').hidden=true;
  state.loading=false;markDirty();return;
 }catch(e){failed=true;toast(e)}
 finally{
  state.loading=false;busy(false);syncControls();
  if(failed&&state.dirty&&state.source)markDirty();
  else if(project&&state.dirty&&state.source)updatePreview();
 }
}
function uploadFile(file){if(!file)return;loadSource(()=>api('upload',file,false,{'X-Filename':encodeURIComponent(file.name)}))}
function openProjectFile(file){if(file)loadSource(()=>api('open-project',file),false,true)}
$('upload').onclick=$('emptyUpload').onclick=()=>$('fileInput').click();
$('fileInput').onchange=()=>{uploadFile($('fileInput').files[0]);$('fileInput').value=''};
$('openProject').onclick=()=>$('projectInput').click();
$('projectInput').onchange=()=>{openProjectFile($('projectInput').files[0]);$('projectInput').value=''};
$('sample').onclick=()=>loadSource(()=>api('demo',{}),true);
const drop=$('dropArea');
for(const e of ['dragenter','dragover'])drop.addEventListener(e,ev=>{ev.preventDefault();drop.classList.add('drag')});
for(const e of ['dragleave','drop'])drop.addEventListener(e,ev=>{ev.preventDefault();drop.classList.remove('drag')});
drop.addEventListener('drop',ev=>{
 const file=ev.dataTransfer.files[0];
 if(file?.name.toLowerCase().endsWith('.c2m'))openProjectFile(file);else uploadFile(file);
});
function dimensionsChanged(id){
 if($('lockAspect').checked&&state.source){
  let x=Number($(id).value);if(x>0){
   if(id==='width')$('height').value=(x*activeImage().height/activeImage().width).toFixed(2);
   else $('width').value=(x*activeImage().width/activeImage().height).toFixed(2)
  }
 }
 markDirty();
}
$('width').oninput=()=>dimensionsChanged('width');$('height').oninput=()=>dimensionsChanged('height');$('lockAspect').onchange=()=>{if($('lockAspect').checked)dimensionsChanged('width')};
$('thickness').oninput=()=>{if(Number($('depth').value)>Number($('thickness').value))$('depth').value=$('thickness').value;markDirty()};
for(const id of ['depth','orientation','smooth','style','frameWidth'])$(id).addEventListener('change',markDirty);
function setNumericValue(key,value){
 const field=$(key);
 if(field instanceof HTMLSelectElement){
  for(const option of field.querySelectorAll('[data-extra-option]'))option.remove();
  if(![...field.options].some(option=>Number(option.value)===value)){
   const option=new Option(num(value),value);
   option.dataset.extraOption='';
   field.add(option);
  }
 }
 field.value=value;
}
function syncPitch(){
 const automatic=$('autoPitch').checked;
 $('pitch').disabled=automatic;
 if(automatic)setNumericValue('pitch',Number($('nozzle').value));
}
$('autoPitch').onchange=()=>{$('detailPreset').value='';syncPitch();markDirty()};
const detailPresets={fine:['0.25','0.1'],balanced:['0.3','0.5'],simple:['0.6','1.5']};
$('detailPreset').onchange=()=>{
 const detail=detailPresets[$('detailPreset').value];
 if(!detail)return;
 [$('pitch').value,$('minArea').value]=detail;
 $('autoIsland').checked=false;$('autoPitch').checked=false;syncPitch();
 markDirty();
};
$('pitch').onchange=()=>{$('detailPreset').value='';markDirty()};
function syncIsland(){
 if(!$('autoIsland').checked)return;
 $('minArea').value=(3*Number($('nozzle').value)**2).toFixed(2);
 $('detailPreset').value='';
}
$('nozzle').onchange=()=>{syncPitch();syncIsland();markDirty()};
$('autoIsland').onchange=()=>{syncIsland();markDirty()};
$('minArea').oninput=()=>{$('autoIsland').checked=false;$('detailPreset').value='';markDirty()};
for(const [key,id] of Object.entries(paletteColorFields))$(id).onchange=()=>{
 if(key==='backColor')state.backPinned=true;
 state[key]=$(id).value;markDirty();
};
$('refresh').onclick=$('refreshPixels').onclick=()=>{resetSelection();state.rev++;state.dirty=true;syncControls();updatePreview(null,true)};
function downloadBlob(blob,filename){const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000)}
function sourceStem(){return sourceName().replace(/\.[^.]+$/,'').replace(/[<>:"/\\|?*]/g,'_')||'Color2Mesh'}
function exportName(ext,settings){return sourceStem()+'_Color2Mesh_'+num(settings.width)+'x'+num(settings.height)+'x'+num(settings.thickness)+'.'+ext}
const slicerDialog=$('slicerDialog');
const importUrl=$('easyprintForm').action;
const maxImportBytes=100_000_000;
let slicerRequest, slicerExpiry, slicerFile;
function resetSlicer(){
 clearTimeout(slicerExpiry);
 slicerFile=null;
 // Closing the app can remove the dialog before its queued close event runs.
 if(!slicerDialog.isConnected)return;
 $('easyprintFile').value='';
 $('easyprintForm').hidden=$('slicerFallback').hidden=true;
 $('slicerLinks').hidden=true;
 $('easyprint').removeAttribute('href');
 $('prusaslicer').removeAttribute('href');
 $('send3mf').hidden=false;
}
function syncSlicerConnection(){
 if(!slicerDialog.open||slicerRequest||!$('slicerLinks').hidden)return;
 const offline=navigator.onLine===false;
 $('send3mf').disabled=offline;
 if(offline)$('easyprintForm').hidden=true;
 if(offline)showMessage('slicerStatus','slicerOffline');
 else if(!slicerFile)showMessage('slicerStatus','slicerChoose');
 else if(liveMessages.get('slicerStatus')?.[0]==='slicerOffline')showMessage('slicerStatus','slicerError');
}
window.addEventListener('offline',syncSlicerConnection);
window.addEventListener('online',syncSlicerConnection);
$('slicer').onclick=()=>{
 resetSlicer();
 slicerDialog.showModal();
 syncSlicerConnection();
};
slicerDialog.onclose=()=>{
 if(slicerDialog.open)return;
 slicerRequest?.abort();
 resetSlicer();
};
$('send3mf').onclick=()=>save('3mf',true);
$('slicerDownload').onclick=()=>{
 if(slicerFile)downloadBlob(slicerFile,slicerFile.name);
};

function offerSlicerFallback(error){
 $('slicerFallback').hidden=false;
 // A normal form opens Printables in a new tab without requiring a readable CORS response.
 // The user explicitly chooses whether to send the same model again.
 if(error.messageKey==='slicerLimit'||!navigator.onLine)return;
 try{
  const transfer=new DataTransfer();
  transfer.items.add(slicerFile);
  $('easyprintFile').files=transfer.files;
  $('easyprintForm').hidden=!$('easyprintFile').files.length;
 }catch{
  // Browsers without writable FileList support can still download the generated model.
 }
}

function slicerUrls(data){
 const web=new URL(data.easyprint_url);
 const desktop=new URL(data.prusaslicer_url);
 const file=new URL(data.file_url);
 // Printables can put the uploaded filename inside a per-transfer directory.
 if(file.origin!=='https://slicer.printables.com'||!/^\/import\/temp\/(?:[\w-]+\/)?[\w.-]+\.3mf$/i.test(file.pathname)||
    web.origin!=='https://www.printables.com'||web.pathname!=='/slice'||web.searchParams.get('file_url')!==file.href||
    desktop.protocol!=='prusaslicer:'||desktop.host!=='open'||desktop.searchParams.get('file')!==file.href){
  return null;
 }
 return {web,desktop};
}
async function sendToPrintables(file,request){
 if(file.size>maxImportBytes)throw uiError('slicerLimit');
 const {signal}=request;
 showMessage('slicerStatus','slicerSending');
 const form=new FormData($('easyprintForm'));
 form.set('file',file);
 const timer=setTimeout(()=>request.abort(),120000);
 try{
  const response=await fetch(importUrl,{method:'POST',body:form,headers:{Accept:'application/json'},
   credentials:'omit',referrerPolicy:'no-referrer',redirect:'error',signal});
  if(response.status===413)throw uiError('slicerLimit');
  if(!response.ok)throw responseError({error:response.statusText,messageKey:'slicerHttpError',messageArgs:[response.status]});
  const urls=await response.json().then(slicerUrls).catch(()=>null);
  if(signal.aborted)return;
  if(!urls)throw uiError('slicerInvalidLink');
  $('easyprint').href=urls.web.href;
  $('prusaslicer').href=urls.desktop.href;
  $('slicerLinks').hidden=false;
  showMessage('slicerStatus','slicerReady');
  $('easyprint').focus();
  slicerExpiry=setTimeout(()=>{
   resetSlicer();
   showMessage('slicerStatus','slicerExpired');
  },30*60*1000);
 }catch(error){
  if(signal.aborted)throw uiError('slicerTimeout');
  throw error;
 }finally{clearTimeout(timer)}
}
async function save(format,send=false){
 if(state.closing||!state.preview||state.dirty||state.exporting||state.painting||state.detecting||state.loading)return;
 const project=format==='c2m';
 if(!project&&pixelRefreshPending())return;
 if(send&&(!slicerDialog.open||format!=='3mf'))return;
 if(send){
  resetSlicer();
  slicerRequest=new AbortController();
  $('send3mf').hidden=true;
  showMessage('slicerStatus','buildingMesh');
 }
 const filename=project?sourceStem()+'.c2m':exportName(format,masks.dimensions(state.preview.settings,state.preview.stats));
 $('send3mf').disabled=true;
 state.exporting=true;syncControls();busy(true,project?'savingProject':format==='3mf'?'buildingMesh':'savingPreview');
 try{
  const result=project
   ? await api('save-project',{sourceId:state.source.id,project:projectState()},true)
   : await api('export',{previewId:state.preview.id,format,names:filamentNames(),forSlicer:send},true);
  if(state.closing)return;
  if(format==='3mf'){state.verified=true;showMessage('exportStatus','exportDone',Number(result.materials),Number(result.triangles))}
  if(send){
   if(slicerDialog.open&&!slicerRequest.signal.aborted){
    slicerFile=new File([result.blob],'Color2Mesh.3mf',{type:result.blob.type});
    await sendToPrintables(slicerFile,slicerRequest);
   }
   return;
  }
  downloadBlob(result.blob,filename);
  toast(project?'projectSaved':format==='3mf'?'exportDownloaded':'pngDownloaded');
 }catch(e){
  if(send){
   if(slicerDialog.open){
    if(slicerFile)offerSlicerFallback(e);
    $('send3mf').hidden=false;
    showMessage('slicerStatus',e.messageKey?e:'slicerError');
   }
  }else if(!state.closing){toast(e);showMessage('exportStatus',e)}
 }
 finally{
  if(send)slicerRequest=null;
  state.exporting=false;
  if(!state.closing){
   $('send3mf').disabled=false;
   if(send&&navigator.onLine===false)syncSlicerConnection();
   busy(false);syncControls();
   if(state.dirty)markDirty();
  }
 }
}
function projectState(){
 const preset=state.appliedPreset||'';
 const count=$('count').value;
 return {crop:state.source.crop,settings:state.preview.settings,palette:state.rows,edits:editsForPreview(),
 filamentBaseline:state.filamentBaseline,filamentView:{mode:$('filamentMode').value,setId:$('filamentSet').value,limit:Number(count)||9},view:{
  demo:state.source.demo,autoPalette:state.autoPalette,backPinned:state.backPinned,mode:state.mode,zoom:state.zoom,lockAspect:$('lockAspect').checked,
  autoIsland:$('autoIsland').checked,count,appliedCount:state.activeCount||'auto',detectionMode:$('detectionMode').value,preserveRegions:$('preserveRegions').checked,
  detectionOptions:vividOptions(),appliedDetectionMode,appliedDetectionOptions,
  preset:preset.startsWith('custom:')?'':preset,
  detailPreset:$('detailPreset').value,paintOpen:!$('paintControls').hidden,
  paintMode:$('paintMode').value,paintTarget:$('paintTarget').value
 }};
}
$('export').onclick=()=>save('3mf');$('downloadPng').onclick=()=>save('png');
// iPadOS can identify itself as desktop Safari, but has no PrusaSlicer handler.
const mobileSlicer=/Android|iPhone|iPad|iPod/i.test(navigator.userAgent)||
 (/Macintosh/.test(navigator.userAgent)&&navigator.maxTouchPoints>1);
if(mobileSlicer){
 $('slicer').querySelector('span').textContent='EasyPrint';
 $('prusaslicer').hidden=$('slicerHint').hidden=true;
}
$('saveProject').onclick=()=>save('c2m');
$('quit').onclick=async()=>{
 if(state.closing||!confirm(t('confirmQuit')))return;
 state.closing=true;
 try{await api('shutdown',{})}
 catch(error){state.closing=false;toast(error);return}
 clearTimeout(state.timer);
 clearTimeout(toast.timer);
 state.rev++;
 state.source=null;
 previewResizeObserver.disconnect();
 document.body.replaceChildren(Object.assign(document.createElement('div'),{textContent:t('closed')}));
 document.body.style.padding='30px';
};
function setLanguage(value){
 language=value==='cs'?'cs':'en';
 document.documentElement.lang=language;
 $('language').value=language;
 const locale=language==='en'?'en-GB':'cs-CZ';
 numberFormat=new Intl.NumberFormat(locale,{maximumFractionDigits:2});
 pluralRules=new Intl.PluralRules(locale);
 for(const element of document.querySelectorAll('[data-i18n]'))element.textContent=t(element.dataset.i18n);
 for(const attribute of ['title','alt','aria-label']){
  for(const element of document.querySelectorAll(`[data-i18n-${attribute}]`)){
   element.setAttribute(attribute,t(element.getAttribute('data-i18n-'+attribute)));
  }
 }
 for(const option of $('count').options)if(option.value!=='auto')option.textContent=plural('colors',Number(option.value));
 for(const option of $('nozzle').options)option.textContent=num(Number(option.value));
 const pitchFormat=new Intl.NumberFormat(locale,{minimumFractionDigits:2,maximumFractionDigits:3});
 for(const option of $('pitch').options)option.textContent=pitchFormat.format(Number(option.value));
 if(state.preview)renderStats(state.preview);
 renderFileMeta();
 paletteRows();
 syncControls();
 fitImage();
 for(const [id,[key,args]] of liveMessages)renderMessage(id,key,args);
 filamentUI.refreshLanguage();
 if(offlineReady)refreshUpdateNotice();
 settingsPanel.syncPanel();
 settingsPanel.update();
}
$('language').onchange=event=>{
 setLanguage(event.target.value);
 storeSet('c2m-language',language);
};
syncIsland();
setLanguage(storeGet('c2m-language','en'));
renderDetectionHelp();
filamentUI.start();
