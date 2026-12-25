"""Publish optional, verified lab results side by side with an unchanged V2 catalogue."""
from pathlib import Path
import argparse,json
import numpy as np
import pandas as pd
from .recognition import read_json,sha,write_json

MODELS=('RF','LR','ET','ET-hold')
DATA=Path('website/public/data')


def ticks(seconds):
    return int(round(10*seconds))


def streams(d):
    x=d.sort_values('idx')
    t=x.idx.to_numpy(dtype=int)
    y=x.pred.to_numpy(dtype=int)
    edges=np.r_[0,1+np.flatnonzero((np.diff(t)!=2)|(np.diff(y)!=0)|(np.diff(x.seg)!=0)),len(t)]
    result=[[int(t[a]),int(t[b-1])+2,int(y[a])] for a,b in zip(edges[:-1],edges[1:])]
    np.testing.assert_array_equal(np.concatenate([np.arange(a,b,2) for a,b,_ in result]),t)
    np.testing.assert_array_equal(np.concatenate([np.full((b-a)//2,v) for a,b,v in result]),y)
    return result


def scores_and_events(base,out):
    scores=[]
    cases={}
    for run,models in [(base,MODELS[:2]),(out,MODELS[2:])]:
        root=run/'recognition'
        files=read_json(root/'summary.json')['files']
        for name in ['events.csv','metrics.csv','metrics_per_class.csv','predictions.parquet']:
            assert sha(root/name)==files[name],name
        met=pd.read_csv(root/'metrics.csv')
        classes=pd.read_csv(root/'metrics_per_class.csv')
        ev=pd.read_csv(root/'events.csv')
        for r in met[met.model.isin(models)&(met.unit=='event')].itertuples():
            parts=classes[(classes.model==r.model)&(classes.driver==r.driver)&(classes.unit=='event')]
            details=parts[['label','support','tp','fp','fn','f1']].to_dict('records')
            assert parts.tp.sum()==r.detected and parts.fp.sum()==r.false_alarms
            scores.append(dict(model=r.model,driver='All' if r.driver=='pooled' else r.driver,
                f1=r.macro_f1,detected=int(r.detected),missed=int(r.missed),false_alarms=int(r.false_alarms),
                false_per_hour=r.false_alarms_per_hour,delay=r.delay_median_s if pd.notna(r.delay_median_s) else None,
                by_class=details))
        for r in ev[ev.model.isin(models)&ev.y.notna()].itertuples():
            a,b=ticks(r.start_s),ticks(r.end_s)
            key=(r.driver,r.session,a,b,int(r.y))
            obj=cases.setdefault(key,dict(driver=r.driver,session=r.session,start=a,end=b,label=int(r.y),matches={}))
            assert r.model not in obj['matches']
            match=None
            if r.status=='matched':
                lo,hi=ticks(r.pred_start_s),ticks(r.pred_end_s)
                assert r.pred==r.y and np.isclose((min(b,hi)-max(a,lo))/(max(b,hi)-min(a,lo)),r.iou)
                match=dict(start=lo,end=hi,iou=r.iou,delay=r.delay_s)
            else:
                assert r.status=='missed'
            obj['matches'][r.model]=match
    assert all(set(v['matches'])==set(MODELS) for v in cases.values())
    for r in scores:
        relevant=[v for v in cases.values() if r['driver'] in (v['driver'],'All')]
        assert r['detected']==sum(v['matches'][r['model']] is not None for v in relevant)
        assert len(relevant)==r['detected']+r['missed']
    return scores,[cases[k] for k in sorted(cases)]


def publish(base,out):
    latest=read_json(DATA/'index.json')
    assert latest['run_id']==base.name=='qmv1' and not latest['smoke'] and out.name=='qm21'
    staged=read_json(base/'staged.json')['files']
    assert all(sha(DATA/name)==h for name,h in staged.items())
    report=read_json(out/'verification.json')
    assert report['status']=='passed' and report['run_id']==out.name and report['reference_run']==base.name
    for run in [base,out]:
        for k,h in report['inputs'].items():
            if k.startswith(run.name+'/'):
                assert sha(run/k.split('/',1)[1])==h
    bands=out/'bands'
    b=read_json(bands/'SUCCESS.json')
    assert all(sha(bands/name)==h for name,h in b['hashes'].items())
    assert b['predictions']==read_json(base/'forecast/SUCCESS.json')['hashes']['predictions.parquet']
    coverage=pd.read_csv(bands/'by_label.csv')
    coverage['driver']=coverage.driver.replace('ALL','All')
    strata=coverage[['driver','h','label','n','hits','coverage']].to_dict('records')
    assert all(r['n']>0 and np.isclose(r['coverage'],r['hits']/r['n']) for r in strata)
    scores,events=scores_and_events(base,out)
    pred=pd.read_parquet(out/'recognition/predictions.parquet')
    data={}
    for (name,m),r in pred.groupby(['session','model']):
        data.setdefault(name,{})[m]=streams(r)
    assert set(data)=={s['session'] for s in latest['sessions']}
    assert all(set(r)==set(MODELS[2:]) for r in data.values())
    assert len(events)==sum(s['events'] for s in latest['sessions'])
    bundle=dict(base_run=base.name,run_id=out.name,bands=read_json(bands/'web.json'),by_label=strata,
                scores=scores,events=events,streams=data,sensitivity=report['macro_f1_by_iou'])
    file=out/'lab.json'
    body=json.dumps(bundle,separators=(',',':'),allow_nan=False).encode('utf8')
    file.write_bytes(body)
    assert read_json(file)==bundle
    temp=DATA/'lab.writing'
    temp.write_bytes(body)
    temp.replace(DATA/'lab.json')
    write_json(out/'web_check.json',dict(status='passed',base=base.name,run_id=out.name,sha256=sha(file),
        index_sha256=staged['index.json'],sessions=len(data),scores=len(scores),events=len(events),
        decoded_decisions=len(pred),bands=len(bundle['bands']),by_label=len(strata)))
    print('Lab verified and published',len(events),'events',len(data),'sessions',len(body),'bytes')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--base',type=Path,default=Path('results/qmv1'))
    p.add_argument('--out',type=Path,default=Path('results/qm21'))
    a=p.parse_args()
    publish(a.base,a.out)
