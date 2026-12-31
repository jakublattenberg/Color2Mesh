"use strict";

// Only the static app calls setupOffline. The local server supplies an app token.
function refreshUpdateNotice(){
 const key=$('updateText').dataset.message;
 if(key)$('updateText').textContent=t(key);
}

async function setupOffline(){
 const sw=navigator.serviceWorker;
 const build=document.querySelector('.version').dataset.build;
 const initialController=sw.controller;
 const notice=$('updateNotice'),apply=$('applyUpdate'),later=$('laterUpdate');
 const reloadKey='c2m-reload:'+document.baseURI;
 const checkInterval=15*60*1000;
 let registration,checking,checkedAt=0,available=false,deferred=false,applying=false;
 let changed=false,choosing=false,approvedRevision=null;
 let lastReconnect=0;
 const busy=()=>state.loading||state.painting||state.exporting||state.detecting||
  selecting||pendingRequests.size||!$('busyOverlay').hidden;
 const hasWork=()=>!!state.source||changed||choosing||pixelDraft.length||manualPixelRefresh||
  !!document.querySelector('dialog[open]');
 // Protect settings adjusted before opening the first image as well as file pickers.
 document.addEventListener('input',event=>{
  approvedRevision=null;
  if(event.target.closest('.settings-column,dialog'))changed=true;
 },true);
 for(const id of ['fileInput','projectInput']){
  $(id).addEventListener('click',()=>{choosing=true});
  for(const name of ['change','cancel'])$(id).addEventListener(name,()=>{choosing=false});
 }
 function show(key){
  $('updateText').dataset.message=key;
  refreshUpdateNotice();
  notice.hidden=false;
  apply.disabled=key==='updatingApp';
  later.disabled=apply.disabled;
 }
 function failed(){
  applying=false;
  approvedRevision=null;
  if(!deferred&&navigator.onLine)show('updateFailed');
 }
 function reload(){
  if(state.closing)return;
  // A stale navigation response must not trigger a reload loop.
  try{
   if(sessionStorage.getItem(reloadKey)===build){failed();return}
   sessionStorage.setItem(reloadKey,build);
  }catch{
   if(history.state?.c2mReload===build){failed();return}
   history.replaceState({...history.state,c2mReload:build},'');
  }
  location.reload();
 }
 function applyReady(manual=false){
  if(state.closing||applying||!available||(!manual&&(deferred||document.hidden)))return;
  if(busy()||hasWork()){
   if(!manual){show('updateAvailable');return}
   if(busy()){show('updateBusy');return}
   if(!confirm(t('updateConfirm')))return;
   approvedRevision=state.rev;
  }
  applying=true;
  show('updatingApp');
  if(registration?.waiting){
   // The worker is shared. Only this tab has consented to a reload.
   registration.waiting.postMessage('c2m:activate');
  }else reload();
 }
 function inspect(){
  if(registration?.waiting&&sw.controller){
   available=true;
   applyReady();
  }else sw.controller?.postMessage('c2m:version');
 }
 sw.addEventListener('message',event=>{
  if(event.source!==sw.controller||event.data?.type!=='c2m:version')return;
  if(event.data.build===build){
   try{sessionStorage.removeItem(reloadKey)}catch{}
   return;
  }
  available=true;
  // User consent belongs to this tab and only the work it had at confirmation.
  if(applying&&approvedRevision===state.rev&&!busy()&&!choosing){reload();return}
  applying=false;
  approvedRevision=null;
  applyReady();
 });
 sw.addEventListener('controllerchange',inspect);
 later.onclick=()=>{deferred=true;notice.hidden=true};
 apply.onclick=()=>{
  deferred=false;
  if(available)applyReady(true);
  else check(true);
 };
 function watch(worker){
  if(!worker)return;
  worker.addEventListener('statechange',()=>{
   if(worker.state==='installed'){
    // Later dismisses the offered build, not subsequent releases.
    deferred=false;
    inspect();
   }
   if(worker.state==='redundant'&&!registration.waiting&&sw.controller)failed();
  });
 }
 function check(force=false){
  if(!registration||checking||navigator.onLine===false)return;
  if(registration.waiting){inspect();return}
  if(!force&&Date.now()-checkedAt<checkInterval)return;
  checkedAt=Date.now();
  if(force)show('updatingApp');
  checking=registration.update().then(()=>{
   if(force&&!registration.installing&&!registration.waiting&&!available)notice.hidden=true;
   inspect();
  }).catch(failed).finally(()=>{checking=null});
 }
 function resume(){
  if(document.hidden)return;
  if(available)applyReady();
  else{inspect();check()}
 }
 try{
  // Register once. On later visits request a background check without holding
  // up processing in a tab already controlled by the app.
  const current=await sw.getRegistration();
  const script=new URL('offline.js',document.baseURI).href;
  const existing=current?.active?.scriptURL===script&&current.updateViaCache==='none';
  registration=existing?current:await sw.register(script,{updateViaCache:'none'});
  registration.addEventListener('updatefound',()=>watch(registration.installing));
  watch(registration.installing);
  document.addEventListener('visibilitychange',resume);
  window.addEventListener('pageshow',event=>{if(event.persisted)resume()});
  window.addEventListener('online',()=>{
   // A flaky link can emit several online events in a few seconds.
   const now=Date.now();
   if(now-lastReconnect>30000){checkedAt=0;lastReconnect=now}
   resume();
  });
  inspect();
  if(existing)check();
  else checkedAt=Date.now();
  if(!initialController&&!sw.controller){
   await Promise.race([
    new Promise(resolve=>sw.addEventListener('controllerchange',resolve,{once:true})),
    new Promise(resolve=>setTimeout(resolve,4000))
   ]);
  }
 }catch{
  // The app can still start from the network without offline storage.
 }
}
