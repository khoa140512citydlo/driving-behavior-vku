"""Run Playwright against an ephemeral loopback server. No orphan Windows server process."""
import os
import subprocess
import sys
import threading

from serve import Dashboard, ThreadingHTTPServer, ROOT


class TestDashboard(Dashboard):
    def log_message(self, fmt, *args):
        pass


with ThreadingHTTPServer(("127.0.0.1", 0), TestDashboard) as http:
    url = f"http://127.0.0.1:{http.server_port}"
    worker = threading.Thread(target=http.serve_forever, daemon=True)
    worker.start()
    try:
        result = subprocess.run(["node", "node_modules/@playwright/test/cli.js", "test", *sys.argv[1:]],
                                env=dict(os.environ, DRIVING_TEST_URL=url), cwd=ROOT)
    finally:
        http.shutdown()
        worker.join()
    sys.exit(result.returncode)
