"""Verify and stage an offline bundle. Copy only selected files; write the index last."""
from pathlib import Path
import pandas as pd
import argparse,shutil
from .export import read,write,digest

def stage(base,dest):
    folder=base/'web'
    ix=read(folder/'index.json')
    mf=read(base/'export.json')
    assert ix['run_id']==base.name
    for p,h in mf['files'].items():
        if digest(folder/p)!=h:raise ValueError('web checksum: '+p)
    fd=base/'forecast/predictions.parquet'
    df=pd.read_parquet(fd,columns=['session','idx','pred','y'],filters=[('model','=','LSTM-6'),('seed','=',42),('h','=',5)])
    worst=df.loc[(df.pred-df.y).abs().idxmax()]
    ix['outlier']=dict(session=worst.session,idx=int(worst.idx),pred=worst.pred,y=worst.y,model='LSTM-6',h=5,seed=42)
    rm=pd.read_csv(base/'recognition/metrics.csv')
    for obj in ix['recognition']:
        e=rm[(rm.unit=='event')&(rm.model==obj['model'])&(rm.driver==('pooled' if obj['driver']=='All' else obj['driver']))]
        if not e.empty:
            for name in ['missed','detected','false_alarms','delay_p90_s','covered_hours']:
                val=e.iloc[0][name]
                obj[name]=None if pd.isna(val) else float(val)
    dest.mkdir(exist_ok=True,parents=True)
    for file,h in mf['files'].items():
        if file=='index.json':continue
        target=dest/file
        if not target.exists() or digest(target)!=h:
            tmp=target.with_suffix('.writing')
            shutil.copyfile(folder/file,tmp)
            assert digest(tmp)==h
            tmp.replace(target)
    write(dest/'index.json',ix)
    write(base/'staged.json',dict(files=mf['files']|{'index.json':digest(dest/'index.json')},source=digest(Path(__file__))))
    print('Offline package',base.name,len(ix['sessions']),'sessions')
    print(ix['examples'][-3:],ix['outlier'])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--run-dir',type=Path,required=True)
    p.add_argument('--dest',type=Path,default=Path('website/public/data'))
    args=p.parse_args()
    stage(args.run_dir,args.dest)
