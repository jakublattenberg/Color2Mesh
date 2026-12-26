const runtimeUrl = 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs';
const pillowWheel = new URL('vendor/pillow-13.0.0-cp314-cp314-pyemscripten_2026_0_wasm32.whl', import.meta.url).href;
const uploadPath = '/tmp/color2mesh-upload';
const downloadPath = '/tmp/color2mesh-download';
let runtime;
let queue = Promise.resolve();

async function initialize() {
 const {loadPyodide} = await import(runtimeUrl);
 const pyodide = await loadPyodide();
 await pyodide.loadPackage(['numpy', 'scipy', pillowWheel, 'shapely']);
 const modules = ['../conversion.py', '../footprint.py', '../masks.py', '../palette.py', '../geometry.py', '../messages.py', '../project.py',
                  '../filaments.py', '../color_distance.py', 'browser-api.py'];
 pyodide.FS.mkdir('/color2mesh');
 pyodide.FS.mkdir('/color2mesh/web');
 const assets = modules.map(path => [path, path.split('/').pop()]);
 assets.push(['sample-mountains.jpeg', 'web/sample-mountains.jpeg']);
 await Promise.all(assets.map(async ([path, name]) => {
  const response = await fetch(new URL(path, import.meta.url));
  if (!response.ok) throw Error('Could not load '+name);
  pyodide.FS.writeFile('/color2mesh/'+name, new Uint8Array(await response.arrayBuffer()));
 }));
 pyodide.runPython(`
import sys
from pathlib import Path
sys.path.insert(0, "/color2mesh")
from shapely import constrained_delaunay_triangles
exec(Path("/color2mesh/browser-api.py").read_text(encoding="utf-8"))
`);
 return {
  fs: pyodide.FS,
  convert: pyodide.globals.get('handle_request'),
  maxUpload: pyodide.globals.get('MAX_UPLOAD'),
  maxProjectUpload: pyodide.globals.get('MAX_PROJECT_UPLOAD')
 };
}

async function handle({id, operation, body, filename}) {
 try {
  runtime ??= initialize().catch(error => {
   runtime = null;
   throw Object.assign(error, {messageKey:'browserStartError'});
  });
  const {fs, convert, maxUpload, maxProjectUpload} = await runtime;
  const project = operation === 'open-project';
  const binaryInput = operation === 'upload' || project;
  try {
   if (binaryInput) {
    if ((body instanceof Blob ? body.size : body.byteLength) > (project ? maxProjectUpload : maxUpload)) {
     self.postMessage({id, error:'Upload too large', messageKey:project?'projectTooLarge':'uploadTooLarge'});
     return;
    }
    const bytes = body instanceof Blob ? await body.arrayBuffer() : body;
    fs.writeFile(uploadPath, new Uint8Array(bytes));
   }
   const payload = binaryInput ? '{}' : JSON.stringify(body);
   const response = JSON.parse(convert(operation, payload, filename));
   if (response.contentType) {
    const bytes = fs.readFile(downloadPath);
    self.postMessage({id, ...response, bytes}, [bytes.buffer]);
   } else {
    self.postMessage({id, ...response});
   }
  } finally {
   for (const path of [uploadPath, downloadPath]) {
    if (fs.analyzePath(path).exists) fs.unlink(path);
   }
  }
 } catch (error) {
  self.postMessage({id, error: error.message, messageKey: error.messageKey || 'conversionError'});
 }
}

self.onmessage = ({data}) => {
 queue = queue.then(() => handle(data));
};
