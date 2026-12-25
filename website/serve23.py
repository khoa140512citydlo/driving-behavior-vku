"""Local, offline demo. The server needs only Python 3.9+."""
import argparse
from io import BytesIO
from pathlib import Path
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import serve

serve.APP = ROOT / "dist23"


class Dashboard23(serve.Dashboard):
    def send_head(self):
        path = urlsplit(self.path).path
        if (path.startswith("/data/v23/") and path.endswith(".json")
                and not Path(self.translate_path(path)).is_file()):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", "4")
            self.end_headers()
            return BytesIO(b"null")
        return super().send_head()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8773)
    parser.add_argument("--open", action="store_true", help="Open the short presentation")
    opts = parser.parse_args()
    if not (serve.APP / "index.html").is_file() or not (serve.DATA / "index.json").is_file():
        raise SystemExit("Thieu du lieu V2.3. Hay giai nen toan bo goi ZIP.")
    if opts.open and not all((serve.DATA / f).is_file() for f in ("lab.json", "v22.json")):
        raise SystemExit("Thieu du lieu trinh bay.")
    try:
        http = serve.ThreadingHTTPServer(("127.0.0.1", opts.port), Dashboard23)
    except OSError:
        if not opts.open:
            raise
        http = serve.ThreadingHTTPServer(("127.0.0.1", 0), Dashboard23)
    with http:
        url = f"http://127.0.0.1:{http.server_port}/"
        print(url, flush=True)
        print("Driving Behavior V2.3   " + url + "#brief   Ctrl+C de dung.", flush=True)
        if opts.open:
            import threading
            import webbrowser
            threading.Thread(target=webbrowser.open, args=(url + "#brief",), daemon=True).start()
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
