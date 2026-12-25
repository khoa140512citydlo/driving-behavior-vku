"""Input verification, label policy and streaming-safe 10 Hz reconstruction."""
import argparse, collections, io, json, os, re, zipfile
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
import pyarrow.csv as csv
from scipy.signal import butter,sosfilt,sosfilt_zi
from .download import DEST,SHA,SIZE,digest
CHANNELS=['acc_x','acc_y','acc_z','gyro_x','gyro_y','gyro_z']
LABELS={'acceleration':1,'braking':2,'curve':3}
STEP=2000 # microseconds on the causal 500Hz intermediate grid
FILTER=butter(6,3,fs=500,output='sos')
RAW_NAMES=['raw_'+c for c in CHANNELS]
CODE=digest(Path(__file__))

def masks(b):
    border=np.diff(np.r_[False,b,False].astype(int))
    return zip(np.flatnonzero(border==1),np.flatnonzero(border==-1))

def text_json(p,obj):
    temp=p.with_suffix('.tmp.json')
    temp.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf8')
    temp.replace(p)

def inventory(z):
    folders=collections.defaultdict(list)
    for n in z.namelist():
        parts=n.split('/')
        if len(parts)==6 and parts[0]=='data' and parts[1]=='original_data':
            folders[tuple(parts[2:5])].append(parts[-1])
    entries=[]
    for (date,scene,trip),names in sorted(folders.items()):
        acc=[n for n in names if re.fullmatch(r'acc_\d+_SMC.csv',n)]
        extra=[n for n in names if n.startswith('imu_') and n.endswith('_SMC.csv')]
        code=acc[0].split('_')[1] if len(acc)==1 else ''
        s='_'.join((date.replace('-',''),scene.split()[0],trip,code)).strip('_')
        row=dict(session=s,date=date,scenario=scene,trip=trip,smc=code,extra_imu=','.join(extra),
                 folder='/'.join((date,scene,trip)),excluded='')
        if not code or f'gyr_{code}_SMC.csv' not in names:
            row['excluded']='Thiếu cặp acc/gyr SMC duy nhất' if not extra else 'Chỉ IMU gộp, cần xác minh'
        entries.append(row)
    assert len(entries)==len({r['session'] for r in entries})
    return entries

def read(z,n,cols):
    # No default pandas NA mapping: literal 'None' is a recorded string here.
    with z.open(n) as stream:
        header=stream.readline().decode('utf-8-sig').strip().split(',')
        cols=[c for c in cols if c in header]
        import pyarrow as pa
        types={c:pa.string() for c in cols if c in ('timestamp','driver_id','event','driving_behaviour','rule_event')}
        opts=csv.ConvertOptions(include_columns=cols,column_types=types,strings_can_be_null=False,null_values=['','NaN','nan'])
        tbl=csv.read_csv(stream,read_options=csv.ReadOptions(column_names=header,use_threads=False),convert_options=opts)
    return tbl.to_pandas()

def micro(d):
    return pd.to_datetime(d.timestamp,format='ISO8601',errors='coerce').to_numpy(dtype='datetime64[us]').astype('int64')

def sensor(z,path,typ):
    axes=[typ+'_'+x for x in 'xyz']
    d=read(z,path,['timestamp',*axes])
    t=micro(d)
    v=d[axes].to_numpy(dtype=float)
    valid=(t>0)&np.isfinite(v).all(axis=1)
    t,v=t[valid],v[valid]
    inversions=int((np.diff(t)<0).sum())
    if inversions:
        ids=t.argsort(kind='stable')
        t,v=t[ids],v[ids]
    keep=np.r_[np.diff(t)>0,True]
    dup=int((~keep).sum())
    t,v=t[keep],v[keep]
    dt=np.diff(t)
    quality={'rows':len(d),'bad':int((~valid).sum()),'inversions':inversions,'duplicates':dup,
             'hz':float(1e6/np.median(dt)),'avg_hz':float(1e6/dt.mean()),
             'max_gap_ms':float(dt.max()/1000),'gaps50':int((dt>50000).sum())}
    return t,v,{typ+'_'+k:a for k,a in quality.items()}

def align(at,av,gt,gv):
    """Use integer microseconds throughout. No interpolation from future samples."""
    start=max(at[0],gt[0])
    rel=np.arange(0,min(at[-1],gt[-1])-start+1,STEP)
    grid=rel+start
    a=np.searchsorted(at,grid,'right')-1
    g=np.searchsorted(gt,grid,'right')-1
    ta,tg=at[a],gt[g]
    fresh=grid-np.minimum(ta,tg)<=50000
    # Even a short hole containing no intermediate grid point must reset state.
    restart=np.r_[False,(np.diff(ta)>50000)|(np.diff(tg)>50000)]
    fresh[restart]=False
    x=np.column_stack((av[a],gv[g]))
    output=[]
    for seg,(lo,hi) in enumerate(masks(fresh)):
        take=np.arange(((lo+1000+49)//50)*50,hi,50)
        if not len(take):continue
        y,_=sosfilt(FILTER,x[lo:hi],axis=0,zi=sosfilt_zi(FILTER)[:,:,None]*x[lo])
        data=pd.DataFrame(y[take-lo],columns=CHANNELS)
        data[RAW_NAMES]=x[take]
        data['idx']=take//50
        data['t']=data.idx/10
        data['seg']=seg
        data['source_us']=np.maximum(ta[take],tg[take])-start
        data['skew_us']=np.abs(ta[take]-tg[take])
        assert (data.source_us<=data.idx*100000).all()
        output.append(data)
    if not output:raise ValueError('No valid post-warmup data')
    return pd.concat(output,ignore_index=True),int(start)

def reference(proc,d,start):
    pt=micro(proc)-start
    if (np.diff(pt)<0).any():
        order=pt.argsort(kind='stable')
        proc=proc.iloc[order].reset_index(drop=True)
        pt=pt[order]
    t=d.idx.to_numpy()*100000
    j=np.searchsorted(pt,t,'right')-1
    valid=(j>=0)&(t-pt[j]<=50000)&(t<=pt[-1])
    sel=proc.iloc[j].reset_index(drop=True)
    labels=np.full(len(d),-1,dtype='int8')
    if 'event' in proc:
        for key,code in LABELS.items():
            labels[valid&(sel.event==key).to_numpy()]=code
        bg=(sel.event=='None')&(sel.driving_behaviour=='normal')
        labels[valid&bg.to_numpy()]=0
    d['label']=labels
    d['event_source']=np.where(valid,sel.event.astype(str),'gap') if 'event' in proc else 'absent'
    d['rule']=np.where(valid,sel.rule_event.astype(str),'gap') if 'rule_event' in proc else 'absent'
    return {'has_event':'event' in proc,'has_rule':'rule_event' in proc,
            'annotation_hz':float(1e6/np.median(np.diff(pt))),
            'annotation_valid':int(valid.sum()),'annotation_start_offset_ms':float(pt[0]/1000),
            'unlabelled_rows':int((labels<0).sum()),'known_rows':int((labels>=0).sum()),
            'source_values':','.join(sorted(proc.event.unique())) if 'event' in proc else 'absent'}

def events(d):
    active=d.label.ne(d.label.shift())|d.seg.ne(d.seg.shift())|d.idx.diff().ne(1)
    columns=['session','driver','seg','label']
    return (d.assign(group=active.cumsum()).loc[lambda v:v.label>0]
            .groupby('group',sort=False).agg(**{c:(c,'first') for c in columns},start=('idx','min'),end=('idx','max'),n=('idx','size')).reset_index(drop=True))

def one(task):
    archive,base,r=task
    out=base/'data'/(r['session']+'.parquet')
    meta=base/'audit'/(r['session']+'.json')
    if meta.exists() and out.exists():
        old=json.loads(meta.read_text(encoding='utf8'))
        if old.get('key')==CODE+SHA and old['sha256']==digest(out):return old
    with zipfile.ZipFile(archive) as z:
        root='data/original_data/'+r['folder']+'/'
        suffix=r['smc']+'_SMC.csv'
        at,av,qa=sensor(z,root+'acc_'+suffix,'acc')
        gt,gv,qg=sensor(z,root+'gyr_'+suffix,'gyr')
        d,start=align(at,av,gt,gv)
        prefix='data/processed_data/'+r['folder']+'/processed_imu_'
        # One source ID is zero-padded (00001) while the matching reference uses 1.
        choices=[n for n in z.namelist() if n.startswith(prefix) and n.endswith('_SMC.csv')
                 and int(n[len(prefix):-8])==int(r['smc'])]
        if len(choices)!=1:raise ValueError((prefix,choices))
        proc=read(z,choices[0],
                  ['timestamp','driver_id','event','driving_behaviour','rule_event'])
        r['ref_file']=choices[0].split('/')[-1]
        if abs(micro(proc)[0]-start)>50000:raise ValueError(('reference offset',prefix))
    drivers=set(proc.driver_id)
    if len(drivers)!=1 or not drivers.issubset({'D1','D2','D3','D4','D5'}):raise ValueError((root,drivers))
    ref=reference(proc,d,start)
    driver=drivers.pop()
    d['driver']=driver
    d['session']=r['session']
    d['scenario']=r['scenario']
    counts=events(d).label.value_counts()
    d.to_parquet(out,index=False,compression='zstd')
    record=dict(**r,**qa,**qg,**ref,driver=driver,points=len(d),segments=d.seg.nunique(),
          duration_s=float((min(at[-1],gt[-1])-start)/1e6),
          start_time=str(np.datetime64(start,'us')),offset_us=int(at[0]-gt[0]),
          p95_skew_us=float(d.skew_us.quantile(.95)),acc_norm=float(np.median(np.linalg.norm(av,axis=1))),
          **{'class_'+str(k):int(counts.get(k,0)) for k in range(1,4)},
          key=CODE+SHA,sha256=digest(out))
    text_json(meta,record)
    return record

def prepare(base,archive=DEST,preview=False):
    base=Path(base)
    for folder in ['data','audit']: (base/folder).mkdir(exist_ok=True,parents=True)
    if not preview and (archive.stat().st_size!=SIZE or digest(archive)!=SHA):
        raise ValueError('Archive SHA-256')
    with zipfile.ZipFile(archive) as z:
        inv=inventory(z)
        for kind in ['raw','processed']:
            name='data_dictionary_'+kind+'.csv'
            prefix='original' if kind=='raw' else 'processed'
            (base/'audit'/name).write_bytes(z.read('data/'+prefix+'_data/'+name))
    if preview:inv=[r for r in inv if r['smc'] in ('46684','46687','46680')]
    pd.DataFrame(inv).to_csv(base/'audit/inventory.csv',index=False)
    included=[r for r in inv if not r['excluded']]
    rows=[]
    with ProcessPoolExecutor(max_workers=min(4,len(included))) as executor:
        for row in executor.map(one,[(archive,base,r) for r in included]):
            rows.append(row)
            print(len(rows),row['session'],row['driver'],row['points'],row['known_rows'],flush=True)
    audit=pd.DataFrame(rows+[r for r in inv if r['excluded']])
    audit.to_csv(base/'audit/sessions.csv',index=False)
    events_all=pd.concat([events(pd.read_parquet(base/'data'/(r['session']+'.parquet'))) for r in rows],ignore_index=True)
    events_all.to_csv(base/'audit/events.csv',index=False)
    split=[]
    for f in range(1,6):
        for r in rows:
            who=int(r['driver'][1:])
            split.append(dict(fold=f,driver=r['driver'],session=r['session'],
                     partition='test' if f==who else 'val' if f%5+1==who else 'train'))
    pd.DataFrame(split).to_csv(base/'audit/split.csv',index=False)
    print(audit.groupby('driver')[['points','known_rows','class_1','class_2','class_3']].sum())
    text_json(base/'audit/verified.json',dict(source=SHA,code=CODE,preview=preview,
              sessions={r['session']:r['sha256'] for r in rows}))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--run-dir',type=Path,required=True)
    p.add_argument('--preview',action='store_true')
    a=p.parse_args()
    archive=DEST if DEST.exists() or not a.preview else DEST.with_suffix('.partial')
    prepare(a.run_dir,archive,a.preview)
