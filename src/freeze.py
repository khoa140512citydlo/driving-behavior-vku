"""One immutable hand-off from both training branches to final evaluation."""
import argparse,datetime,json
from pathlib import Path
import pandas as pd
from .download import digest,SHA
from .ingest import text_json

def freeze(base,smoke=False):
    paths=['audit/verified.json','audit/sessions.csv','audit/events.csv','audit/split.csv',
           'forecast/frozen.json','recognition/lock.json']
    def read(p):return json.loads((base/p).read_text(encoding='utf8'))
    meta=read(paths[0])
    assert not meta['preview'] and meta['source']==SHA
    for name,key in meta['sessions'].items():
        assert digest(base/'data'/(name+'.parquet'))==key
    assert {f.stem for f in (base/'data').glob('*.parquet')}==set(meta['sessions'])
    sets=pd.read_csv(base/'audit/split.csv')
    assert len(sets)==len(meta['sessions'])*5
    assert not sets.duplicated(['fold','session']).any()
    for fold,df in sets.groupby('fold'):
        assert df.groupby('driver').partition.nunique().eq(1).all()
        assert set(df[df.partition=='test'].driver)=={f'D{fold}'}
        assert set(df[df.partition=='val'].driver)=={f'D{fold%5+1}'}
        assert df[df.partition=='train'].driver.nunique()==3
    trained=read(paths[-2])
    labels=read(paths[-1])
    assert trained['run_id']==labels['run_id']==base.name
    assert trained['smoke']==smoke and len(labels['folds'])==(1 if smoke else 5)
    assert len(list((base/'forecast').glob('fold*/complete.json')))==len(labels['folds'])
    for root,checks in [('forecast',trained['hashes']),('recognition',labels['files'])]:
        for f,sha in checks.items():
            assert digest(base/root/f)==sha,f
    code=['ingest','forecast','fc_core','fc_neural','fc_eval','recognition']
    manifest=dict(run_id=base.name,scope='validation' if smoke else 'out_of_fold',
        inputs={p:digest(base/p) for p in paths},source={str(f):digest(f) for f in
              [Path('PROTOCOL.md'),Path('requirements.txt'),*[Path('src')/(n+'.py') for n in code]]})
    dest=base/'freeze.json'
    if dest.exists():
        old=read('freeze.json')
        assert old['manifest']==manifest,'Changed data or code. Use a new RunId.'
    else:
        if not smoke:
            assert not (base/'recognition/opened.json').exists()
            assert not (base/'forecast/predictions.parquet').exists()
        text_json(dest,dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),manifest=manifest))
    print('Verified',dest,digest(dest))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--run-dir',type=Path,required=True)
    p.add_argument('--smoke',action='store_true')
    args=p.parse_args()
    freeze(args.run_dir,args.smoke)
