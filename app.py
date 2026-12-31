"""Color2Mesh: private loopback-only browser application."""
from __future__ import annotations
import argparse, json, secrets, sys, threading, traceback, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote
from conversion import ConversionSession, Download, MAX_PROJECT_UPLOAD, MAX_UPLOAD, PUBLIC_VERSION
from messages import UserError, error_payload

ROOT=Path(getattr(sys,"_MEIPASS",Path(__file__).parent))
TOKEN=secrets.token_urlsafe(32)
SESSION=ConversionSession()
LOCK=threading.RLock()
MAX_JSON_REQUEST = 4 * 1024 * 1024
STATIC_FILES = {
    "/web/masks.js": ("web/masks.js", "application/javascript; charset=utf-8"),
    "/web/corners.js": ("web/corners.js", "application/javascript; charset=utf-8"),
    "/web/crop.js": ("web/crop.js", "application/javascript; charset=utf-8"),
    "/web/releases.js": ("web/releases.js", "application/javascript; charset=utf-8"),
    "/web/style.css": ("web/style.css", "text/css; charset=utf-8"),
    "/web/updates.js": ("web/updates.js", "application/javascript; charset=utf-8"),
    "/web/workspace.js": ("web/workspace.js", "application/javascript; charset=utf-8"),
    "/web/client.js": ("web/client.js", "application/javascript; charset=utf-8"),
    "/web/i18n.js": ("web/i18n.js", "application/javascript; charset=utf-8"),
    "/web/filament-catalog.js": ("web/filament-catalog.js", "application/javascript; charset=utf-8"),
    "/web/filament-ui.js": ("web/filament-ui.js", "application/javascript; charset=utf-8"),
    "/web/color2mesh-logo.png": ("web/color2mesh-logo.png", "image/png"),
    "/web/sample-mountains.jpeg": ("web/sample-mountains.jpeg", "image/jpeg"),
    "/web/data/filaments.json": ("web/data/filaments.json", "application/json; charset=utf-8"),
    "/web/data/OFDB-LICENSE.txt": ("web/data/OFDB-LICENSE.txt", "text/plain; charset=utf-8"),
    "/web/data/LUCIDE-LICENSE.txt": ("web/data/LUCIDE-LICENSE.txt", "text/plain; charset=utf-8"),
}
STATIC_FILES["/style.css"] = STATIC_FILES["/web/style.css"]
STATIC_FILES["/client.js"] = STATIC_FILES["/web/client.js"]
STATIC_FILES["/favicon.ico"] = STATIC_FILES["/web/color2mesh-logo.png"]

class Handler(BaseHTTPRequestHandler):
    server_version = "Color2Mesh/" + PUBLIC_VERSION
    sys_version = ""
    timeout = 15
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
        return self.headers.get_all("Host") in ([f"127.0.0.1:{self.server.server_port}"], [f"localhost:{self.server.server_port}"])
    def do_GET(self):
        if not self.valid_host():self.send_error(403);return
        path=self.path.partition("?")[0]
        if path=="/":
            content=(ROOT/"index.html").read_text(encoding="utf-8").replace(
                "<!-- Local app token -->", f'<meta name="app-token" content="{TOKEN}">', 1)
            self.send_bytes(content.encode(),"text/html; charset=utf-8",extra={"Content-Security-Policy":"frame-ancestors 'none'"})
        elif path in STATIC_FILES:
            asset, content_type = STATIC_FILES[path]
            self.send_bytes((ROOT/asset).read_bytes(), content_type)
        else:self.send_error(404)

    def read_body(self, path):
        sizes = self.headers.get_all("Content-Length", ["0"])
        if self.headers.get("Transfer-Encoding") or len(sizes) != 1 or not sizes[0].isascii() or not sizes[0].isdecimal():
            raise UserError("requestError")
        limit, code = {
            "/api/open-project": (MAX_PROJECT_UPLOAD, "projectTooLarge"),
            "/api/upload": (MAX_UPLOAD, "uploadTooLarge"),
        }.get(path, (MAX_JSON_REQUEST, "requestTooLarge"))
        size = int(sizes[0])
        if size > limit:
            raise UserError(code)
        raw = self.rfile.read(size)
        if len(raw) != size:
            raise UserError("requestError")
        return raw

    def do_POST(self):
        tokens = self.headers.get_all("X-Color2Mesh-Token", [])
        if not (self.valid_host() and len(tokens) == 1 and tokens[0].isascii() and secrets.compare_digest(tokens[0],TOKEN)):
            self.js(error_payload(UserError("invalidLocalRequest")),403);return
        try:
            path=self.path.partition("?")[0]
            raw=self.read_body(path)
            with LOCK:
                if path=="/api/upload":
                    name=unquote(self.headers.get("X-Filename","obrazek"))
                    self.js(SESSION.upload(raw,name));return
                if path=="/api/open-project":
                    self.js(SESSION.open_project(raw));return
                obj=json.loads(raw or b"{}")
                if not isinstance(obj, dict):
                    raise UserError("requestError")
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
        except TimeoutError as exc:self.js(error_payload(exc),408)
        except (ValueError,KeyError,TypeError,OSError,RecursionError) as exc:self.js(error_payload(exc),400)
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
    print(f"Color2Mesh {PUBLIC_VERSION} | {url}\nPro ukončení zavřete aplikaci tlačítkem Ukončit nebo stiskněte Ctrl+C.",flush=True)
    if not args.no_browser:threading.Timer(.25,lambda:webbrowser.open(url)).start()
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=="__main__":main()
