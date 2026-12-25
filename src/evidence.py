"""Post-estimation teaching cases and source checks. No fitting or selection."""
from pathlib import Path
import argparse, zipfile, json
import numpy as np
import pandas as pd
from .ingest import DEST,CHANNELS,RAW_NAMES,read, micro,text_json
from .export import read as load

def check_units(root):
    out=[]
    with zipfile.ZipFile(DEST) as z:
        inv=pd.read_csv(root/'audit/sessions.csv',dtype={'smc':str}).dropna(subset='driver')
        for r in inv[inv.known_rows.gt(0)].itertuples():
            ref=read(z,'data/processed_data/'+r.folder+'/'+r.ref_file,
                     ['timestamp','acc_x','gyr_z','event','driving_behaviour'])
            frame=pd.read_parquet(root/'data'/(r.session+'.parquet'))
            us=int(np.datetime64(r.start_time,'us').astype(int))
            matched=pd.merge_asof(pd.DataFrame({'u':us+frame.idx*100000}),ref.assign(u=micro(ref)),on='u',
                                  direction='backward',tolerance=50_000)
            label=matched.event.map({'braking':2,'acceleration':1,'curve':3}).fillna(-1).astype(int)
            label[(matched.event=='None')&(matched.driving_behaviour=='normal')]=0
            assert label.eq(frame.label).all()
            rec=dict(session=r.session,ticks=len(frame),raw_gyr_unit='rad/s',processed_gyr_unit='deg/s',
                     ratio=matched.gyr_z.std()/frame.raw_gyro_z.std(),alignment_mismatches=int((label!=frame.label).sum()))
            for k,v in [('acc_x','raw_acc_x'),('gyr_z','raw_gyro_z')]:
                cc={lag:matched[k].corr(frame[v].shift(lag)) for lag in range(-10,11)}
                rec[k+'_corr0']=cc[0]
                rec[k+'_peak_lag_ticks']=max(cc,key=cc.get)
            out.append(rec)
    pd.DataFrame(out).to_csv(root/'audit/alignment_check.csv',index=False)

def coverage(root):
    s=pd.read_csv(root/'audit/sessions.csv')
    rc=pd.read_csv(root/'recognition/metrics.csv')
    fc=pd.read_csv(root/'forecast/summary.csv')
    rows=[]
    for driver,v in s.dropna(subset=['driver']).groupby('driver'):
        hours=rc.loc[(rc.driver==driver)&(rc.unit=='event')&(rc.model=='RF'),'covered_hours']
        d=fc[(fc.scope=='driver')&(fc.model=='Persistence')&(fc.driver==driver)]
        rows.append(dict(driver=driver,sessions=len(v),raw_overlap_minutes=v.duration_s.sum()/60,
            valid_ticks=int(v.points.sum()),valid_minutes=v.points.sum()/600,
            sessions_with_labels=int((v.known_rows>0).sum()),known_minutes=v.known_rows.sum()/600,
            events_acceleration=int(v.class_1.sum()),events_braking=int(v.class_2.sum()),events_curve=int(v.class_3.sum()),
            scored_minutes=hours.iloc[0]*60 if len(hours) else None,
            **{'origins_'+str(r.h)+'_steps':int(r.n) for r in d.itertuples()}))
    pd.DataFrame(rows).to_csv(root/'audit/coverage_by_driver.csv',index=False)
    s[s.excluded.notna()][['session','date','scenario','folder','excluded']].to_csv(
        root/'audit/exclusions.csv',index=False,encoding='utf-8-sig')
    labels=[]
    for a in s.dropna(subset=['driver']).itertuples():
        x=pd.read_parquet(root/'data'/(a.session+'.parquet'), columns=['label','event_source','rule'])
        labels.append(x.value_counts(dropna=False).rename('ticks').reset_index().assign(session=a.session,driver=a.driver))
    pd.concat(labels,ignore_index=True).to_csv(root/'audit/label_comparison.csv',index=False)

def lesson(root):
    data=load(root/'web/index.json')
    eg=next(x for x in data['examples'] if x['kind']=='brake')
    s=eg['session']
    idx=eg['idx']
    path=root/'lessons'
    path.mkdir(exist_ok=True)
    signals=pd.read_parquet(root/'data'/(s+'.parquet')).set_index('idx',drop=False)
    details=load(root/'audit'/(s+'.json'))
    pos=signals.loc[idx]
    forecast=pd.read_parquet(root/'forecast/predictions.parquet',filters=[('session','=',s),('idx','=',idx)])
    pred=pd.read_parquet(root/'recognition/predictions.parquet',filters=[('session','=',s),('idx','=',idx)])
    approx=forecast[forecast.seed.isin([0,42])].copy()
    approx['error']=approx.pred-approx.y
    approx['abs_error']=abs(approx.error)
    approx['squared_error']=approx.error**2
    assert np.allclose(approx[approx.model=='Persistence'].pred,pos.acc_x)
    np.testing.assert_allclose(signals.loc[approx.target_idx].acc_x,approx.y)
    approx.sort_values(['h','model']).to_csv(path/'braking_forecasts.csv',index=False)
    pred.to_csv(path/'braking_recognition.csv',index=False)
    window=signals.loc[idx-49:idx,['idx','t','source_us',*RAW_NAMES,*CHANNELS,'label']]
    assert len(window)==50 and window.source_us.max()<=idx*100000
    window.to_csv(path/'braking_window.csv',index=False)
    results=pd.read_csv(root/'recognition/events.csv')
    rows=results[(results.session==s)&(results.model=='RF')&(results.status=='matched')&
                 (results.start_s<=idx/10)&(results.end_s>idx/10)&(results.y==2)]
    a=rows.iloc[0]
    length=min(a.end_s,a.pred_end_s)-max(a.start_s,a.pred_start_s)
    union=max(a.end_s,a.pred_end_s)-min(a.start_s,a.pred_start_s)
    assert np.isclose(length/union,a.iou)
    text_json(path/'braking.json',dict(run_id=root.name,session=s,driver=details['driver'],example=eg,
               origin_s=idx/10,latest_input_s=int(pos.source_us)/1e6,source_path='data/original_data/'+details['folder']+'/acc_'+details['smc']+'_SMC.csv',
               recognition_range=[(idx-19)/10,idx/10],forecast_range=[(idx-49)/10,idx/10],
               event=[a.start_s,a.end_s],announced_s=a.detected_s,predicted_event=[a.pred_start_s,a.pred_end_s],
               intersection=length,union=union,iou=length/union,delay_s=a.delay_s))
    paired=pd.read_csv(root/'forecast/metrics.csv').query("scope=='driver' and model in ['LSTM-1','LSTM-6']")
    table=paired.pivot(index=['driver','seed','h'],columns='model',values=['mae','rmse'])
    for err in ['mae','rmse']:
        table[err,'six_minus_one']=table[err,'LSTM-6']-table[err,'LSTM-1']
    table.columns=[a+'_'+b for a,b in table.columns]
    table.reset_index().to_csv(path/'paired_seeds.csv',index=False)
    print('Evidence:',s,idx)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--run-dir',type=Path,required=True)
    root=p.parse_args().run_dir
    coverage(root)
    check_units(root)
    lesson(root)
