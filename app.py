"""Color2Mesh: private loopback-only browser application."""
from __future__ import annotations
import argparse, base64, json, os, re, secrets, sys, threading, traceback, uuid, webbrowser
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote,urlparse,quote
from PIL import Image,ImageDraw
from palette import load_image, original_preview, detect, process, png_bytes
from geometry import export_3mf

VERSION="1.2.0"
ROOT=Path(getattr(sys,"_MEIPASS",Path(__file__).parent))
TOKEN=secrets.token_urlsafe(32)
SOURCES=OrderedDict()
PREVIEWS=OrderedDict()
LOCK=threading.RLock()
MAX_UPLOAD=35*1024*1024
def b64(b):return base64.b64encode(b).decode('ascii')
def add(cache,key,value,maxsize):
    cache[key]=value
    while len(cache)>maxsize:cache.popitem(last=False)
def get(cache,key):
    if key not in cache:raise ValueError("Obrázek nebo náhled už není dostupný. Vytvořte nový náhled.")
    return cache[key]
def demo():
    # An original flat sample designed to exercise holes, thin lines and several colors.
    im=Image.new('RGB',(800,600),'#F3EEE2');d=ImageDraw.Draw(im)
    d.rounded_rectangle((36,36,764,564),radius=55,fill='#133B3B')
    d.ellipse((288,84,512,308),fill='#E3AE45');d.ellipse((328,124,472,268),fill='#133B3B')
    d.polygon([(76,506),(280,220),(442,506)],fill='#D8DED3')
    d.polygon([(292,506),(520,170),(724,506)],fill='#E66F59')
    d.polygon([(520,170),(465,252),(550,252)],fill='#F3EEE2')
    d.polygon([(76,506),(280,220),(236,344),(309,329),(442,506)],fill='#D8DED3')
    d.line([(86,527),(714,527)],fill='#E3AE45',width=10)
    return im

def register(im,name):
    key=uuid.uuid4().hex
    add(SOURCES,key,(im,name),3)
    colors=detect(im)
    return {"id":key,"name":name,"width":im.width,"height":im.height,"original":b64(original_preview(im)),
            "palette":colors,"version":VERSION}

class Handler(BaseHTTPRequestHandler):
    server_version="Color2Mesh/"+VERSION
    def log_message(self,fmt,*args):pass
    def send_bytes(self,data,content_type,status=200,extra=None):
        self.send_response(status)
        self.send_header("Content-Type",content_type)
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        if extra:
            for k,v in extra.items():self.send_header(k,v)
        self.end_headers();self.wfile.write(data)
    def js(self,obj,status=200): self.send_bytes(json.dumps(obj,ensure_ascii=False).encode('utf-8'),"application/json; charset=utf-8",status)
    def valid_host(self):
        return self.headers.get("Host") in (f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}")
    def do_GET(self):
        if not self.valid_host():self.send_error(403);return
        path=urlparse(self.path).path
        if path=="/":
            content=(ROOT/"web/index.html").read_text(encoding="utf-8").replace("__APP_TOKEN__",TOKEN).replace("__VERSION__",VERSION)
            self.send_bytes(content.encode(),"text/html; charset=utf-8",extra={"Content-Security-Policy":"default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'"})
        elif path in ("/style.css","/client.js"):
            self.send_bytes((ROOT/"web"/path[1:]).read_bytes(),"text/css; charset=utf-8" if path.endswith("css") else "application/javascript; charset=utf-8")
        elif path=="/favicon.ico":self.send_bytes(b"","image/x-icon",204)
        else:self.send_error(404)
    def do_POST(self):
        if not self.valid_host() or not secrets.compare_digest(self.headers.get("X-Color2Mesh-Token",""),TOKEN):
            self.js({"error":"Neplatný lokální požadavek."},403);return
        try:
            path=urlparse(self.path).path
            n=int(self.headers.get("Content-Length","0"))
            if n<0 or n>MAX_UPLOAD:raise ValueError("Soubor je příliš velký (max. 35 MB).")
            raw=self.rfile.read(n)
            with LOCK:
                if path=="/api/upload":
                    name=Path(unquote(self.headers.get("X-Filename","obrazek"))).name[:180]
                    im=load_image(raw)
                    self.js(register(im,name));return
                obj=json.loads(raw or b"{}")
                if path=="/api/demo":
                    self.js(register(demo(),"Ukazka_Color2Mesh.png"));return
                if path=="/api/palette":
                    im,_=get(SOURCES,obj.get('sourceId'))
                    n=obj.get("count")
                    if n is not None and (not isinstance(n,int) or not 2<=n<=9):raise ValueError("Počet barev musí být 2–9.")
                    self.js({"palette":detect(im,n)});return
                if path=="/api/preview":
                    im,name=get(SOURCES,obj.get("sourceId"))
                    result=process(im,obj["sourcePalette"],obj["targetPalette"],obj["settings"],
                                   region_edits=obj.get("regionEdits"),paint=obj.get("paint"))
                    labels,colors,s,png,stats=result
                    pid=uuid.uuid4().hex
                    names={str(k).upper():str(v)[:70] for k,v in obj.get("names",{}).items()}
                    add(PREVIEWS,pid,(labels,colors,s,png,stats,names,Path(name).stem),3)
                    self.js({"id":pid,"image":b64(png),"stats":stats,"settings":s});return
                if path=="/api/export":
                    labels,colors,s,png,stats,names,title=get(PREVIEWS,obj.get('previewId'))
                    if obj.get("format")=="png":
                        self.send_bytes(png,"image/png");return
                    data,materials=export_3mf(labels,colors,s,png,names,title)
                    self.send_bytes(data,"application/vnd.ms-package.3dmanufacturing-3dmodel+xml",
                                    extra={"X-Mesh-Triangles":str(sum(m["triangles"] for m in materials)),"X-Mesh-Materials":str(len(materials))})
                    return
                if path=="/api/shutdown":
                    self.js({"ok":True})
                    threading.Thread(target=self.server.shutdown,daemon=True).start();return
                self.js({"error":"Neznámá operace."},404)
        except (ValueError,KeyError,TypeError,OSError) as exc:self.js({"error":str(exc)},400)
        except (BrokenPipeError,ConnectionResetError):pass
        except Exception as exc:
            traceback.print_exc()
            self.js({"error":"Převod se nepodařil: "+str(exc)},500)

def main():
    parser=argparse.ArgumentParser(description="Color2Mesh local app")
    parser.add_argument("--port",type=int,default=8787,help="Local TCP port; 0 chooses a free port")
    parser.add_argument("--no-browser",action="store_true")
    args=parser.parse_args()
    try:
        server=ThreadingHTTPServer(("127.0.0.1",args.port),Handler)
    except OSError as e:
        print(f"Port {args.port} je obsazený. Ukončete předchozí Color2Mesh nebo použijte --port 0. ({e})")
        return
    server.daemon_threads=True
    url=f"http://127.0.0.1:{server.server_port}/"
    print(f"Color2Mesh {VERSION} | {url}\nPro ukončení zavřete aplikaci tlačítkem Ukončit nebo stiskněte Ctrl+C.",flush=True)
    if not args.no_browser:threading.Timer(.25,lambda:webbrowser.open(url)).start()
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=="__main__":main()
