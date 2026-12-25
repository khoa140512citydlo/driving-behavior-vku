"""Kết xuất sổ tay độc lập từ các tài sản đã có trong dự án."""
import base64
import json
import re
from pathlib import Path
from du_lieu import ROOT, collect

HERE = Path(__file__).resolve().parent
FONT = ROOT / 'website/node_modules/@fontsource-variable/manrope'


def encode(path, mime):
    return "data:" + mime + ";base64," + base64.b64encode(path.read_bytes()).decode('ascii')


def font_css():
    css = (FONT / 'index.css').read_text('utf-8')
    for face in re.findall(r'@font-face\s*\{[^}]+\}', css):
        path = re.search(r'url\(\./([^)]+)\)', face)[1]
        if re.search(r'manrope-(latin|latin-ext|vietnamese)-wght-', path):
            yield face.replace('./' + path, encode(FONT / path, 'font/woff2'))


def build():
    data = collect()
    html = (HERE / 'man_hinh.html.in').read_text('utf-8')
    fonts = list(font_css())
    if len(fonts) != 3:
        raise ValueError('Thiếu phông Manrope tiếng Việt')
    for key, value in {
        'MARK': encode(ROOT / 'website/src/mark.svg', 'image/svg+xml'),
        'FONTS': '\n'.join(fonts),
        'LICENSE': (FONT/'LICENSE').read_text('utf-8'),
        'DATA': json.dumps(data, separators=(',', ':'), allow_nan=False).replace('<', '\\u003c'),
        'DRIVERS': str(data['drivers']), 'TRIPS': str(data['sessions']), 'LABELED': str(data['labeled'])
    }.items():
        html = html.replace('@@' + key + '@@', value)
    if '@@' in html:
        raise ValueError('Chưa điền đủ dữ liệu')
    (HERE / 'TRINH_BAY_THU.html').write_text(html, encoding='utf-8')


if __name__ == '__main__':
    build()
