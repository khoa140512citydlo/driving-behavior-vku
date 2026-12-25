"""Run the real app or the verified, extracted release on a free loopback port."""
import argparse
from contextlib import ExitStack
from datetime import datetime
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

WEB = Path(__file__).resolve().parent
PROJECT = WEB.parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bundle", action="store_true")
    args, filters = parser.parse_known_args()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    category = "unpacked" if args.bundle else "app"
    output = WEB / "evidence" / "v23" / stamp / category
    output.mkdir(parents=True)
    root = PROJECT
    with ExitStack() as stack:
        if args.bundle:
            sys.path.insert(0, str(PROJECT))
            from src.package23 import ARCHIVE, verify
            verify()
            root = Path(stack.enter_context(TemporaryDirectory(dir=PROJECT / "results/v23")))
            with ZipFile(ARCHIVE) as archive:
                archive.extractall(root)
        server = root / "website/serve23.py"
        proc = subprocess.Popen([sys.executable, "-I", "-B", str(server), "--port", "0"],
                                cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        try:
            url = proc.stdout.readline().strip().rstrip("/")
            if not re.fullmatch(r"http://127\.0\.0\.1:\d+", url):
                raise RuntimeError("Failed to open the local server")
            with urlopen(url, timeout=5) as response:
                if response.read() != (server.parent / "dist23/index.html").read_bytes():
                    raise RuntimeError("Unexpected application build")
            print(url, output, flush=True)
            env = dict(os.environ, DRIVING_TEST_URL=url, V22_EVIDENCE_DIR=str(output))
            if args.bundle:
                env["V22_PACKAGED"] = "1"
            command = ["node", "node_modules/@playwright/test/cli.js", "test",
                       "--output", str(output / "traces"), *filters]
            result = subprocess.run(command, env=env, cwd=WEB)
        finally:
            proc.terminate()
            proc.wait(timeout=5)
            proc.stdout.close()
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
