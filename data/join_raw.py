"""Ghép các phần trong data/raw và kiểm tra tệp gốc của Q-Motion V1."""
from pathlib import Path
import hashlib
import tempfile

HERE = Path(__file__).resolve().parent
ORIGINAL = "fa739372d427929dc94d86a7ae0bf84d85bf9613aa3c891034702db8468c8121"


def restore(folder):
    target = folder / "data.zip"
    if target.exists():
        with target.open("rb") as src:
            if hashlib.file_digest(src, "sha256").hexdigest() != ORIGINAL:
                raise SystemExit("Tệp data.zip có sẵn chưa khớp dữ liệu gốc. Hãy kiểm tra lại.")
        return target
    hashes = {line[66:]: line[:64] for line in
              (HERE / "SHA256SUMS.txt").read_text("ascii").splitlines()}
    parts = [folder / f"data.zip.{i:03d}" for i in range(1, 11)]
    missing = [p.name for p in parts if not p.is_file()]
    if missing:
        raise SystemExit("Thiếu tệp trong data/raw/ — " + ", ".join(missing))
    combined = hashlib.sha256()
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp = Path(work) / "data.zip"
        with tmp.open("xb") as out:
            for p in parts:
                digest = hashlib.sha256()
                with p.open("rb") as src:
                    while chunk := src.read(8 * 1024 * 1024):
                        digest.update(chunk)
                        combined.update(chunk)
                        out.write(chunk)
                if digest.hexdigest() != hashes[p.name]:
                    raise SystemExit("Cần tải lại " + p.name)
        if combined.hexdigest() != ORIGINAL:
            raise SystemExit("Không khớp SHA-256 của dữ liệu gốc.")
        if target.exists():
            raise SystemExit("Đã có data.zip. Dừng để giữ tệp hiện tại.")
        tmp.rename(target)
    return target


if __name__ == "__main__":
    print("Đã xác minh dữ liệu gốc tại", restore(HERE / "raw"))
