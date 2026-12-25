"""Supplementary causal event detectors. V2 scores remain immutable."""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import time
import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import ExtraTreesClassifier
from . import recognition as rc
from .freeze import freeze
from .recognition import read_json, write_json, sha

MODELS = ('ET','ET-hold')
THRESHOLDS = tuple(i/100 for i in range(15,61,5))
PARAMS = dict(n_estimators=240, max_depth=18, min_samples_leaf=6,
              max_features='sqrt', random_state=42, n_jobs=4)
AXES = list(rc.CHANNELS)
FEATURES = rc.FEATURES + [f'last_{a}' for a in AXES] + [
    f'{m}_{k}_{a}' for k in (4,10) for m in ('mean','std','absmean','contrast') for a in AXES]


def extract(frame):
    """Build samples before masking. No neighbouring rows from another trip or gap."""
    rows,_=rc.make_samples(frame, 'continuous')
    x=frame[AXES].to_numpy(dtype=float)
    if rows.empty:
        return pd.DataFrame(columns=[*rc.META,*FEATURES])
    end=np.searchsorted(frame.idx.to_numpy(), rows.idx.to_numpy())
    windows=x[end[:,None]+np.arange(-19,1)]
    last=[windows[:,-1,:]]
    for k in (4,10):
        recent=windows[:,-k:,:]
        avg=recent.mean(axis=1)
        last.extend([avg,recent.std(axis=1),np.abs(recent).mean(axis=1),
                     avg-windows[:,:-k,:].mean(axis=1)])
    extra=pd.DataFrame(np.column_stack(last),columns=FEATURES[len(rc.FEATURES):])
    return pd.concat([rows, extra], axis=1)


def weights(train):
    if train.empty or set(train.y)!={0,1,2,3}:
        raise ValueError('Thiếu lớp train, cần báo mức hỗ trợ trước khi áp dụng giao thức.')
    w=1/np.sqrt(train.groupby('driver').y.transform('size'))
    w=w/w.groupby(train.y).transform('sum')
    return (w/w.mean()).to_numpy()


def boundaries(rows):
    s=rows.session.to_numpy()
    return np.r_[True, (s[1:]!=s[:-1]) | (np.diff(rows.seg)!=0) | (np.diff(rows.idx)!=2)] if len(s) else np.array([],bool)


def decode(probs,reset,threshold,hold):
    """Score only the three event classes. At most two grace steps below the lower threshold."""
    if probs.shape!=(len(reset),4) or not np.isfinite(probs).all():
        raise ValueError('Invalid class probabilities')
    strongest=1+np.argmax(probs[:,1:],axis=1)
    candidates=np.where(probs[np.arange(len(reset)),strongest]>=threshold,strongest,0)
    if not hold:
        return candidates
    result=np.zeros(len(reset),dtype=np.int8)
    state=weak=0
    for i, new in enumerate(candidates):
        if reset[i]:
            state=weak=0
        if new:
            state=int(new)
            weak=0
        elif state:
            weak=0 if probs[i,state]>=threshold/2 else weak+1
            if weak>2:
                state=weak=0
        result[i]=state
    return result


def predict(model, rows):
    if list(model.classes_)!=[0,1,2,3]:
        raise ValueError('Missing class')
    return model.predict_proba(rows[FEATURES].to_numpy(dtype=np.float32))


def choose(rows,probs,fold):
    reset=boundaries(rows)
    trials=[]
    for name in MODELS:
        for threshold in THRESHOLDS:
            preds=decode(probs,reset,threshold,name=='ET-hold')
            truth,found,seconds=rc.event_streams(rows[list(rc.META)].assign(pred=preds))
            stats,_,_=rc.detection_metrics(truth,found,rc.TARGETS,seconds)
            trials.append(dict(fold=fold,model=name,threshold=threshold,selected=False,**stats))
    selected={}
    for name in MODELS:
        pool=[r for r in trials if r['model']==name and r['macro_f1'] is not None]
        best=max(pool,key=lambda r:(r['macro_f1'],-r['false_alarms'],r['threshold']))
        best['selected']=True
        selected[name]=best['threshold']
    return selected,trials


def prepare(base,folder):
    freeze(base,False)
    split=pd.read_csv(base/'audit/split.csv')
    inv=pd.read_csv(base/'audit/sessions.csv').dropna(subset=['driver'])
    if set(inv.session)!=set(split.session) or inv.session.duplicated().any():
        raise ValueError('Inventory inconsistency')
    folds={str(i):rc.fold_split(i) for i in range(1,6)}
    plan=dict(base=base.name, run_id=folder.parent.name, base_hash=sha(base/'freeze.json'),
              software=sha(Path(__file__)),protocol=sha(Path('PROTOCOL_21.md')),
              mode='continuous',smoke=False,splits=folds,features=FEATURES,params=PARAMS,
              thresholds=list(THRESHOLDS),models=list(MODELS),sklearn=sklearn.__version__)
    catalog=folder/'plan.json'
    if catalog.exists() and read_json(catalog)!=plan:
        raise ValueError('Changed experiment. Create a separate run ID.')
    if not catalog.exists():
        write_json(catalog,plan)
    return plan,inv


def checked(path,folder,signature):
    if not path.exists():
        return False
    obj=read_json(path)
    if obj['key']!=signature or any(not (folder/f).is_file() or sha(folder/f)!=h for f,h in obj['files'].items()):
        raise ValueError('Checksum mismatch. Preserve run for diagnosis: '+str(path))
    return True


def train(base,folder,plan,inv):
    key=sha(folder/'plan.json')
    if checked(folder/'lock.json',folder,key):
        print('Checked trained ET models and validation cache',flush=True)
        return
    if (folder/'opened.json').exists():
        raise ValueError('Cannot retrain after evaluation')
    # Validation uses all decisions of the labelled sessions, including their unknown regions.
    samples=pd.concat([extract(pd.read_parquet(base/'data'/(s+'.parquet')))
                       for s in inv.loc[inv.known_rows>0,'session']],ignore_index=True)

    def one(fold):
        path=folder/f'fold_{fold}.json'
        if checked(path,folder,key):
            return read_json(path)['trials']
        split=plan['splits'][str(fold)]
        fitting=samples[samples.driver.isin(split['train']) & (samples.y>=0)]
        val=samples[samples.driver.eq(split['validation'])]
        start=time.perf_counter()
        model=ExtraTreesClassifier(**PARAMS)
        model.fit(fitting[FEATURES].to_numpy(dtype=np.float32),fitting.y.to_numpy(),sample_weight=weights(fitting))
        prob=predict(model,val)
        selected,trials=choose(val,prob,fold)
        dest=folder/f'fold_{fold}.joblib'
        joblib.dump(model,dest,compress=1)
        support=fitting.groupby(['driver','y']).size().unstack(fill_value=0).to_dict(orient='index')
        write_json(path,dict(key=key,split=split,train_support=support,thresholds=selected,trials=trials,
                             files={dest.name:sha(dest)},seconds=time.perf_counter()-start))
        print('Validation complete',fold,selected,flush=True)
        return trials
    with ThreadPoolExecutor(max_workers=3) as pool:
        trials=[r for part in pool.map(one,range(1,6)) for r in part]
    rc.csv(folder/'validation.csv',trials)
    files=[folder/'plan.json',folder/'validation.csv',*sorted(folder.glob('fold_*.joblib')),*sorted(folder.glob('fold_*.json'))]
    if len(files)!=12 or sha(Path(__file__))!=plan['software'] or sha(Path('PROTOCOL_21.md'))!=plan['protocol']:
        raise ValueError('Not ready to lock')
    write_json(folder/'lock.json',dict(key=key,files={p.name:sha(p) for p in files},frozen_unix=time.time()))
    print('Frozen five folds',flush=True)


def infer(fold,base,folder,plan,inv):
    driver=plan['splits'][str(fold)]['test']
    model=joblib.load(folder/f'fold_{fold}.joblib')
    thresholds=read_json(folder/f'fold_{fold}.json')['thresholds']
    rows=pd.concat([extract(pd.read_parquet(base/'data'/(s+'.parquet')))
                    for s in inv.loc[inv.driver==driver,'session']],ignore_index=True)
    probs=predict(model,rows)
    reset=boundaries(rows)
    parts=[]
    for name in MODELS:
        threshold=thresholds[name]
        pred=decode(probs,reset,threshold,name=='ET-hold')
        data=rows[list(rc.META)].assign(pred=pred,scored=rows.y.ge(0),threshold=threshold,
            model=name,seed=42,fold=fold,run_id=plan['run_id'],partition='test',dataset='Q-Motion V1')
        data[['p0','p1','p2','p3']]=probs
        parts.append(data)
    print('Inferred',driver,len(rows),flush=True)
    return pd.concat(parts,ignore_index=True)


def report(folder,pred,plan):
    scores,classes,events,mats,averages=[],[],[],[],[]
    for name in MODELS:
        d=pred[pred.model==name]
        for fold,driver in [*enumerate(rc.DRIVERS,1),(0,'pooled')]:
            r=d if not fold else d[d.driver==driver]
            ctx=dict(run_id=plan['run_id'],dataset='Q-Motion V1',seed=42,partition='test',
                     model=name,driver=driver,fold=fold)
            valid=r[r.y>=0]
            stats,by_label,mat=rc.classify_metrics(valid.y,valid.pred,(0,1,2,3))
            scores.append(dict(**ctx,unit='window',**stats))
            classes.extend(dict(**ctx,unit='window',**z) for z in by_label)
            mats.extend(dict(**ctx,unit='window',y=a,pred=b,count=mat[a][b]) for a in range(4) for b in range(4))
            truth,found,seconds=rc.event_streams(r)
            stats,by_label,assignments=rc.detection_metrics(truth,found,rc.TARGETS,seconds)
            scores.append(dict(**ctx,unit='event',**stats))
            classes.extend(dict(**ctx,unit='event',**z) for z in by_label)
            if fold:
                events.extend(rc.event_rows(ctx,r,truth,found,assignments))
        for unit in ['window','event']:
            group=[v for v in scores if v['unit']==unit and v['model']==name and v['fold']]
            averages.append(dict(run_id=plan['run_id'],dataset='Q-Motion V1',seed=42,partition='test',
                model=name,unit=unit,drivers=len(group),support=sum(x['support'] for x in group),
                macro_f1=float(np.mean([x['macro_f1'] for x in group])),
                accuracy=float(np.mean([x['accuracy'] for x in group])) if unit=='window' else None))
    for key,rows in [('metrics',scores),('metrics_per_class',classes),('events',events),('confusion',mats),
                     ('scores_by_driver',averages)]:
        rc.csv(folder/(key+'.csv'),rows)


def run(base,out,phase):
    folder=out/'recognition'
    if base.resolve()==out.resolve():
        raise ValueError('Use a separate experiment folder')
    folder.mkdir(parents=True,exist_ok=True)
    plan,inv=prepare(base,folder)
    if phase!='test':
        train(base,folder,plan,inv)
    if phase=='train':
        return
    frozen=folder/'lock.json'
    if not checked(frozen,folder,sha(folder/'plan.json')):
        raise ValueError('Training not complete')
    signature=sha(frozen)
    if checked(folder/'summary.json',folder,signature):
        print('Checked evaluation cache',flush=True)
        return
    opened=folder/'opened.json'
    if not opened.exists():
        write_json(opened,dict(key=signature,opened_unix=time.time()))
    if read_json(opened)['key']!=signature:
        raise ValueError('Unexpected lock at first evaluation')
    with ThreadPoolExecutor(max_workers=2) as pool:
        pred=pd.concat(list(pool.map(lambda i:infer(i,base,folder,plan,inv),range(1,6))),ignore_index=True)
    if pred.duplicated(['model','session','seg','idx']).any():
        raise ValueError('Duplicate decisions')
    pred.to_parquet(folder/'predictions.parquet',compression='zstd',index=False)
    report(folder,pred,plan)
    files=['predictions.parquet','events.csv','confusion.csv','metrics.csv','metrics_per_class.csv',
           'scores_by_driver.csv','opened.json']
    write_json(folder/'summary.json',dict(key=signature,files={f:sha(folder/f) for f in files},rows=len(pred)))
    print('Scored',len(pred),'decisions',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--base',type=Path,default=Path('results/qmv1'))
    parser.add_argument('--out',type=Path,default=Path('results/qm21'))
    parser.add_argument('--phase',choices=['train','test','all'],default='all')
    args=parser.parse_args()
    run(args.base,args.out,args.phase)
