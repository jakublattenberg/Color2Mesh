"use strict";

const cacheName = 'color2mesh-1.22.6';
const runtime = 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/';
const base = self.registration.scope;
const cachePrefix = 'color2mesh-' + base + '-';
const versionedCache = cachePrefix + cacheName;
const appFiles = [
 'footprint.py', 'masks.py', 'web/masks.js', 'web/corners.js', 'web/crop.js', 'web/releases.js',
 './', 'index.html', 'web/style.css', 'web/i18n.js', 'web/workspace.js', 'web/client.js', 'web/filament-catalog.js',
 'web/filament-ui.js', 'web/color2mesh-logo.png', 'web/sample-mountains.jpeg',
 'web/data/filaments.json', 'web/data/OFDB-LICENSE.txt', 'web/data/LUCIDE-LICENSE.txt', 'web/browser-worker.js',
 'web/browser-api.py', 'conversion.py', 'palette.py', 'geometry.py', 'messages.py', 'project.py',
 'color_distance.py', 'filaments.py',
 'web/vendor/pillow-13.0.0-cp314-cp314-pyemscripten_2026_0_wasm32.whl'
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
 const isAppAsset = appUrls.has(url.origin + url.pathname);
 if (request.method !== 'GET' || (!isAppAsset && !url.href.startsWith(runtime))) return;
 const lookup = (async () => {
  const cache = await caches.open(versionedCache);
  const cached = await cache.match(request, {ignoreSearch:isAppAsset});
  if (cached) return {response:cached};
  const response = await fetch(request);
  const stored = response.ok ? cache.put(request, response.clone()).catch(() => {}) : undefined;
  return {response, stored};
 })();
 event.respondWith(lookup.then(result => result.response));
 event.waitUntil(lookup.then(result => result.stored).catch(() => {}));
});
