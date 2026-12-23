"use strict";

const cacheName = 'color2mesh-1.10.0';
const runtime = 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/';
const base = self.registration.scope;
const cachePrefix = 'color2mesh-' + base + '-';
const versionedCache = cachePrefix + cacheName;
const appFiles = [
 './', 'index.html', 'web/style.css', 'web/i18n.js', 'web/client.js', 'web/filament-catalog.js',
 'web/filament-ui.js', 'web/data/filaments.json', 'web/data/OFDB-LICENSE.txt', 'web/browser-worker.js',
 'web/browser-api.py', 'conversion.py', 'palette.py', 'geometry.py', 'messages.py', 'project.py',
 'color_distance.py', 'filaments.py'
];
const appUrls = new Set(appFiles.map(file => new URL(file, base).href));

self.addEventListener('install', event => {
 event.waitUntil(caches.open(versionedCache).then(cache => cache.addAll(appFiles.map(file =>
  new Request(new URL(file, base), {cache:'reload'})
 ))));
});

self.addEventListener('activate', event => {
 event.waitUntil((async () => {
  const keys = await caches.keys();
  await Promise.all(keys.filter(key => key.startsWith(cachePrefix) && key !== versionedCache)
   .map(key => caches.delete(key)));
  await self.clients.claim();
 })());
});

self.addEventListener('fetch', event => {
 const {request} = event;
 const url = new URL(request.url);
 if (request.method !== 'GET' || (!appUrls.has(url.origin + url.pathname) && !url.href.startsWith(runtime))) return;
 const lookup = (async () => {
  const cache = await caches.open(versionedCache);
  const cached = await cache.match(request, {ignoreSearch:true});
  if (cached) return {response:cached};
  const response = await fetch(request);
  const stored = response.ok ? cache.put(request, response.clone()).catch(() => {}) : undefined;
  return {response, stored};
 })();
 event.respondWith(lookup.then(result => result.response));
 event.waitUntil(lookup.then(result => result.stored).catch(() => {}));
});
