"""V2.2-only exporter. No inference, no edits to the qmv1/qm21 runs."""
from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import file_digest
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT/'website'
DATA = WEB/'public/data'
BASE, LAB, OUT = (ROOT/'results'/v for v in ('qmv1','qm21','v22'))
SESSION = '20240730_Aggressive_ami_db_2_46680'
ARCHIVES = {'DrivingBehaviorV2_Offline.zip','DrivingBehaviorV2_1_Offline.zip'}
AXES = ['acc_x','acc_y','acc_z','gyro_x','gyro_y','gyro_z']
MODELS = ('Majority','LR','RF','ET','ET-hold')
DRIVERS = [f'D{n}' for n in range(1,6)]
ALL = DRIVERS + ['All']


def require(test, message):
    if not test:
        raise ValueError(message)


def sha(path):
    with path.open('rb') as f:
        return file_digest(f,'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def emit(path, obj):
    payload = json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(',',':')).encode('utf8')
    if path.exists() and path.read_bytes() == payload:
        return
    # Keep temporary files out of public/data. All V2.2 destinations are on one volume.
    temp = OUT/(path.name+'.writing')
    temp.write_bytes(payload)
    temp.replace(path)


def close(a,b,atol=1e-10):
    np.testing.assert_allclose(a,b,atol=atol,rtol=0)


def verify(root, hashes):
    for name, expected in hashes.items():
        path = (root/name).resolve()
        require(path.is_relative_to(root.resolve()) and path.is_file() and sha(path)==expected,
                f'Missing or changed {name}')


def validate_catalog(index,lab):
    require(index['run_id']=='qmv1' and index['smoke'] is False and index['mode']=='continuous',
            'Expected full qmv1')
    require(lab['base_run']==index['run_id'] and lab['run_id']=='qm21','Incompatible lab')
    names = {r['session'] for r in index['sessions']}
    require(len(names)==len(index['sessions'])==80 and names==set(lab['streams']),
            'Missing or duplicate session')
    return names


def verify_originals():
    index,lab = read(DATA/'index.json'),read(DATA/'lab.json')
    names = validate_catalog(index, lab)
    before = read(OUT/'before.json')
    expected = {'website/public/data/'+n+'.json' for n in names|{'index','lab'}}|ARCHIVES
    require(set(before)==expected,'Incomplete original asset manifest')
    verify(ROOT,before)
    control = read(LAB/'web_check.json')
    require(control['status']=='passed' and control['base']=='qmv1' and control['run_id']=='qm21'
            and control['index_sha256']==sha(DATA/'index.json')
            and control['sha256']==sha(DATA/'lab.json'),'Lab data does not match the staged run')
    return index,lab


def segments(ticks,seg):
    """[start, end exclusive, original segment]. Tick gaps also break continuity."""
    ticks,seg = np.asarray(ticks),np.asarray(seg)
    require(len(ticks)==len(seg)>0 and (np.diff(ticks)>0).all(), 'Non-monotonic session')
    cuts = np.r_[0,1+np.flatnonzero((np.diff(ticks)!=1)|(np.diff(seg)!=0)),len(ticks)]
    return [[int(ticks[i]),int(ticks[j-1])+1,int(seg[i])] for i,j in zip(cuts,cuts[1:])]


def origins(parts,history,horizon,stride=1):
    return np.concatenate([np.arange(a+history-1,b-horizon,stride,dtype=np.int64)
                           for a,b,_ in parts])


def index_data(index):
    raw = pd.read_csv(BASE/'audit/sessions.csv').dropna(subset=['driver']).sort_values('start_time')
    start = pd.to_datetime(raw.start_time)
    end = start+pd.to_timedelta(raw.duration_s, unit='s')
    t = int((start<end.cummax().shift()).sum())
    require(not raw.session.duplicated().any() and not t,'Raw recordings overlap or repeat')
    people = raw.groupby('scenario').driver.nunique().to_dict()
    people['All'] = raw.driver.nunique()
    bounds = read(BASE/'audit/verified.json')['sessions']
    verify(BASE/'data',{s+'.parquet':v for s,v in bounds.items()})
    require(set(bounds)==set(raw.session)=={s['session'] for s in index['sessions']},'Catalog mismatch')
    close(raw.duration_s.sum()/3600,index['quality']['rawHours'])
    close(raw.points.sum()/36000,index['quality']['validHours'])
    close(raw.known_rows.sum()/36000,index['quality']['labelHours'])
    return people,dict(sessions=len(raw), valid_ticks=int(raw.points.sum()),
                       raw_overlap_hours=float(raw.duration_s.sum()/3600), overlapping_sessions=t,
                       valid_hours=float(raw.points.sum()/36000),known_minutes=float(raw.known_rows.sum()/600),
                       labelled_sessions=int((raw.known_rows>0).sum()))


def load_decisions():
    chunks = []
    for run,models in [(BASE,MODELS[:3]),(LAB,MODELS[3:])]:
        root = run/'recognition'
        verify(root,read(root/'summary.json')['files'])
        pred = pd.read_parquet(root/'predictions.parquet', columns=[
            'driver','model','session','seg','idx','start_idx','y','next_truth_only','scored','pred',
            'run_id','partition','fold','seed'])
        require(set(pred.model)==set(models) and pred.run_id.eq(run.name).all() and
                pred.partition.eq('test').all() and pred.seed.eq(42).all() and
                pred.driver.eq('D'+pred.fold.astype(str)).all(), 'Recognition roles')
        require(pred.scored.eq(pred.y>=0).all() and not pred.duplicated(['session','model','idx']).any(),
                'Duplicate anchors or wrong annotation mask')
        chunks.append(pred)
    return pd.concat(chunks,ignore_index=True)


def unpack(stream):
    require(stream and all(b>a and (b-a)%2==0 and 0<=v<=3 for a,b,v in stream), 'Invalid ET stream')
    return (np.concatenate([np.arange(a,b,2) for a,b,_ in stream]),
            np.concatenate([np.full((b-a)//2,v) for a,b,v in stream]))


def check_decisions(frame, detail, blocks, stream, part):
    ticks = origins(blocks,20,0,2)
    pos = frame.index.get_indexer(ticks)
    require(np.all(pos>=0),'Missing decision origin')
    y = frame.label.to_numpy()
    nxt = np.minimum(pos+1,len(y)-1)
    valid_next = ((frame.index.to_numpy()[nxt]==ticks+1) &
                  (frame.seg.to_numpy()[pos]==frame.seg.to_numpy()[nxt]))
    next_y = np.where(valid_next,y[nxt],-1)
    for m in MODELS:
        p = part[part.model.eq(m)].sort_values('idx')
        np.testing.assert_array_equal(p.idx,ticks)
        np.testing.assert_array_equal(p.start_idx,ticks-19)
        np.testing.assert_array_equal(p.seg,frame.seg.to_numpy()[pos])
        np.testing.assert_array_equal(p.y,y[pos])
        np.testing.assert_array_equal(p.next_truth_only,next_y)
        if m in MODELS[3:]:
            emitted,cls = unpack(stream[m])
            np.testing.assert_array_equal(emitted,ticks)
            np.testing.assert_array_equal(cls,p.pred)
        else:
            full = np.full(len(y),-1)
            full[pos] = p.pred
            np.testing.assert_array_equal(detail['pred'][m],full)
    active = y[pos]>=0
    return int(active.sum()+np.count_nonzero(active & (next_y>=0)))


def forecast_reader():
    root = BASE/'forecast'
    meta = read(root/'SUCCESS.json')
    require(meta['run_id']==BASE.name and not meta['smoke'],'Wrong point forecasts')
    verify(root,meta['hashes'])
    b = read(LAB/'bands/SUCCESS.json')
    require(b['predictions']==meta['hashes']['predictions.parquet'],'Wrong band reference')
    verify(LAB/'bands',b['hashes'])
    reader = pq.ParquetFile(root/'predictions.parquet')
    groups = defaultdict(list)
    for i in range(reader.num_row_groups):
        col = reader.schema.names.index('session')
        key = reader.metadata.row_group(i).column(col).statistics
        require(key.min==key.max,'Expected session-local row groups')
        groups[key.min].append(i)
    return reader,groups


def inspect_forecasts(pred,meta,frame,detail,blocks,quantiles,stats,bands,cases):
    name,d = meta['session'], meta['driver']
    require(pred.driver.eq(d).all() and pred.fold.eq(int(d[1:])).all()
            and pred.partition.eq('test').all() and pred.session.eq(name).all(), 'Mixed forecasts')
    run = pred.groupby(['model','seed','h'],sort=False)
    expected_keys = {f'{m}:{s}:{h}' for m,s,h in run.groups}
    require(expected_keys==set(detail['forecast']) and len(expected_keys)==27, 'Forecast keys')
    for h in (5,10,20):
        ticks = origins(blocks,50,h)
        idx = frame.index.get_indexer(ticks)
        target = frame.index.get_indexer(ticks+h)
        require((idx>=0).all() and (target==idx+h).all(),'Missing target or gap')
        y = frame.acc_x.to_numpy()[target]
        label = frame.label.to_numpy()[target]
        seg = frame.seg.to_numpy()[idx]
        for m in ['Persistence','AR','ARIMA','LSTM-1','LSTM-6']:
            for s in ([42,43,44] if m.startswith('LSTM') else [0]):
                g = run.get_group((m,s,h)).sort_values('idx')
                np.testing.assert_array_equal(g.idx,ticks)
                np.testing.assert_array_equal(g.target_idx,ticks+h)
                np.testing.assert_array_equal(g.label,label)
                np.testing.assert_array_equal(g.seg,seg)
                np.testing.assert_array_equal(g.y,y)
                values = g.pred.to_numpy()
                key = f'{m}:{s}:{h}'
                expanded = np.full(len(frame),np.nan)
                expanded[idx] = values
                close(np.asarray(detail['forecast'][key],dtype=float), expanded,5.1e-8)
                error = np.abs(values-y)
                stats.append((d,m,s,h,len(error),np.sum(error**2),error.sum()))
                if (m,s)==('LSTM-6',42):
                    hits = error<=quantiles[(d,h)]
                    for code in np.unique(label):
                        mask = label==code
                        bands[(d,h,int(code))] += np.array([hits[mask].sum(),mask.sum()])
                # Main scene, a different driver with a large failure, and a low-error alternative.
                for trip,tick,model,seed,step in [(SESSION,2467,'LSTM-6',42,10),
                        ('20250306_Pressure_ami_tp_4_46767',8772,'LSTM-6',42,5),
                        (SESSION,69,'LSTM-6',42,20),(SESSION,2467,'AR',0,10)]:
                    if (name,m,s,h)!=(trip,model,seed,step):
                        continue
                    j = int(np.flatnonzero(ticks==tick).item())
                    cases.append(dict(session=name,driver=d,segment=int(seg[j]),fold=int(d[1:]),
                                      model=m,seed=s,origin=tick,h=h,target=tick+h,
                                      origin_label=int(frame.label.iat[idx[j]]),target_label=int(label[j]),
                                      pred=float(values[j]),observed=float(y[j]),abs_error=float(error[j])))


def audit_all(index,lab,decisions):
    reader,groups = forecast_reader()
    roster = {s['session'] for s in index['sessions']}
    require(set(groups)==roster==set(decisions.session),'Incomplete out-of-fold predictions')
    quantiles = {(r['driver'],r['h']):r['q'] for r in lab['bands']}
    by_trip = decisions.groupby('session').indices
    pieces, stats, anchors, cases = {}, [], {}, []
    bands = defaultdict(lambda:np.zeros(2,dtype=np.int64))
    scored = Counter()
    for meta in index['sessions']:
        name,d = meta['session'],meta['driver']
        frame = pd.read_parquet(BASE/'data'/(name+'.parquet')).set_index('idx')
        detail = read(DATA/(name+'.json'))
        require(detail['session']==name and detail['run_id']==index['run_id']
                and meta['points']==len(frame) and frame.driver.eq(d).all()
                and frame.scenario.eq(meta['scenario']).all(),'Incorrect session')
        require(frame.label.ge(0).sum()==meta['knownRows'],'Annotation mismatch')
        np.testing.assert_array_equal(detail['idx'],frame.index)
        np.testing.assert_array_equal(detail['label'],frame.label)
        for key,fields in [('signals',AXES),('raw',['raw_'+c for c in AXES])]:
            close(np.asarray(detail[key],float).T,frame[fields].to_numpy(),5.1e-8)
        blocks = pieces[name] = segments(frame.index,frame.seg)
        part = decisions.iloc[by_trip[name]]
        require(part.driver.eq(d).all(),'Wrong driver')
        scored[d] += check_decisions(frame,detail,blocks,lab['streams'][name],part)
        anchors[name] = frame[['raw_acc_x','acc_x']]
        pred = reader.read_row_groups(groups[name],columns=[
            'driver','fold','partition','session','model','seed','h','idx','seg','target_idx','y','pred','label'
        ]).to_pandas()
        inspect_forecasts(pred,meta,frame,detail,blocks,quantiles,stats,bands,cases)
    metrics = pd.DataFrame(stats, columns=['driver','model','seed','h','n','sse','sae'])
    require(len(cases)==4 and metrics.n.sum()==reader.metadata.num_rows,'Point checks incomplete')
    return pieces, metrics, anchors, cases, bands, scored


def aggregate_rmse(stats):
    """Mean per driver OR pool squared errors first. Average across seeds last."""
    result = []
    keys = ['model','seed','h']
    for pool in (False,True):
        group = keys if pool else [*keys,'driver']
        m = stats.groupby(group)[['n','sse','sae']].sum().reset_index()
        if pool:
            m['driver'] = 'ALL'
        m['scope'] = 'pooled' if pool else 'driver'
        m['rmse'] = np.sqrt(m.sse/m.n)
        m['mae'] = m.sae/m.n
        if not pool:
            macro = m.groupby(keys,as_index=False).agg(n=('n','sum'),rmse=('rmse','mean'),mae=('mae','mean'))
            result.append(macro.assign(scope='macro',driver='ALL'))
        result.append(m)
    all_scores = pd.concat(result,ignore_index=True)
    index = ['scope','driver','model','h']
    summary = all_scores.groupby(index).agg(n=('n','first'),rmse=('rmse','mean'),mae=('mae','mean'),
                                            seeds=('seed','nunique'))
    return all_scores, summary


def verify_forecasts(stats, bands, index, lab):
    scores,summary = aggregate_rmse(stats)
    score_ref = pd.read_csv(BASE/'forecast/summary.csv').set_index(summary.index.names).sort_index()
    require(summary.index.equals(score_ref.index),'Summary keys differ')
    close(summary,score_ref[summary.columns])
    keyed = scores.set_index(['scope','driver','model','h','seed'])
    for row in index['forecast']:
        if row['scenario']!='All' or row['label']!=-2:
            continue
        d = row['driver']
        scope = {'All':'pooled','Mean':'macro'}.get(d,'driver')
        direct = keyed.loc[(scope,d if d in DRIVERS else 'ALL',row['model'],row['h'],row['seed'])]
        close([direct.n,direct.rmse,direct.mae],[row['n'],row['rmse'],row['mae']])
    rmse = {s:[float(summary.loc[s,'ALL',model,10].rmse)
              for model in ('LSTM-6','AR','Persistence')] for s in ('macro','pooled')}
    coverage = {}
    for file, stratified in [('coverage',False),('by_label',True)]:
        for row in pd.read_csv(LAB/'bands'/(file+'.csv')).itertuples():
            label = row.label if stratified else -2
            tally = sum(v for (d,h,l),v in bands.items()
                        if h==row.h and (row.driver=='ALL' or d==row.driver) and (label==-2 or l==label))
            np.testing.assert_array_equal(tally,[row.hits,row.n])
            close(tally[0]/tally[1],row.coverage)
            coverage[('All' if row.driver=='ALL' else row.driver,row.h,label)] = tally.tolist()
    for row in lab['bands']+lab['by_label']:
        require(coverage[row['driver'],row['h'],row.get('label',-2)]==[row['hits'],row['n']],
                'Coverage data differ')
    return rmse,[coverage['All',10,k] for k in (-2,2)]


def iou(left,right):
    a,b = left
    c,d = right
    require(a<b and c<d,'Empty event')
    overlap = max(0,min(b,d)-max(a,c))
    return overlap/(b-a+d-c-overlap)


def event_frame(run):
    root = run/'recognition'
    sources = {}
    for name in ('metrics','metrics_per_class','confusion','events'):
        table = pd.read_csv(root/f'{name}.csv')
        require(table.run_id.eq(run.name).all() and table.partition.eq('test').all()
                and table.seed.eq(42).all(),f'Incompatible {run.name}/{name}')
        sources[name] = table
    return sources


def scene_three(sources,lab):
    ref = next(e for e in lab['events'] if e['session']==SESSION and e['start']==1504 and e['label']==2)
    result = [[ref['start']/10, ref['end']/10, 1]]
    for m in ('RF','ET-hold'):
        rows = sources[m]['events']
        rows = rows[rows.model.eq(m)&rows.session.eq(SESSION)]
        truth, = rows[rows.y.eq(2)&rows.start_s.eq(ref['start']/10)].itertuples()
        pred, = rows[rows.pred.eq(2)&rows.pred_start_s.eq(151.3)].itertuples()
        require(truth.seg==pred.seg and truth.eval_block==pred.eval_block
                and truth.end_s==ref['end']/10, 'Scene 3 references disagree')
        points = [pred.pred_start_s,pred.pred_end_s]
        score = iou(result[0][:2],points)
        if ref['matches'][m] is None:
            require(truth.status=='missed' and pred.status=='false_alarm' and score<.3,
                    'Invalid unmatched case')
        else:
            require(truth.Index==pred.Index and pred.status=='matched' and score>=.3,
                    'Invalid match')
            close(score,pred.iou)
            close(score,ref['matches'][m]['iou'])
        result.append(points+[score])
    return result


def measure_recognition(index,lab,decisions,anchors,scored):
    primary,extra = event_frame(BASE),event_frame(LAB)
    sources = {m:primary if m in MODELS[:3] else extra for m in MODELS}
    truth = decisions.loc[decisions.scored].sort_values(['session','idx'])
    recognition, examples, per_class, event_results = [], [], [], []
    # A nonzero pooled cell is represented by at least one of the per-driver examples.
    for r in truth[truth.model.isin(MODELS[3:])].groupby(['driver','model','y','pred']).head(1).itertuples():
        original = anchors[r.session].loc[r.idx]
        examples.append(dict(session=r.session,idx=r.idx,y=r.y,pred=r.pred,model=r.model,kind='confusion',
                             raw=float(original.raw_acc_x),filtered=float(original.acc_x)))
    for model,source in sources.items():
        for driver in ALL:
            def partial(table):
                selected = table[table.model.eq(model)]
                return selected if driver=='All' else selected[selected.driver.eq(driver)]
            def one_level(name,unit):
                raw = source[name]
                owner = 'pooled' if driver=='All' else driver
                return raw[raw.model.eq(model)&raw.driver.eq(owner)&raw.unit.eq(unit)]
            ref, = one_level('metrics','window').itertuples()
            events, = one_level('metrics','event').itertuples()
            observed = partial(truth)
            cm = np.bincount(4*observed.y+observed.pred,minlength=16).reshape(4,4)
            matrix = one_level('confusion','window').sort_values(['y','pred'])
            np.testing.assert_array_equal(cm.ravel(),matrix['count'])
            close([cm.sum(),np.trace(cm)/cm.sum(),np.mean(2*np.diag(cm)/(cm.sum(0)+cm.sum(1)))],
                  [ref.support,ref.accuracy,ref.macro_f1])
            if model in MODELS[:3]:
                existing, = [r for r in index['recognition'] if r['model']==model and r['driver']==driver]
                np.testing.assert_array_equal(cm,existing['cm'])
            else:
                recognition.append(dict(model=model,driver=driver,cm=cm.tolist(),accuracy=ref.accuracy,
                  macro_f1=ref.macro_f1,event_f1=events.macro_f1,false_per_hour=events.false_alarms_per_hour,
                  delay=events.delay_median_s,delay_p90_s=events.delay_p90_s,covered_hours=events.covered_hours,
                  detected=int(events.detected),missed=int(events.missed),false_alarms=int(events.false_alarms)))
            ev = partial(source['events'])
            total = np.zeros(3,dtype=int)
            scores = []
            for c in one_level('metrics_per_class','event').itertuples():
                actual = ev[ev.y.eq(c.label)|ev.pred.eq(c.label)]
                cells = actual.status.value_counts()
                counts = [int(cells.get(k,0)) for k in ('matched','false_alarm','missed')]
                tp,fp,fn = counts
                np.testing.assert_array_equal(counts,[c.tp,c.fp,c.fn])
                f1 = 2*tp/(2*tp+fp+fn)
                close(f1,c.f1)
                scores.append(f1)
                total += counts
                per_class.append(dict(driver=driver,model=model,label=c.label,tp=tp,fp=fp,fn=fn))
            tp,fp,fn = map(int,total)
            hours = (sum(scored.values()) if driver=='All' else scored[driver])/36000
            close([tp,fp,fn,hours,fp/hours,np.mean(scores)],
                  [events.detected,events.false_alarms,events.missed,events.covered_hours,
                   events.false_alarms_per_hour,events.macro_f1])
            event_results.append(dict(model=model,driver=driver,detected=tp,false_alarms=fp,missed=fn,
                alarms=tp+fp,reference=tp+fn,false_per_hour=fp/hours,macro_f1=float(np.mean(scores)),
                recall=tp/(tp+fn),precision=tp/(tp+fp) if tp+fp else None))
    return recognition,examples,per_class,scene_three(sources,lab),event_results


def same_threshold():
    data = pd.read_csv(LAB/'shared_validation.csv')
    candidates = pd.read_csv(LAB/'recognition/validation.csv')
    rows = []
    for r in data.itertuples():
        t = candidates[candidates.fold.eq(r.fold)&candidates.threshold.eq(r.threshold)].set_index('model')
        close(t.loc[['ET','ET-hold'],'macro_f1'],[r.macro_f1_direct,r.macro_f1_hold])
        rows.append(dict(fold=r.fold,threshold=r.threshold,et=r.macro_f1_direct,hold=r.macro_f1_hold))
    require(sorted(r['fold'] for r in rows)==list(range(1,6)),'Incomplete validation')
    return rows


def build():
    index,lab = verify_originals()
    people,overview = index_data(index)
    decisions = load_decisions()
    pieces,stats,anchors,cases,bands,scored = audit_all(index,lab,decisions)
    rmse,coverage = verify_forecasts(stats,bands,index,lab)
    rec,examples,classes,intervals,scores = measure_recognition(index,lab,decisions,anchors,scored)
    minutes = sum(scored.values())/600
    close(minutes,pd.read_csv(BASE/'audit/coverage_by_driver.csv').scored_minutes.sum())
    bundle = dict(version='2.2',base_run=BASE.name,run_id=LAB.name,recognition=rec,examples=examples,
                  drivers=people,shared=same_threshold(),perClass=classes,segments=pieces,intervals=intervals,
                  rmse=rmse,coverage=coverage,scoredMinutes=minutes)
    path = DATA/'v22.json'
    emit(path,bundle)
    require(read(path)==bundle,'JSON roundtrip mismatch')
    report = dict(version='2.2',status='passed',base_run=BASE.name,run_id=LAB.name,
                  overview=overview,scored_minutes=minutes,scored_ticks_by_driver=dict(scored),
                  forecast_rows=int(stats.n.sum()),decisions=len(decisions),scenes=dict(
                  points=cases,rmse=rmse,intervals=intervals,events=scores,coverage=coverage),
                  drivers=people,et_examples=len(examples),original_manifest=sha(OUT/'before.json'),
                  index_sha256=sha(DATA/'index.json'),lab_sha256=sha(DATA/'lab.json'),sha256=sha(path),
                  exporter_sha256=sha(Path(__file__)))
    emit(OUT/'verification.json',report)
    print('V2.2 verified:',report['forecast_rows'],'forecasts,',len(decisions),'decisions,',
          len(examples),'ET cell examples,',len(classes),'event classes. SHA256',report['sha256'])


if __name__=='__main__':
    build()


