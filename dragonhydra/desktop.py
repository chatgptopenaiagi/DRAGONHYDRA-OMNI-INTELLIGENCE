"""Private, loopback-only notebook server used by the wheel and Windows editions."""
import base64
import json
import mimetypes
import os
import secrets
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from . import ALL_INSTRUMENTS, INSTRUMENTS, MISSIONS, connect, history, import_results, run_mission, save_quote, sources, status
from .network import interpret
from .store import MAX_FILE, notebook_path

RESEARCH_QUEUE = threading.Lock()
PACKAGE = Path(__file__).parent


def playground():
    installed = PACKAGE / "playground"
    return installed if installed.is_dir() else PACKAGE.parent / "docs" / "playground"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def reply(self, data, mime="application/json", status_code=200):
        if not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status_code)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(data)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cross-Origin-Resource-Policy","same-origin")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Cache-Control","no-store")
        self.send_header("Referrer-Policy","no-referrer")
        self.end_headers()
        self.wfile.write(data)

    def allowed_host(self):
        return self.headers.get("Host")==self.server.address_text

    def do_GET(self):
        if not self.allowed_host():
            return self.reply({"error":"Invalid host"},status_code=403)
        if self.headers.get("Sec-Fetch-Site")=="cross-site" and self.headers.get("Sec-Fetch-Mode")!="navigate":
            return self.reply({"error":"Open the notebook locally"},status_code=403)
        path = urlsplit(self.path).path
        if path == "/":
            html = (PACKAGE/"ui"/"index.html").read_text(encoding="utf-8").replace("{{SESSION}}", self.server.session)
            return self.reply(html.encode(),"text/html; charset=utf-8")
        if path == "/api/state":
            with connect() as db:
                return self.reply({"status":status(db),"missions":ALL_INSTRUMENTS,"history":history(db),"sources":sources(db)})
        if path.startswith("/api/report/"):
            with connect() as db:
                report_id = path.rsplit("/",1)[-1]
                row = db.execute("SELECT body FROM reports WHERE id=?",(report_id,)).fetchone()
                if row:
                    return self.reply(row[0].encode(),"application/json; charset=utf-8")
        if path == "/lab/data.js":
            with connect() as db:
                rows = [list(r) for r in db.execute("SELECT * FROM games ORDER BY date,league,home,away")]
                data = {"matches":rows,"sources":sources(db)}
                return self.reply(("window.DH_DATA="+json.dumps(data,ensure_ascii=False)+";").encode(),"text/javascript; charset=utf-8")
        for prefix, root in (("/lab/",playground()),("/ui/",PACKAGE/"ui")):
            if path.startswith(prefix):
                name = path[len(prefix):] or "index.html"
                if Path(name).name == name and not name.startswith("."):
                    target = root/name
                    if target.is_file():
                        mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
                        return self.reply(target.read_bytes(),mime+("; charset=utf-8" if mime.startswith("text/") else ""))
        self.reply({"error":"Page unavailable"},status_code=404)

    def do_POST(self):
        origin = self.headers.get("Origin")
        if (not self.allowed_host() or self.headers.get("X-DH-Session")!=self.server.session
                or (origin and origin!="http://"+self.server.address_text)):
            return self.reply({"error":"Open the local notebook to use this operation"},status_code=403)
        try:
            n = int(self.headers.get("Content-Length","0"))
            if not 0<n<7_000_000:
                raise ValueError("Invalid request size")
            body = json.loads(self.rfile.read(n))
            if not isinstance(body,dict):
                raise ValueError("Expected a request object")
            with connect() as db:
                if self.path=="/api/run":
                    with RESEARCH_QUEUE:
                        out = run_mission(db,body["mission"], team=body.get("team") or None, league=body.get("league") or None, connected=body.get("connected") is True)
                elif self.path=="/api/import":
                    out = import_results(db,body["name"],base64.b64decode(body["data"],validate=True))
                elif self.path=="/api/quote":
                    out = save_quote(db,**body)
                elif self.path=="/api/interpret":
                    row = db.execute("SELECT body FROM reports WHERE id=?", (body["id"],)).fetchone()
                    if not row:
                        raise ValueError("Choose a saved report")
                    out = interpret(json.loads(row[0]),body["endpoint"],body["model"],body["style"],body.get("key"))
                elif self.path=="/api/stop":
                    out = {"status":"Notebook stopped. You can close this tab."}
                    threading.Thread(target=self.server.shutdown,daemon=True).start()
                else:
                    return self.reply({"error":"Unknown operation"},status_code=404)
            self.reply(out)
        except Exception as error:
            self.reply({"error":str(error)},status_code=400)


def serve(open_browser=True, ready_file=None, port=None):
    directory = notebook_path().parent
    directory.mkdir(parents=True,exist_ok=True)
    port_file = directory/"last-port.txt"
    if port is None:
        try:
            port = int(port_file.read_text())
            if not 1024<=port<=65535:
                port = 0
        except (ValueError,OSError):
            port = 0
    try:
        server = ThreadingHTTPServer(("127.0.0.1",port),Handler)
    except OSError:
        server = ThreadingHTTPServer(("127.0.0.1",0),Handler)
    with server:
        server.daemon_threads = True
        server.address_text = f"127.0.0.1:{server.server_port}"
        server.session = secrets.token_urlsafe(32)
        url = "http://"+server.address_text+"/"
        port_file.write_text(str(server.server_port))
        if ready_file:
            Path(ready_file).write_text(url,encoding="ascii")
        if open_browser:
            webbrowser.open(url)
        if getattr(__import__("sys"),"stdout",None):
            print(url,flush=True)
        server.serve_forever(.2)

