"""Build and verify the V2.4 presentation using the locked V2.3 data."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
V23 = ROOT / "DrivingBehaviorV2_3_Offline.zip"
V23_SHA256 = "b3c5a172d376c26e488e12f9528cc43b7ce41bf632b94b6e08309b6c1540eb54"
ARCHIVE = ROOT / "DrivingBehaviorV2_4_Offline.zip"
RECEIPT = ROOT / "results/v24/package.json"
DATA = "website/public/data/"
DIST = "website/dist24/"
MANIFEST = "MANIFEST.json"
LICENSE = "GIAY_PHEP.txt"
FALLBACK = "TRINH_BAY_V24.html"
REQUIRED = ("MO_TRINH_BAY.cmd", "HUONG_DAN_BAO_VE_V24.md", FALLBACK,
            "website/serve.py", "website/serve24.py", DIST + "index.html")


def digest(path: Path) -> str:
    value = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def locked_data() -> tuple[dict[str, str], bytes]:
    if digest(V23) != V23_SHA256:
        raise ValueError(f"Unexpected SHA-256 for {V23.name}")
    with ZipFile(V23) as old:
        files = json.loads(old.read(MANIFEST))["files"]
        license_text = old.read(LICENSE)
    original = {name: h for name, h in files.items() if name.startswith(DATA) and name.endswith(".json")}
    if len(original) != 166 or sha256(license_text).hexdigest() != files[LICENSE]:
        raise ValueError("Expected 166 original JSON files and the V2.3 license")
    return original, license_text


def sources(original: dict[str, str]) -> dict[str, Path]:
    files = {name: ROOT / name for name in (*REQUIRED, *original)}
    for path in (ROOT / DIST).rglob("*"):
        if path.is_file():
            files[path.relative_to(ROOT).as_posix()] = path
    for path in files.values():
        if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(ROOT):
            raise ValueError(f"Missing or unsafe input {path}")
    return files


def verify_archive(path: Path, original: dict[str, str], license_text: bytes, expected=None) -> dict:
    with ZipFile(path) as package:
        manifest = json.loads(package.read(MANIFEST))
        if expected is not None and manifest != expected:
            raise ValueError("Manifest differs from the release record")
        if manifest["version"] != "2.4" or manifest["v23_sha256"] != V23_SHA256:
            raise ValueError("Unexpected package version or V2.3 reference")
        files = manifest["files"]
        names = package.namelist()
        if len(names) != len(set(names)) or set(names) != set(files) | {MANIFEST}:
            raise ValueError("Duplicate, missing or unlisted ZIP entries")
        required = {*REQUIRED, LICENSE, *original}
        if not required.issubset(files) or package.read(LICENSE) != license_text:
            raise ValueError("Incomplete release or modified V2.3 license")
        for name in set(files) - required:
            if not name.startswith(DIST) or ".." in name.split("/") or "\\" in name or ":" in name:
                raise ValueError(f"Unexpected ZIP entry {name}")
        html = package.read(DIST + "index.html").decode("utf-8")
        urls = re.findall(r'(?:src|href)="([^"]+)"', html)
        if not all(any(url.endswith(ext) for url in urls) for ext in (".js", ".css")):
            raise ValueError("Missing JS or CSS entry in website/dist24/index.html")
        for url in urls:
            if not url.startswith("/assets/") or DIST + url[1:] not in files:
                raise ValueError(f"Missing or remote asset {url}")
        for name, value in files.items():
            if name in original and original[name] != value:
                raise ValueError(f"Modified V2.3 data in {name}")
            if sha256(package.read(name)).hexdigest() != value:
                raise ValueError(f"SHA-256 mismatch in {name}")
    return manifest


def build() -> dict:
    original, license_text = locked_data()
    files = sources(original)
    hashes = {name: digest(path) for name, path in sorted(files.items())}
    for name, value in original.items():
        if hashes[name] != value:
            raise ValueError(f"Local data differs from V2.3 in {name}")
    hashes[LICENSE] = sha256(license_text).hexdigest()
    manifest = {
        "version": "2.4", "algorithm": "SHA-256", "v23_sha256": V23_SHA256,
        "fallback": {"file": FALLBACK, "description": "Mở trực tiếp trong trình duyệt khi thiếu Python."},
        "files": hashes,
    }
    # Check the compressed payload before replacing the published archive.
    RECEIPT.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=ROOT) as temp:
        archive = Path(temp) / ARCHIVE.name
        with ZipFile(archive, "w", compression=ZIP_DEFLATED, compresslevel=4) as package:
            for name, file in sorted(files.items()):
                package.write(file, name)
            package.writestr(LICENSE, license_text)
            package.writestr(MANIFEST, json.dumps(manifest, ensure_ascii=False, indent=2))
        verify_archive(archive, original, license_text, manifest)
        report = {"version": "2.4", "archive": ARCHIVE.name, "bytes": archive.stat().st_size,
                  "sha256": digest(archive), "manifest": manifest}
        receipt = Path(temp) / RECEIPT.name
        receipt.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        archive.replace(ARCHIVE)
        receipt.replace(RECEIPT)
    return report


def verify(path: Path = ARCHIVE) -> dict:
    original, license_text = locked_data()
    value = digest(path)
    expected = None
    if RECEIPT.is_file():
        report = json.loads(RECEIPT.read_text(encoding="utf-8"))
        if value != report["sha256"] or path.stat().st_size != report["bytes"]:
            raise ValueError(f"ZIP differs from {RECEIPT}")
        expected = report["manifest"]
    manifest = verify_archive(path, original, license_text, expected)
    return {"version": "2.4", "archive": path.name, "bytes": path.stat().st_size,
            "sha256": value, "manifest": manifest}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build", help="Package website/dist24 and the locked data")
    check = commands.add_parser("verify", help="Verify all ZIP entries and the release record if present")
    check.add_argument("path", nargs="?", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    try:
        report = build() if args.command == "build" else verify(args.path)
    except (BadZipFile, KeyError, OSError, ValueError) as exc:
        parser.exit(1, f"Package error: {exc}\n")
    print("Verified", report["archive"], report["bytes"], "bytes SHA-256", report["sha256"])


if __name__ == "__main__":
    main()
