"""Keep the tested source alongside its outputs without shipping raw or scored data."""
from pathlib import Path
import argparse,hashlib,json,zipfile
from .download import digest

def snapshot(base, reference=None):
    project=Path(__file__).resolve().parents[1]
    patterns=['*.ps1','*.md','requirements.txt','.gitignore','src/*.py','tests/*.py','notebooks/*.ipynb',
              'website/*.py','website/*.ts','website/*.json','website/*.md','website/*.html',
              'website/tests/*.ts','website/src/**/*','website/public/*.svg']
    files=sorted({f for pat in patterns for f in project.glob(pat) if f.is_file()})
    src={f.relative_to(project).as_posix():digest(f) for f in files}
    manifest=json.loads(((reference or base)/'freeze.json').read_text(encoding='utf8'))['manifest']
    if reference is not None:
        plan=json.loads((base/'recognition/plan.json').read_text(encoding='utf8'))
        if (plan['base_hash']!=digest(reference/'freeze.json') or plan['software']!=src['src/et21.py']
                or plan['protocol']!=src['PROTOCOL_21.md']):
            raise RuntimeError('Supplementary model source mismatch')
    for name,h in manifest['source'].items():
        if src[name.replace(chr(92),'/')]!=h:
            raise RuntimeError('Frozen source mismatch: '+name)
    target=base/'source.zip'
    temp=base/'source.writing'
    with zipfile.ZipFile(temp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for path in src:
            z.write(project/path,path)
    with zipfile.ZipFile(temp) as z:
        assert not z.testzip()
        assert all(hashlib.sha256(z.read(p)).hexdigest()==h for p,h in src.items())
    temp.replace(target)
    (base/'source.json').write_text(json.dumps(dict(run_id=base.name,sha256=digest(target),files=src),
          ensure_ascii=False,indent=2),encoding='utf8')
    print(base.name,len(files),'files',target.stat().st_size,'bytes')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--run-dir',type=Path,required=True)
    p.add_argument('--reference',type=Path)
    args=p.parse_args()
    snapshot(args.run_dir,args.reference)
