"""Package the current staged dashboard for a computer with Python 3.11."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "website"
DIST = WEB / "dist"
DATA = WEB / "public" / "data"
ARCHIVE = ROOT / "DrivingBehaviorV2_Offline.zip"


def guide(run_id):
    body = rf"""DRIVING BEHAVIOR V2 | TRÌNH DIỄN NGOẠI TUYẾN
Phân tích chuỗi thời gian cảm biến điện thoại để nhận dạng sự kiện lái xe và dự báo ngắn hạn tín hiệu chuyển động

Cách mở trên Windows

1. Giải nén toàn bộ tệp ZIP vào một thư mục. Giữ nguyên cấu trúc bên trong.
2. Máy cần Python 3.11 có trong PATH và trình duyệt Chrome hoặc Edge.
   Mở PowerShell ngay tại thư mục vừa giải nén và kiểm tra bằng python.exe --version.
3. Chạy lệnh sau và giữ cửa sổ PowerShell mở.

   .\start_website.ps1

   Nếu máy chặn tệp PowerShell, có thể dùng trực tiếp Python 3.11.

   py -3.11 -I .\website\serve.py --port 8765

4. Trong trình duyệt, mở http://127.0.0.1:8765/
   Nếu cổng đã được dùng, thay bằng .\start_website.ps1 -Port 8766
   rồi mở http://127.0.0.1:8766/
5. Dừng máy chủ bằng Ctrl+C trong PowerShell.

Các tệp giao diện, phông chữ và dữ liệu đã có sẵn. Máy chủ chỉ lắng nghe
trên máy này. Không cần Internet, Node.js, GPU hay cài thư viện Python bổ sung.

Xem thử

• Từ Tổng quan, chọn Phát lại chuyến đi. Quan sát vạch thời gian và dự báo.
• Chọn Xem sau 2 giây để đối chiếu cả ba khoảng dự báo với số đo đã đến.
• Trong Nhận dạng, chọn một ô có số liệu ở ma trận để mở ví dụ tương ứng.
• Trong So sánh, đối chiếu RMSE trung bình từng tài xế với RMSE gộp mốc.

Nguồn và giới hạn

Bản dữ liệu {run_id}. Mariana Fernandes và cộng sự, Q-Motion V1.
DOI 10.17632/p5376m6xfc.1
https://data.mendeley.com/datasets/p5376m6xfc/1
Giấy phép Creative Commons Ghi công – Phi thương mại 4.0 Quốc tế (CC BY-NC 4.0)
https://creativecommons.org/licenses/by-nc/4.0/

Dữ liệu điện thoại đã được đồng bộ, lọc thông thấp nhân quả và lấy mẫu ở 10 Hz.
Mẫu gốc trên đồ thị là mẫu gần nhất đã đến ở mỗi mốc. Đã loại GPS và thông tin
nhận diện cá nhân. Mã tài xế là mã ẩn danh. Các dự đoán đã được tính trước.
Trục X thuộc điện thoại và chịu ảnh hưởng trọng lực. Dữ liệu một xe chưa chứng minh
khả năng áp dụng cho xe khác hoặc cảnh báo tai nạn. Chỉ dùng cho mục đích phi thương mại.

Thông tin bản quyền các thành phần giao diện
"""
    for package in ("react", "react-dom", "scheduler", "lucide-react", "echarts",
                    "zrender", "tslib", "tailwindcss", "@fontsource-variable/manrope"):
        folder = WEB / "node_modules" / package
        notices = [folder / f for f in ("LICENSE", "LICENSE.txt", "NOTICE", "CopyrightNotice.txt")
                   if (folder / f).is_file()]
        if not notices:
            raise FileNotFoundError(f"Run npm.cmd ci inside website before packaging ({package}).")
        for file in notices:
            body += f"\n--- {package} / {file.name} ---\n{file.read_text(encoding='utf8')}\n"
    return body.replace("\n", "\r\n").encode("utf-8-sig")


def package(lab=False):
    archive = ROOT / "DrivingBehaviorV2_1_Offline.zip" if lab else ARCHIVE
    index = json.loads((DATA / "index.json").read_text(encoding="utf8"))
    run_id = index["run_id"]
    if index["smoke"] or not re.fullmatch(r"[\w-]+", run_id):
        raise ValueError("Stage a full run before packaging.")
    hashes = json.loads((ROOT / "results" / run_id / "staged.json").read_text(encoding="utf8"))["files"]
    expected = {s["session"] + ".json" for s in index["sessions"]} | {"index.json"}
    if expected != set(hashes) or len(expected) != len(index["sessions"]) + 1:
        raise ValueError("Staged data is inconsistent with the current session list.")
    if lab:
        check = json.loads((ROOT / "results/qm21/web_check.json").read_text(encoding="utf8"))
        if (check["status"] != "passed" or check["base"] != run_id or check["run_id"] != "qm21"
                or check["index_sha256"] != hashes["index.json"]):
            raise ValueError("V2.1 lab does not match the base run")
        hashes["lab.json"] = check["sha256"]
    if not (DIST / "index.html").is_file():
        raise FileNotFoundError("Build the website first.")
    assets = [ROOT / "start_website.ps1", WEB / "serve.py"]
    assets += sorted(p for p in DIST.rglob("*") if p.is_file() and "data" not in p.relative_to(DIST).parts)
    with NamedTemporaryFile(dir=ROOT, suffix=".writing", delete=False) as stream:
        staging = Path(stream.name)
    try:
        with ZipFile(staging, "w", compression=ZIP_DEFLATED, compresslevel=4) as z:
            instructions = guide(run_id)
            if lab:
                instructions = instructions.decode("utf-8-sig").replace(
                    "V2 |", "V2.1 |").replace("Xem thử", "Xem thử\r\n\r\n"
                    "• Chọn Thí nghiệm để so sánh 4 mô hình trên 226 sự kiện.\r\n"
                    "• Chọn ET-hold trong Phát lại để xem quyết định mới.\r\n"
                    "• Dải 90% dựa trên sai số xác thực của LSTM sáu kênh seed 42.\r\n"
                    "  Kiểm tra độ phủ lúc phanh trước khi diễn giải kết quả.\r\n"
                    "• qm21 là thí nghiệm bổ sung trên cùng 5 người đã dùng trong qmv1."
                ).encode("utf-8-sig")
            z.writestr("HUONG_DAN.txt", instructions)
            for asset in assets:
                z.write(asset, asset.relative_to(ROOT).as_posix())
            for name, digest in sorted(hashes.items()):
                if Path(name).name != name:
                    raise ValueError("Invalid data path")
                payload = (DATA / name).read_bytes()
                if hashlib.sha256(payload).hexdigest() != digest:
                    raise ValueError("Data changed since staging: " + name)
                z.writestr("website/public/data/" + name, payload)
        with ZipFile(staging) as z:
            bad = z.testzip()
            if bad is not None:
                raise ValueError("CRC mismatch: " + bad)
            print(f"CRC OK: {len(z.infolist())} files, {len(index['sessions'])} sessions, run {run_id}")
        staging.replace(archive)
        with archive.open("rb") as stream:
            print(f"{archive.name} {archive.stat().st_size:,} bytes SHA-256 {hashlib.file_digest(stream, 'sha256').hexdigest()}")
    finally:
        staging.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--lab',action='store_true')
    package(parser.parse_args().lab)
