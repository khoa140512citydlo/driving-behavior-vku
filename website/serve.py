"""Serve only the offline application and its exported research data."""
import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
APP = ROOT / "dist"
DATA = ROOT / "public" / "data"


class Dashboard(SimpleHTTPRequestHandler):
    def handle(self):
        # Changing trips aborts in-flight downloads. The client has already left.
        try:
            super().handle()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            self.close_connection = True

    def send_head(self):
        # Optional extension for the offline viewer. Base-only runs have no lab.
        path = urlsplit(self.path).path
        if path in {"/data/lab.json", "/data/v22.json"} and not (DATA/Path(path).name).is_file():
            from io import BytesIO
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", "4")
            self.end_headers()
            return BytesIO(b"null")
        return super().send_head()

    extensions_map = {**SimpleHTTPRequestHandler.extensions_map,
                      ".js": "text/javascript", ".css": "text/css",
                      ".woff2": "font/woff2", ".json": "application/json"}

    def translate_path(self, path):
        path = unquote(urlsplit(path).path)
        data = path.startswith("/data/")
        base = DATA if data else APP
        name = path[6:] if data else path.lstrip("/") or "index.html"
        file = (base / name).resolve()
        if not file.is_relative_to(base) or (data and file.suffix not in {".json", ".csv"}):
            return str(APP / "__not_found__")
        return str(file)

    def list_directory(self, path):
        self.send_error(404)
        return None

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; style-src 'self' 'unsafe-inline'; "
                         "font-src 'self' data:; img-src 'self' data:; object-src 'none'; "
                         "base-uri 'none'; frame-ancestors 'none'")
        super().end_headers()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8772)
    opts = parser.parse_args()
    if not (APP / "index.html").is_file():
        raise SystemExit("Chua dong goi giao dien. Chay npm.cmd run build trong thu muc website.")
    if not (DATA / "index.json").is_file():
        raise SystemExit("Thieu website/public/data/index.json. Kiem tra lai thu muc giai nen V2.2.")
    with ThreadingHTTPServer(("127.0.0.1", opts.port), Dashboard) as server:
        print(f"Driving Behavior V2.2  http://127.0.0.1:{server.server_port}/   Ctrl+C de dung.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
