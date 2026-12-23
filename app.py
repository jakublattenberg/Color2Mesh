"""Color2Mesh: private loopback-only browser application."""
from __future__ import annotations
import argparse, json, secrets, sys, threading, traceback, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote,urlparse
from conversion import ConversionSession, Download, MAX_PROJECT_UPLOAD, MAX_UPLOAD, VERSION
from messages import UserError, error_payload

ROOT=Path(getattr(sys,"_MEIPASS",Path(__file__).parent))
TOKEN=secrets.token_urlsafe(32)
SESSION=ConversionSession()
LOCK=threading.RLock()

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
            content=(ROOT/"index.html").read_text(encoding="utf-8").replace(
                "<!-- Local app token -->", f'<meta name="app-token" content="{TOKEN}">', 1)
            self.send_bytes(content.encode(),"text/html; charset=utf-8",extra={"Content-Security-Policy":"default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self' https://api.openfilamentdatabase.org; object-src 'none'; frame-ancestors 'none'"})
        elif path in ("/web/style.css","/web/client.js","/web/i18n.js","/web/filament-catalog.js","/web/filament-ui.js","/style.css","/client.js"):
            self.send_bytes((ROOT/"web"/path.rsplit("/",1)[1]).read_bytes(),"text/css; charset=utf-8" if path.endswith("css") else "application/javascript; charset=utf-8")
        elif path in ("/web/data/filaments.json", "/web/data/OFDB-LICENSE.txt"):
            kind = "application/json" if path.endswith(".json") else "text/plain"
            self.send_bytes((ROOT/path.lstrip("/")).read_bytes(), kind + "; charset=utf-8")
        elif path=="/favicon.ico":self.send_bytes(b"","image/x-icon",204)
        else:self.send_error(404)
    def do_POST(self):
        if not self.valid_host() or not secrets.compare_digest(self.headers.get("X-Color2Mesh-Token",""),TOKEN):
            self.js(error_payload(UserError("invalidLocalRequest")),403);return
        try:
            path=urlparse(self.path).path
            n=int(self.headers.get("Content-Length","0"))
            if path=="/api/open-project":
                if n<0 or n>MAX_PROJECT_UPLOAD:raise UserError("projectTooLarge")
            elif n<0 or n>MAX_UPLOAD:
                raise UserError("uploadTooLarge")
            raw=self.rfile.read(n)
            with LOCK:
                if path=="/api/upload":
                    name=unquote(self.headers.get("X-Filename","obrazek"))
                    self.js(SESSION.upload(raw,name));return
                if path=="/api/open-project":
                    self.js(SESSION.open_project(raw));return
                obj=json.loads(raw or b"{}")
                if path=="/api/shutdown":
                    self.js({"ok":True})
                    threading.Thread(target=self.server.shutdown,daemon=True).start();return
                result=SESSION.request(path[5:],obj) if path.startswith("/api/") else None
                if isinstance(result, Download):
                    self.send_bytes(result.data,result.content_type,extra=result.headers)
                elif result is not None:
                    self.js(result)
                else:
                    self.js(error_payload(UserError("unknownOperation")),404)
        except (BrokenPipeError,ConnectionResetError):pass
        except (ValueError,KeyError,TypeError,OSError) as exc:self.js(error_payload(exc),400)
        except Exception as exc:
            traceback.print_exc()
            self.js(error_payload(exc,"conversionError"),500)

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
