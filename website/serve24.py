"""Serve the V2.4 presentation on loopback with Python 3.9+."""
import argparse
from io import BytesIO
from pathlib import Path
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))  # Keep sibling imports working with python -I.
import serve

serve.APP = ROOT / "dist24"


class LocalServer(serve.ThreadingHTTPServer):
    # On Windows SO_REUSEADDR can bind a second server to an active port.
    allow_reuse_address = False


class Dashboard24(serve.Dashboard):
    def send_head(self):
        # Keep the optional V2.3 study usable with a partial dataset.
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8774)
    parser.add_argument("--open", action="store_true", help="Open the presentation in a browser")
    opts = parser.parse_args()
    if not (serve.APP / "index.html").is_file() or not (serve.DATA / "index.json").is_file():
        raise SystemExit("Thieu du lieu V2.4. Hay giai nen toan bo goi ZIP.")
    if opts.open and not all((serve.DATA / f).is_file() for f in ("lab.json", "v22.json")):
        raise SystemExit("Thieu du lieu trinh bay.")
    try:
        http = LocalServer(("127.0.0.1", opts.port), Dashboard24)
    except OSError:
        if not opts.open:
            raise
        http = LocalServer(("127.0.0.1", 0), Dashboard24)
    with http:
        url = f"http://127.0.0.1:{http.server_port}/"
        print(url, flush=True)
        print("Driving Behavior V2.4   " + url + "#story   Ctrl+C de dung.", flush=True)
        if opts.open:
            import threading
            import webbrowser
            threading.Thread(target=webbrowser.open, args=(url + "#story",), daemon=True).start()
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
