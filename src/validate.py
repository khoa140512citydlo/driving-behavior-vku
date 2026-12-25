"""Recompute the link from UI files to held-out observations, decisions and forecasts."""
from pathlib import Path
from collections import Counter
import json,argparse
import numpy as np
import pandas as pd
from .export import read, write, digest
from .ingest import CHANNELS,RAW_NAMES,events

def audit(b,folder):
    manifest=read(b/'staged.json')
    for name,sha in manifest['files'].items():assert digest(folder/name)==sha,name
    index=read(folder/'index.json')
    assert index['run_id']==b.name
    assert read(b/'forecast/qa.json')['status']=='verified'
    assert read(b/'recognition/verification/checks.json')['status']=='passed'
    d=read(b/'forecast/qa/perturbation.json')
    assert d['status']=='verified' and max(v['max_prediction_change'] for v in d['cases'])<=1e-8
    rc=pd.read_parquet(b/'recognition/predictions.parquet',columns=['session','idx','model','pred','y','scored'])
    fc=pd.read_parquet(b/'forecast/predictions.parquet',columns=['session','idx','model','seed','h','pred','y','target_idx'])
    fg=fc.groupby('session',sort=False).indices
    rg=rc.groupby('session',sort=False).indices
    count=Counter()
    for item in index['sessions']:
        s=item['session']
        frame=pd.read_parquet(b/'data'/(s+'.parquet')).set_index('idx',drop=False)
        row=read(folder/(s+'.json'))
        assert row['session']==s and row['run_id']==b.name
        assert frame.idx.tolist()==row['idx'] and row['label']==frame.label.tolist()
        assert row['events']==events(frame.reset_index(drop=True))[['start','end','label']].to_dict('records')
        for key,channels in [('signals',CHANNELS),('raw',RAW_NAMES)]:
            np.testing.assert_allclose(frame[channels].values.T,row[key],rtol=0,atol=5.1e-8)
        for ex in (e for e in index['examples'] if e['session']==s):
            i=frame.index.get_loc(ex['idx'])
            assert row['label'][i]==ex['y'] and row['pred'][ex['model']][i]==ex['pred']
            count['examples']+=1
        for model,rr in rc.iloc[rg.get(s,[])].groupby('model'):
            expected=np.full(len(frame),-1)
            expected[frame.index.get_indexer(rr.idx)]=rr.pred
            np.testing.assert_array_equal(expected,row['pred'][model])
            count['decisions']+=len(rr)
        for (model,seed,h),g in fc.iloc[fg.get(s,[])].groupby(['model','seed','h']):
            v=np.array(row['forecast'][f'{model}:{seed}:{h}'],dtype=float)
            pos=frame.index.get_indexer(g.idx)
            assert min(pos)>=0 and np.isfinite(v).sum()==len(g)
            np.testing.assert_allclose(v[pos],g.pred,rtol=0,atol=5.1e-8)
            np.testing.assert_array_equal(g.idx+h,g.target_idx)
            np.testing.assert_allclose(g.y,frame.loc[g.target_idx,'acc_x'],rtol=0,atol=1e-10)
            count['predictions']+=len(g)
        count['sessions']+=1
    assert count['predictions']==len(fc) and count['decisions']==len(rc)
    assert count['examples']==len(index['examples'])
    forecast={}
    for name in ['metrics','event_metrics','scenario_metrics']:
        for t in pd.read_csv(b/f'forecast/{name}.csv').itertuples():
            driver={'macro':'Mean','pooled':'All'}.get(t.scope,t.driver)
            key=(t.model,t.seed,t.h,driver,getattr(t,'scenario','All'),getattr(t,'label',-2))
            forecast[key]=(t.mae,t.rmse,t.gain_pct,t.n)
    assert len(index['forecast'])==len(forecast)
    for m in index['forecast']:
        key=tuple(m[k] for k in ('model','seed','h','driver','scenario','label'))
        np.testing.assert_allclose([m[k] for k in ('mae','rmse','gain','n')],forecast[key],atol=1e-10)
    for m in index['recognition']:
        rows=rc[(rc.model==m['model'])&rc.scored]
        if m['driver']!='All':rows=rows[rows.session.isin([s['session'] for s in index['sessions'] if s['driver']==m['driver']])]
        cm=np.bincount((rows.y*4+rows.pred).astype(int),minlength=16).reshape(4,4)
        np.testing.assert_array_equal(cm,m['cm'])
        assert abs(cm.trace()/cm.sum()-m['accuracy'])<1e-10
    result=dict(status='passed',run_id=b.name,scope='validation' if index['smoke'] else 'test',
       **count,metric_rows=len(index['forecast']),confusion_matrices=len(index['recognition']),
       max_rounding_tolerance=5.1e-8,index_sha256=digest(folder/'index.json'))
    write(b/'website_verification.json',result)
    print(result)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--run-dir',type=Path,required=True)
    p.add_argument('--dest',type=Path,default=Path('website/public/data'))
    args=p.parse_args()
    audit(args.run_dir,args.dest)
