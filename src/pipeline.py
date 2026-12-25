"""Restartable local experiment. All steps operate exclusively inside the V2 root."""
import sys, os, argparse, time, subprocess, json, re, shutil
from datetime import datetime, timezone
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from .download import digest, download, DEST, SHA

def read(p):
    return json.loads(p.read_text(encoding='utf8'))

def save(p, obj):
    temp=p.with_suffix('.writing')
    temp.write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf8')
    temp.replace(p)

def hashes(files):return {str(p):digest(p) for p in files}

def run(smoke,resume,run_id):
    root=Path(__file__).resolve().parents[1]
    os.chdir(root)
    records=Path('results')
    records.mkdir(exist_ok=True)
    latest=records/('latest_smoke.txt' if smoke else 'latest_full.txt')
    if not run_id:
        if resume: run_id=latest.read_text().strip() if latest.exists() else ('smoke' if smoke else 'qmv1')
        else: run_id=('smoke_' if smoke else 'full_')+datetime.now().strftime('%Y%m%d_%H%M%S')
    if not re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_-]{0,48}',run_id):raise ValueError('Invalid run ID')
    base=records/run_id
    if base.exists() and not resume:raise ValueError('Use -Resume for an existing run or a new -RunId')
    base.mkdir(exist_ok=True)
    if (base/'forecast/plan.json').exists() and read(base/'forecast/plan.json')['smoke']!=smoke:
        raise ValueError('Smoke/full mismatch')
    print('Run:',run_id,'smoke' if smoke else 'full',flush=True)
    latest.write_text(run_id)
    checkpoint=base/'pipeline.json'
    old=read(checkpoint) if checkpoint.exists() else {}
    code=hashes([Path('src')/(f+'.py') for f in ['ingest','fc_core','fc_neural','forecast','fc_eval','recognition']]+[Path('requirements.txt'),Path('PROTOCOL.md')])
    if old and (old['code']!=code or old['smoke']!=smoke):raise ValueError('Model/data code changed. Start a new run.')
    if (base/'freeze.json').exists():
        for fn,h in read(base/'freeze.json')['manifest']['source'].items():
            if digest(Path(fn))!=h:raise ValueError('Frozen code changed. Use new run: '+fn)
    state=dict(run_id=run_id,code=code,smoke=smoke,archive=SHA,stages=old.get('stages',{}))
    save(checkpoint,state)
    dev=['--smoke'] if smoke else []
    def step(name,*args):
        cmd=[sys.executable,'-X','utf8','-m','src.'+name,'--run-dir',str(base),*args]
        label=name+('_'+args[1] if args and args[0]=='--phase' else '')
        t=time.perf_counter()
        print('>',label,' '.join(args),flush=True)
        with (base/(label+'.log')).open('a',encoding='utf8') as log:
            log.write('\n'+datetime.now(timezone.utc).isoformat()+' '+str(cmd[3:])+'\n')
            log.flush()
            task=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
        if task.returncode:
            print((base/(label+'.log')).read_text(encoding='utf8')[-1400:])
            raise RuntimeError('See '+label+'.log')
        return round(time.perf_counter()-t,2)
    def mark(stage,value):
        state['stages'][stage]=value
        state['updated']=datetime.now(timezone.utc).isoformat()
        save(checkpoint,state)
    if not DEST.exists():download()
    if (base/'freeze.json').exists():
        if digest(DEST)!=SHA:raise ValueError('Dataset digest mismatch')
        step('freeze',*dev)
        mark('data','existing frozen inputs verified')
    else:
        mark('data',step('ingest'))
    from .ingest import CODE
    meta=read(base/'audit/verified.json')
    if meta['code']!=CODE or meta['source']!=SHA or meta['preview']:raise ValueError('Invalid inputs')
    if (base/'audit/sessions.csv').stat().st_size<500:raise ValueError('Missing sessions')
    analysis_key=hashes([Path('src/analysis.py'),base/'audit/verified.json'])
    ana=base/'analysis'
    def analysis():
        previous=state.get('stages',{}).get('analysis',{})
        if previous.get('key')==analysis_key and all(Path(f).exists() and digest(Path(f))==h for f,h in previous['files'].items()):
            return previous
        step('analysis',*dev)
        return dict(key=analysis_key,files=hashes(ana.glob('*.*')))
    with ThreadPoolExecutor(max_workers=3) as pool:
        charts=pool.submit(analysis)
        rec=pool.submit(step,'recognition','--phase','train','--mode','continuous',*dev)
        fc=pool.submit(step,'forecast','--phase','train',*dev)
        mark('training',[rec.result(),fc.result()])
        mark('analysis',charts.result())
        mark('freeze',step('freeze',*dev))
        rec=pool.submit(step,'recognition','--phase','test','--mode','continuous',*dev)
        fc=pool.submit(step,'forecast','--phase','test',*dev)
        mark('evaluation',[rec.result(),fc.result()])
        qa=pool.submit(step,'rc_verify')
        qb=pool.submit(step,'fc_verify')
        qc=pool.submit(step,'fc_cases')
        mark('verify',[qa.result(),qb.result(),qc.result()])
    package=base/'web'
    input_hash=hashes([base/'forecast/SUCCESS.json',base/'recognition/summary.json',ana/'panels.json',Path('src/export.py'),base/'audit/sessions.csv'])
    def export_valid():
        if not (base/'export.json').exists():return False
        return all((package/k).exists() and digest(package/k)==v for k,v in read(base/'export.json')['files'].items())
    if state['stages'].get('export')!=input_hash or not export_valid():
        step('export','--dest',str(package),*dev)
    mark('export',input_hash)
    # Smoke cannot replace the main dashboard with a validation-only example.
    target=Path('website/public/data')
    if smoke and (target/'index.json').exists() and not read(target/'index.json')['smoke']:
        target=base/'demo'
    step('stage','--dest',str(target))
    mark('evidence',step('evidence'))
    mark('validation',step('validate','--dest',str(target)))
    mark('source',step('snapshot'))
    mark('local_data',str(target))
    print('Verified local data:',target,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--run-id')
    p.add_argument('--smoke',action='store_true')
    p.add_argument('--resume',action='store_true')
    a=p.parse_args()
    run(a.smoke,a.resume,a.run_id)
