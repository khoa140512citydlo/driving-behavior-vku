"""Export compact per-session, time-consistent artifacts; predictions are at ORIGIN ticks."""
from __future__ import annotations
import argparse, json, os
from pathlib import Path
import pandas as pd
import numpy as np
from .ingest import CHANNELS,RAW_NAMES,events
from .download import digest

def write(p,obj):
    tmp=p.with_suffix('.writing')
    with tmp.open('w',encoding='utf8') as out:
        json.dump(obj,out,ensure_ascii=False,allow_nan=False,separators=(',',':'))
    tmp.replace(p)

def read(p):return json.loads(p.read_text(encoding='utf8'))

def metrics(fc):
    tables=[]
    for name in ['metrics','event_metrics','scenario_metrics']:
        d=pd.read_csv(fc/(name+'.csv'))
        d.loc[d.scope=='macro','driver']='Mean'
        d.loc[d.scope=='pooled','driver']='All'
        if 'label' not in d:d['label']=-2
        if 'scenario' not in d:d['scenario']='All'
        tables.extend(d.rename(columns={'gain_pct':'gain'})[['driver','model','seed','n','mae','rmse','gain','label','scenario','h']].to_dict('records'))
    return tables

def scores(rc):
    d=pd.read_csv(rc/'metrics.csv')
    mat=pd.read_csv(rc/'confusion.csv')
    out=[]
    for r in d.loc[d.unit.isin(['window','segment'])].itertuples():
        one=mat[(mat.model==r.model)&(mat.driver==r.driver)&(mat.unit==r.unit)]
        cm=np.zeros((4,4),dtype=int)
        cm[one.y.astype(int),one.pred.astype(int)]=one['count']
        assert cm.sum()==r.support
        row=dict(driver='All' if r.driver=='pooled' else r.driver,model=r.model,accuracy=r.accuracy,
                 macro_f1=r.macro_f1,cm=cm.tolist())
        event=d[(d.driver==r.driver)&(d.unit=='event')&(d.model==r.model)]
        if len(event):
            e=event.iloc[0]
            row.update(event_f1=e.macro_f1,false_per_hour=e.false_alarms_per_hour,delay=e.delay_median_s)
        out.append({k:(None if isinstance(v,float) and not np.isfinite(v) else v) for k,v in row.items()})
    return out

def examples(df,data,reference):
    t=df[df.scored & (df.y>=0)].sort_values(['session','idx'])
    sample=t.groupby(['model','driver','y','pred']).head(1)
    output=[]
    def add(kind,e):
        row=data[e.session].loc[e.idx]
        output.append(dict(kind=kind,session=e.session,model=e.model,idx=int(e.idx),y=int(e.y),
                           pred=int(e.pred),raw=float(row.raw_acc_x),filtered=float(row.acc_x)))
    for e in sample.itertuples():add('confusion',e)
    e=t[(t.model=='RF')&(t.idx>=100)&t.y.gt(0)]
    e=e[[i+20 in data[s].index for s,i in zip(e.session,e.idx)]]
    ref=reference[(reference.model=='RF') & reference.session.isin(e.session)].sort_values(['session','start_s'])
    def match_tick(status,mask,default):
        for row in ref[(ref.status==status)&mask].itertuples():
            tick=row.detected_s if status=='matched' else (row.start_s+row.end_s)/2
            g=e[(e.session==row.session)&(e.y==row.y)&(e.idx>=row.start_s*10)&(e.idx<row.end_s*10)]
            g=g[g.pred==row.y] if status=='matched' else g[g.pred!=row.y]
            if not g.empty:
                return g.loc[[(g.idx-tick*10).abs().idxmin()]]
        return default
    brake=match_tick('matched',ref.y.eq(2),e[e.y.eq(2)&e.pred.eq(2)])
    error=match_tick('missed',ref.y.eq(2),e[e.y!=e.pred])
    for kind,p in [('brake',brake),('error',error),('correct',e[e.y==e.pred])]:
        if p.empty and kind=='brake':p=e[e.y.eq(2)]
        if len(p):add(kind,p.iloc[0])
    return output

def write_session(dest,base,s,d,pred,rec):
    assert d.index.is_unique
    conf={}
    for (m,seed,h),g in pred.groupby(['model','seed','h']):
        assert (g.target_idx-g.idx==h).all()
        ix=d.index.get_indexer(g.idx)
        assert ix.min()>=0
        a=np.full(len(d),np.nan)
        a[ix]=g.pred
        conf[f'{m}:{seed}:{h}']=np.where(np.isnan(a),None,a.round(7)).tolist()
    y={}
    for m,g in rec.groupby('model'):
        ix=d.index.get_indexer(g.idx)
        assert ix.min()>=0
        a=np.full(len(d),-1,dtype=int)
        a[ix]=g.pred
        y[m]=a.tolist()
    ref=events(d.reset_index(drop=True))
    write(dest/(s+'.json'),dict(session=s,run_id=base.name,idx=d.idx.tolist(),
         signals=d[CHANNELS].to_numpy().T.round(7).tolist(),raw=d[RAW_NAMES].to_numpy().T.round(7).tolist(),
         label=d.label.tolist(),forecast=conf,pred=y,events=ref[['start','end','label']].to_dict('records')))
    return [0]+[int((ref.label==k).sum()) for k in (1,2,3)]

def run(base,dest,smoke):
    dest.mkdir(exist_ok=True,parents=True)
    fc,rc=base/'forecast',base/'recognition'
    f=pd.read_parquet(fc/'predictions.parquet',columns=['driver','fold','session','partition','idx','model','seed','h','target_idx','pred'])
    r=pd.read_parquet(rc/'predictions.parquet')
    if not smoke:
        for df in [f,r]:
            assert all(df.driver==('D'+df.fold.astype(str)))
            assert df.driver.nunique()==5
    assert r.run_id.eq(base.name).all()
    a=pd.read_csv(base/'audit/sessions.csv')
    valid=a[a.driver.notna()]
    if smoke:valid=valid[valid.driver=='D2']
    assert set(f.session).issubset(set(valid.session))
    assert smoke or set(f.session)==set(valid.session)
    frames={s:pd.read_parquet(base/'data'/(s+'.parquet')).set_index('idx',drop=False) for s in valid.session}
    fg,rg=f.groupby('session',sort=False).indices,r.groupby('session',sort=False).indices
    entries=[]
    for row in valid.itertuples():
        s=row.session
        cs=write_session(dest,base,s,frames[s],f.iloc[fg.get(s,[])],r.iloc[rg.get(s,[])])
        entries.append(dict(session=s,driver=row.driver,scenario=row.scenario,duration=row.duration_s,points=int(row.points),
                            annotated=row.known_rows>0,events=sum(cs),labelCounts=cs,
                            knownRows=int(row.known_rows),forecastAvailable=s in fg))
    ref=pd.read_csv(rc/'events.csv')
    ex=examples(r[r.session.isin(fg)],frames,ref) if smoke else examples(r,frames,ref)
    if smoke:
        ex += [q for q in examples(r,frames,ref) if q['kind']=='confusion']
    panels=read(base/'analysis/panels.json')
    panels=[p for p in panels if p['fold']==1] if smoke else panels
    # Include one representative per driver and directly annotated profiles in initial load.
    chosen=set(a[a.known_rows.gt(0)].session) | set(valid.groupby('driver').session.first())
    charts=[p for p in panels if p['session'] in chosen] or panels[:1]
    q=dict(total=len(a) if not smoke else len(valid),rawHours=valid.duration_s.sum()/3600,validHours=valid.points.sum()/36000,
           labelHours=valid.known_rows.sum()/36000,excluded=[x.session+' · '+x.excluded for x in a[a.driver.isna()].itertuples()] if not smoke else [])
    obj=dict(run_id=base.name,smoke=smoke,mode='continuous',sessions=entries,quality=q,examples=ex,
             analysis=charts,forecast=metrics(fc),recognition=scores(rc))
    write(dest/'index.json',obj)
    write(base/'export.json',dict(files={p.name:digest(p) for p in [dest/'index.json']+[dest/(s+'.json') for s in frames]},
           inputs={str(p):digest(p) for p in [rc/'predictions.parquet',fc/'predictions.parquet',base/'analysis/panels.json']}))
    print('Export',base.name,len(entries),'sessions',len(charts),'panels',len(ex),'examples')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--run-dir',type=Path,required=True)
    p.add_argument('--dest',type=Path,default=Path('website/public/data'))
    p.add_argument('--smoke',action='store_true')
    args=p.parse_args()
    run(args.run_dir,args.dest,args.smoke)
