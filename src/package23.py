"""Build or verify the V2.3 offline presentation with the original V2.2 data."""
from __future__ import annotations

import argparse
import json
import re
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
V22 = ROOT / "DrivingBehaviorV2_2_Offline.zip"
V22_SHA256 = "6a2085834ab7e895824a363e6dd2f0cabf9c3273c5080f34232f70c7e5b847db"
ARCHIVE = ROOT / "DrivingBehaviorV2_3_Offline.zip"
RECEIPT = ROOT / "results/v23/package.json"
DATA = "website/public/data/"
DIST = "website/dist23/"
MANIFEST = "MANIFEST.json"
LICENSE = "GIAY_PHEP.txt"
FALLBACK = "TRINH_BAY_NHANH.html"
REQUIRED = ("MO_DU_AN.cmd", "HUONG_DAN_BAO_VE_V23.md", "website/serve.py", "website/serve23.py")


def v23_data(original: dict[str, str]) -> set[str]:
    sessions = {Path(name).name for name in original} - {"index.json", "lab.json", "v22.json"}
    if len(sessions) != 80:
        raise ValueError("Expected metadata for 80 sessions")
    return {DATA + "v23/" + name for name in ("study.json", "error_cases23.json")} | {
        DATA + "v23/gru/" + name for name in sessions | {"index.json"}
    }


def digest(file: Path) -> str:
    value = sha256()
    with file.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def locked_data() -> tuple[dict[str, str], bytes]:
    if digest(V22) != V22_SHA256:
        raise ValueError(f"Unexpected SHA-256 for {V22.name}")
    with ZipFile(V22) as old:
        files = json.loads(old.read(MANIFEST))["files"]
        license_text = old.read(LICENSE)
    original = {name: h for name, h in files.items() if name.startswith(DATA) and name.endswith(".json")}
    if len(original) != 83 or sha256(license_text).hexdigest() != files[LICENSE]:
        raise ValueError("Expected 83 original JSON files and the V2.2 license")
    return original, license_text


def sources(original: dict[str, str]) -> dict[str, Path]:
    files = {name: ROOT / name for name in (*REQUIRED, *original)}
    files[FALLBACK] = ROOT / "planning/v2.3/TRINH_BAY_THU.html"
    for folder, pattern in ((ROOT / DIST, "*"), (ROOT / DATA / "v23", "*.json")):
        for file in folder.rglob(pattern):
            if file.is_file():
                files[file.relative_to(ROOT).as_posix()] = file
    for file in files.values():
        if not file.is_file() or file.is_symlink() or not file.resolve().is_relative_to(ROOT):
            raise ValueError(f"Missing or unsafe input {file}")
    index = ROOT / DIST / "index.html"
    if not index.is_file():
        raise ValueError("Build website/dist23 before packaging")
    urls = re.findall(r'(?:src|href)="([^"]+)"', index.read_text(encoding="utf-8"))
    if not all(any(url.endswith(ext) for url in urls) for ext in (".js", ".css")):
        raise ValueError("Missing JS or CSS entry in website/dist23/index.html")
    for url in urls:
        if not url.startswith("/assets/") or DIST + url[1:] not in files:
            raise ValueError(f"Missing or remote asset {url}")
    if {name for name in files if name.startswith(DATA + "v23/")} != v23_data(original):
        raise ValueError("Incomplete or unexpected supplemental data")
    return files


def verify_archive(path: Path, original: dict[str, str], license_text: bytes, expected=None) -> dict:
    with ZipFile(path) as package:
        manifest = json.loads(package.read(MANIFEST))
        if expected is not None and manifest != expected:
            raise ValueError("Manifest differs from the release record")
        if manifest["version"] != "2.3" or manifest["v22_sha256"] != V22_SHA256:
            raise ValueError("Unexpected package version or V2.2 reference")
        files = manifest["files"]
        names = package.namelist()
        if len(names) != len(set(names)) or set(names) != set(files) | {MANIFEST}:
            raise ValueError("Duplicate, missing or unlisted ZIP entries")
        required = {*REQUIRED, LICENSE, FALLBACK, DIST + "index.html", *v23_data(original)}
        if not required.issubset(files) or package.read(LICENSE) != license_text:
            raise ValueError("Incomplete V2.3 release or modified license")
        for name, value in original.items():
            if files.get(name) != value:
                raise ValueError(f"Original V2.2 data changed or missing in {name}")
        for name, value in files.items():
            if sha256(package.read(name)).hexdigest() != value:
                raise ValueError(f"SHA-256 mismatch in {name}")
    return manifest


def build() -> dict:
    original, license_text = locked_data()
    files = sources(original)
    hashes = {name: digest(file) for name, file in sorted(files.items())}
    for name, value in original.items():
        if hashes[name] != value:
            raise ValueError(f"Local data differs from V2.2 in {name}")
    hashes[LICENSE] = sha256(license_text).hexdigest()
    manifest = {
        "version": "2.3", "algorithm": "SHA-256", "v22_sha256": V22_SHA256,
        "fallback": {"file": FALLBACK, "scenes": 5,
                     "description": "Bản dự phòng gồm 5 cảnh, mở trực tiếp trong trình duyệt khi thiếu Python."},
        "files": hashes,
    }
    # Only publish after reading every entry back from the compressed file.
    RECEIPT.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=ROOT) as temp:
        archive = Path(temp) / ARCHIVE.name
        with ZipFile(archive, "w", compression=ZIP_DEFLATED, compresslevel=4) as package:
            for name, file in sorted(files.items()):
                package.write(file, name)
            package.writestr(LICENSE, license_text)
            package.writestr(MANIFEST, json.dumps(manifest, ensure_ascii=False, indent=2))
        verify_archive(archive, original, license_text, manifest)
        report = {"version": "2.3", "archive": ARCHIVE.name, "bytes": archive.stat().st_size,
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
    return {"version": "2.3", "archive": path.name, "bytes": path.stat().st_size,
            "sha256": value, "manifest": manifest}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build", help="Package website/dist23 and the offline data")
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
