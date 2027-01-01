"use strict";

const cacheName = 'color2mesh-1.28.0';
const runtime = 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/';
const base = self.registration.scope;
const cachePrefix = 'color2mesh-' + base + '-';
const versionedCache = cachePrefix + cacheName;
const appFiles = [
 'footprint.py', 'masks.py', 'web/masks.js', 'web/corners.js', 'web/crop.js', 'web/releases.js',
 'index.html', 'web/style.css', 'web/i18n.js', 'web/workspace.js', 'web/updates.js', 'web/client.js', 'web/filament-catalog.js',
 'web/filament-ui.js', 'web/color2mesh-logo.png', 'web/sample-mountains.jpeg',
 'web/data/filaments.json', 'web/data/OFDB-LICENSE.txt', 'web/data/LUCIDE-LICENSE.txt', 'web/browser-worker.js',
 'web/browser-api.py', 'conversion.py', 'palette.py', 'geometry.py', 'messages.py', 'project.py',
 'color_distance.py', 'filaments.py'
];
const wheel = new URL('web/vendor/pillow-13.0.0-cp314-cp314-pyemscripten_2026_0_wasm32.whl',base).href;

const appUrls = new Set(appFiles.map(file => new URL(file,base).href));
const indexUrl = new URL('index.html',base).href;
const workerUrl = new URL('web/browser-worker.js',base).href;
// Exact, versioned dependency URLs can be shared by different app builds.
const libraries = cachePrefix + 'libraries';
const routingKey = new URL('offline.js?active-build',base).href;
const isBuild = key => key.startsWith(cachePrefix) &&
 /^color2mesh-\d+\.\d+\.\d+$/.test(key.slice(cachePrefix.length));
let routing;
async function routes(){
 if (!routing) {
  const stored = await (await caches.open(libraries)).match(routingKey);
  routing = stored ? await stored.json() : {current:null,pins:{}};
 }
 return routing;
}

async function prepare(){
 const previous = await routes();
 const builds = (await caches.keys()).filter(isBuild);
 if (previous.current === versionedCache || Object.values(previous.pins).includes(versionedCache)) {
  throw Error('A changed worker needs a new build number');
 }
 // The pre-1.23 worker kept the runtime in its shell cache. Migrate just the
 // immutable URLs we still use, without touching unrelated caches on this host.
 const deps = await caches.open(libraries);
 const legacy = !previous.current && builds.find(key=>key!==versionedCache);
 if (legacy) {
  const old = await caches.open(legacy);
  for (const request of await old.keys()) {
   if ((request.url.startsWith(runtime) || request.url===wheel) && !await deps.match(request)) {
    const response = await old.match(request);
    if (response) await deps.put(request,response);
   }
  }
 }
 try {
  const shell = await caches.open(versionedCache);
  // Revalidate against the host. A failed request rejects the entire batch.
  const requests = [...appUrls].map(url=>new Request(url,{cache:'no-cache'}));
  await Promise.all([
   shell.addAll(requests),
   (async()=>{if(!await deps.match(wheel))await deps.add(new Request(wheel,{cache:'no-cache'}))})()
  ]);
  const html = await (await shell.match(indexUrl)).text();
  const python = await (await shell.match(new URL('conversion.py',base))).text();
  const build = cacheName.slice('color2mesh-'.length);
  if (!html.includes('data-build="'+build+'"') || !python.includes('VERSION = "'+build+'"')) {
   throw Error('Incomplete Color2Mesh deployment');
  }
 } catch (error) {
  await caches.delete(versionedCache);
  throw error;
 }
 // Legacy pages cannot send the activation message. They keep their open
 // documents until the next navigation, just like protected tabs below.
 if (!previous.current) await self.skipWaiting();
}
self.addEventListener('install',event=>event.waitUntil(prepare()));

async function activate(){
 const previous = await routes();
 const older = (await caches.keys()).filter(key=>isBuild(key)&&key!==versionedCache);
 const prior = previous.current || older.at(-1);
 const pinned = {};
 // A new controller is shared by all tabs. Pin the assets of existing pages
 // and their workers until those clients navigate away. Persist across SW sleep.
 if (prior) {
  const clients = await self.clients.matchAll({type:'all',includeUncontrolled:true});
  for (const client of clients) {
   if (client.url.startsWith(base)) pinned[client.id]=previous.pins[client.id]||prior;
  }
 }
 routing={current:versionedCache,pins:pinned};
 const deps=await caches.open(libraries);
 await deps.put(routingKey,new Response(JSON.stringify(routing)));
 await self.clients.claim();
 const retained=new Set(Object.values(pinned));
 await Promise.all(older.filter(key=>!retained.has(key)).map(key=>caches.delete(key)));
}
self.addEventListener('activate',event=>event.waitUntil(activate()));

// The last old tab may have reloaded after activation. Release only the
// builds pinned by this registration, once no window or worker needs them.
async function releaseClosedBuilds(){
 const current=await routes();
 const retained=new Set(Object.values(current.pins));
 if(current.current!==versionedCache||!retained.size)return;
 const clients=await self.clients.matchAll({type:'all',includeUncontrolled:true});
 if(clients.some(client=>current.pins[client.id]))return;
 current.pins={};
 const deps=await caches.open(libraries);
 await deps.put(routingKey,new Response(JSON.stringify(current)));
 await Promise.all([...retained].filter(key=>isBuild(key)&&key!==versionedCache).map(key=>caches.delete(key)));
}

self.addEventListener('message',event=>{
 if (event.data==='c2m:activate') event.waitUntil(self.skipWaiting());
 if (event.data==='c2m:version') {
  event.waitUntil(releaseClosedBuilds());
  event.source.postMessage({type:'c2m:version',build:cacheName.slice('color2mesh-'.length)});
 }
});

async function appResource(event,url){
 // A navigation always starts a complete, current build. Requests from an
 // already open document, including a lazily created worker, stay together.
 const {request,clientId,resultingClientId}=event;
 const current=await routes();
 const key=request.mode==='navigate'?versionedCache:current.pins[clientId]||versionedCache;
 if (url===workerUrl && resultingClientId && key!==versionedCache) {
  current.pins[resultingClientId]=key;
  await (await caches.open(libraries)).put(routingKey,new Response(JSON.stringify(current)));
 }
 const response=await (await caches.open(key)).match(url===base?indexUrl:url);
 // Never fill a hole in a pinned build with a file from a different release.
 return response||Response.error();
}
self.addEventListener('fetch',event=>{
 const {request}=event;
 if (request.method!=='GET')return;
 const url=new URL(request.url);
 const path=url.origin+url.pathname;
 if (path===base || appUrls.has(path)) {
  event.respondWith(appResource(event,path));
  return;
 }
 if (path!==wheel&&!url.href.startsWith(runtime))return;
 const lookup=(async()=>{
  const cache=await caches.open(libraries);
  const cached=await cache.match(request);
  if(cached)return {response:cached};
  const response=await fetch(request);
  const stored=response.ok?cache.put(request,response.clone()).catch(()=>{}):undefined;
  return {response,stored};
 })();
 event.respondWith(lookup.then(result=>result.response));
 event.waitUntil(lookup.then(result=>result.stored).catch(()=>{}));
});
