"""Create the offline V2.2 bundle without staging data or touching previous releases."""
from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile
import json
import re
import shutil

from .v22 import ROOT, WEB, DATA, OUT, read, emit, require, sha, verify_originals

ARCHIVE = ROOT/'DrivingBehaviorV2_2_Offline.zip'
DIST = WEB/'dist'
PORT = 8772
MANIFEST = 'MANIFEST.json'
GUIDE = r"""DRIVING BEHAVIOR V2.2 · TRÌNH DIỄN NGOẠI TUYẾN

Phân tích chuỗi thời gian cảm biến điện thoại để nhận dạng sự kiện lái xe
và dự báo ngắn hạn tín hiệu chuyển động

Mở trên Windows

1. Giải nén toàn bộ ZIP vào thư mục trống. Giữ nguyên cấu trúc bên trong.
2. Dùng Python 3.11 có trong PATH và trình duyệt Chrome hoặc Edge.
   Không cần Internet, Node.js, GPU hay thư viện Python bổ sung để xem.
3. Trong PowerShell tại thư mục đã giải nén, chạy

   .\start_website.ps1

   Nếu máy chặn tệp PowerShell, chạy trực tiếp bằng Python

   python.exe -I .\website\serve.py --port 8772

4. Khi máy chủ báo đã mở, vào http://127.0.0.1:8772/
   Nếu cổng đã dùng, chạy .\start_website.ps1 -Port 8773 và mở
   http://127.0.0.1:8773/ để tránh xem nhầm phiên bản cũ.
5. Giữ cửa sổ máy chủ mở trong lúc trình diễn. Nhấn Ctrl+C để dừng.

Luyện bảo vệ

• Chọn Bắt đầu trình bày. Lộ trình 3 phút gồm bốn cảnh đầu.
  Nếu còn 90 giây, tập trung vào cách gộp RMSE và đánh đổi khi báo sự kiện.
• Ở Phát lại, dự báo được phát trước khi có đáp án. Đưa đồng hồ đến đích
  rồi mới đối chiếu số đo và sai số. Xem lại toàn chuyến là chế độ riêng.
• Xem Thí nghiệm để đối chiếu ET, ET-hold và dải sai số thực nghiệm.
  Đây là đánh giá bổ sung sau khi đã quan sát kết quả V2 trên cùng năm người.
• Dự báo tín hiệu trục X của điện thoại chịu ảnh hưởng của trọng lực.
  Dữ liệu một xe chưa cho phép kết luận về xe mới hay cảnh báo tai nạn.
• Xem GIAY_PHEP.txt để biết nguồn, điều kiện phi thương mại và bản quyền.
  MANIFEST.json ghi SHA-256 của các tệp được phân phối.
"""
LICENSE = """DỮ LIỆU VÀ THÀNH PHẦN GIAO DIỆN

Q-Motion V1. Mariana Fernandes và cộng sự, 2026, Mendeley Data.
DOI 10.17632/p5376m6xfc.1
https://data.mendeley.com/datasets/p5376m6xfc/1
Creative Commons Ghi công – Phi thương mại 4.0 Quốc tế (CC BY-NC 4.0).
https://creativecommons.org/licenses/by-nc/4.0/

Dữ liệu đã được xử lý và trích xuất để học tập. Chỉ dùng phi thương mại.
Tín hiệu điện thoại được đồng bộ, lọc nhân quả và lấy mẫu ở 10 Hz.
Đã ẩn định danh, loại tọa độ và xuất dự đoán cùng chỉ số tính trước.
Bản gốc của thí nghiệm là qmv1. Phần bổ sung qm21 dùng lại cùng dữ liệu.
V2.2 là phiên bản trình bày và đối soát trên hai lần chạy này.

Thành phần giao diện và thông báo bản quyền
"""


def notices():
    parts = [LICENSE]
    packages = sorted(set(read(WEB/'package.json')['dependencies']) |
                      {'tslib','scheduler','zrender','tailwindcss'})
    for pkg in packages:
        folder = WEB/'node_modules'/pkg
        names = ['LICENSE','LICENSE.txt','NOTICE','CopyrightNotice.txt']
        files = [folder/n for n in names if (folder/n).is_file()]
        require(files, f'Missing license for {pkg}')
        for file in files:
            parts.extend([f'\n--- {pkg} / {file.name} ---',file.read_text(encoding='utf-8-sig')])
    return '\n'.join(parts)


def assets():
    catalog,_ = verify_originals()
    report = read(OUT/'verification.json')
    supplement = read(DATA/'v22.json')
    require(report['status']=='passed' and report['version']==supplement['version']=='2.2' and
            supplement['run_id']=='qm21' and supplement['base_run']==catalog['run_id'] and
            report['sha256']==sha(DATA/'v22.json') and report['original_manifest']==sha(OUT/'before.json')
            and report['exporter_sha256']==sha(Path(__file__).with_name('v22.py')),
            'Run python -m src.v22 first to verify the current supplement')
    expected = {r['session']+'.json' for r in catalog['sessions']} | {'index.json','lab.json','v22.json'}
    require({p.name for p in DATA.glob('*.json')}==expected,'Unexpected or missing public data files')
    start = ROOT/'start_website.ps1'
    server = WEB/'serve.py'
    require(re.search(r'\$Port\s*=\s*8772\b',start.read_text(encoding='utf-8-sig')) and
            '127.0.0.1' in server.read_text(encoding='utf-8-sig'), 'Check the local startup command')
    html = (DIST/'index.html').read_text(encoding='utf8')
    entries = re.findall(r'(?:src|href)="([^"]+)"',html)
    require(any(e.endswith('.js') for e in entries) and any(e.endswith('.css') for e in entries),
            'Expected JS and CSS build artifacts')
    for url in entries:
        require(url.startswith('/assets/') and (DIST/url[1:]).is_file(),f'Missing or remote entry {url}')
    files = sorted(p for p in DIST.rglob('*') if p.is_file())
    require(any('v22' in p.read_text(encoding='utf8') for p in files if p.suffix=='.js'),
            'V2.2 code missing, run the website build first')
    require(any(p.suffix=='.woff2' for p in files),'Offline fonts missing')
    require(all(p.suffix.lower() in {'.js','.css','.woff2','.svg','.html','.png','.ico'} for p in files),
            'Unexpected dist file, check for stale build output')
    files += [start,server] + [DATA/n for n in sorted(expected)]
    for path in files:
        require(not path.is_symlink() and path.resolve().is_relative_to(ROOT),'Unsafe asset path')
    return {p.relative_to(ROOT).as_posix():p for p in files}


def payload_hash(value):
    return sha(value) if isinstance(value,Path) else sha256(value).hexdigest()


def verify_archive(path, expected):
    with ZipFile(path) as z:
        names = z.namelist()
        require(len(names)==len(set(names)) and set(names)==set(expected['files'])|{MANIFEST},
                'Missing or duplicate ZIP entries')
        require(json.loads(z.read(MANIFEST))==expected,'Manifest differs from the verified release')
        for name,digest in expected['files'].items():
            # zipfile verifies the CRC on full entry reads.
            require(sha256(z.read(name)).hexdigest()==digest,f'Corrupted entry {name}')


def release_paths(revision=0):
    require(type(revision) is int and 0<=revision<=999999, 'Invalid revision number')
    suffix = f'_r{revision}' if revision else ''
    return ARCHIVE.with_stem(ARCHIVE.stem+suffix), OUT/f'package{suffix}.json'


def package(revision=0):
    archive, receipt = release_paths(revision)
    payload = assets()
    payload['HUONG_DAN.txt'] = GUIDE.replace('\n','\r\n').encode('utf-8-sig')
    payload['GIAY_PHEP.txt'] = notices().encode('utf-8-sig')
    manifest = dict(version='2.2',base_run='qmv1',run_id='qm21',port=PORT,
                    algorithm='SHA-256',files={k:payload_hash(v) for k,v in payload.items()})
    if revision:
        manifest['revision'] = revision
    if archive.exists():
        # Never overwrite an existing release, even with the same version.
        try:
            verify_archive(archive,manifest)
        except ValueError as exc:
            raise ValueError(f'{archive.name} differs. Use --revision with a fresh positive integer.') from exc
    else:
        with NamedTemporaryFile(dir=OUT,suffix='.zip.tmp',delete=False) as stream:
            tmp = Path(stream.name)
        try:
            with ZipFile(tmp,'w',compression=ZIP_DEFLATED,compresslevel=4) as z:
                for name,value in payload.items():
                    if isinstance(value,Path):
                        z.write(value,name)
                    else:
                        z.writestr(name,value)
                z.writestr(MANIFEST,json.dumps(manifest,indent=2,ensure_ascii=False))
            verify_archive(tmp,manifest)
            verify_originals()
            with archive.open('xb') as target, tmp.open('rb') as source:
                shutil.copyfileobj(source,target)
            require(sha(archive)==sha(tmp),'Archive copy failed')
        finally:
            tmp.unlink(missing_ok=True)
    verify_archive(archive,manifest)
    verify_originals()
    report = dict(version='2.2',archive=archive.name,sha256=sha(archive),bytes=archive.stat().st_size,
                  preserved=read(OUT/'before.json'),manifest=manifest)
    emit(receipt,report)
    print('V2.2 verified',archive, report['bytes'],'bytes SHA-256',report['sha256'])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision', type=int, default=0, help='Append _rN to a new release, N > 0')
    package(parser.parse_args().revision)

