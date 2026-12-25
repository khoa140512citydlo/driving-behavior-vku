"""Q-Motion v1, resumable HTTP ranges with an authoritative whole-file digest."""
import concurrent.futures as pool
import hashlib, time, json, urllib.request, threading
from pathlib import Path

SIZE = 5052927416
SHA = 'fa739372d427929dc94d86a7ae0bf84d85bf9613aa3c891034702db8468c8121'
URL = 'https://data.mendeley.com/public-files/datasets/p5376m6xfc/files/f79f5f9e-f6ec-44b6-8ac3-4d496d43b356/file_downloaded'
DEST=Path('data/raw/data.zip')
CHUNK=16*1024*1024
def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def download():
    DEST.parent.mkdir(parents=True,exist_ok=True)
    if DEST.exists():
        if DEST.stat().st_size==SIZE and digest(DEST)==SHA:
            print('SHA256 OK', SHA)
            return
        raise ValueError('Existing archive SHA mismatch, preserve it for inspection')
    partial=DEST.with_suffix('.partial')
    idx=DEST.with_suffix('.progress.json')
    done=json.loads(idx.read_text()) if idx.exists() and partial.exists() else {}
    if not partial.exists():
        with partial.open('wb') as f: f.truncate(SIZE)
    blocks=list(range(0,SIZE,CHUNK))
    with partial.open('rb') as f:
        for key in list(done):
            f.seek(int(key))
            if hashlib.sha256(f.read(CHUNK)).hexdigest()!=done[key]: del done[key]
    def get(url,a,b):
        return urllib.request.urlopen(urllib.request.Request(url, headers={'Range':f'bytes={a}-{b}','User-Agent':'QMotion-Research/1.0'}),timeout=80)
    with get(URL,0,1) as f:
        assert f.status==206
        direct=f.url
    lock=threading.Lock()
    start=time.perf_counter()
    initial=len(done)
    def handle(i):
        if str(i) in done:return
        end=min(i+CHUNK,SIZE)-1
        for k in range(8):
            try:
                with get(direct if k<3 else URL,i,end) as f:
                    if f.status!=206 or f.headers.get('Content-Range')!=f'bytes {i}-{end}/{SIZE}':raise ValueError('range refused')
                    data=f.read(end-i+1)
                    if len(data)!=end-i+1:raise IOError('truncated')
                with partial.open('r+b') as f:
                    f.seek(i)
                    f.write(data)
                break
            except Exception as exc:
                print(i,k,type(exc).__name__,str(exc)[:70],flush=True)
                if k==7:raise
                time.sleep(min(30,2**k))
        with lock:
            done[str(i)]=hashlib.sha256(data).hexdigest()
            temp=idx.with_suffix('.tmp')
            temp.write_text(json.dumps(done))
            temp.replace(idx)
            if len(done)%8==0 or len(done)==len(blocks):
                print(f'{len(done)}/{len(blocks)} {(len(done)-initial)*CHUNK/1e6/(time.perf_counter()-start):.1f} MB/s',flush=True)
    # Request the directory first for early inspection. No extraction until verified.
    with pool.ThreadPoolExecutor(max_workers=6) as p:
        list(p.map(handle, [blocks[-1],*blocks[:-1]]))
    if digest(partial)!=SHA: raise ValueError('SHA256 failed')
    partial.replace(DEST)
    print('SHA256 OK',SHA,flush=True)
if __name__=='__main__': download()
