"""Exploratory panels, independently per continuous training segment. No inputs to estimators."""
import argparse, warnings, zipfile, json
from pathlib import Path
import numpy as np
import pandas as pd
import ruptures as rpt
from scipy import signal
from statsmodels.tsa.stattools import kpss, adfuller, acf, pacf
from threadpoolctl import threadpool_limits
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .ingest import sensor,DEST,FILTER,CHANNELS,text_json
from .download import digest

def tests(y):
    with warnings.catch_warnings(record=True) as msgs:
        warnings.simplefilter('always')
        a=adfuller(y,maxlag=min(20,len(y)//8),autolag=None)
        b=kpss(y,regression='c',nlags='auto')
    return [float(a[1]),float(b[1]),int(a[2]),int(b[2]),' | '.join(str(m.message) for m in msgs)]

def correlation(y,z):
    a,b=y-y.mean(),z-z.mean()
    r=signal.correlate(b,a,mode='full',method='fft')
    return r[len(y)-51:len(y)+50]/max(np.linalg.norm(a)*np.linalg.norm(b),1e-12)

def arr(x):
    return np.asarray(x).round(9).tolist()

def panel(seg,fold,out):
    y=seg.acc_x.to_numpy()
    z=seg.gyro_z.to_numpy()
    info=dict(session=seg.session.iloc[0],driver=seg.driver.iloc[0],fold=fold,
              start=int(seg.idx.iloc[0]),end=int(seg.idx.iloc[-1]),n=len(seg))
    for suffix,x in [('',y),('_diff',np.diff(y))]:
        for k,v in zip(('adf','kpss','adf_lag','kpss_lag','warning'),tests(x)):info[k+suffix]=v
    ac=acf(y,nlags=50,fft=True)
    pa=pacf(y,nlags=50,method='ywm')
    f,p=signal.welch(y,fs=10,nperseg=min(512,len(y)))
    cc=correlation(y,z)
    pk=int(np.abs(cc).argmax())
    info.update(acf1=float(ac[1]),lag_ccf_s=(pk-50)/10,peak_ccf=float(cc[pk]),
                dominant_hz=float(f[1+np.argmax(p[1:])]))
    roll=seg.acc_x.rolling(100)
    ix=np.arange(99,len(y),10)
    # Offline illustration on 1-second averages. Cost L2 with minimum 5 seconds.
    block=y[:len(y)//10*10].reshape(-1,10).mean(1)
    norm=(block-block.mean())/max(block.std(),1e-12)
    alg=rpt.Pelt(model='l2',min_size=5,jump=2).fit(norm)
    shifts={}
    for k in [1,3,6]:
        pts=alg.predict(pen=k*np.log(len(block)))[:-1]
        shifts[k]=[int(seg.idx.iloc[10*i]) for i in pts]
        info[f'pelt_{k}']=len(pts)
    judgement=('ADF bác bỏ nghiệm đơn vị' if info['adf']<.05 else 'ADF chưa bác bỏ nghiệm đơn vị')
    judgement+=(', KPSS bác bỏ tính dừng quanh mức cố định.' if info['kpss']<.05 else ', KPSS chưa bác bỏ tính dừng quanh mức cố định.')
    judgement+=f" ACF sau 0,1 giây là {ac[1]:.2f}. Tại độ trễ {info['lag_ccf_s']:+.1f} giây, tương quan X với vận tốc góc Z là {cc[pk]:.2f}. Dấu dương của độ trễ nghĩa là xét Z muộn hơn X."
    return info,dict(**info,acf=arr(ac),pacf=arr(pa),freq=arr(f),psd=arr(p),ccf=arr(cc),
        changes=shifts[3],rolling_idx=seg.idx.iloc[ix].tolist(),mean=arr(roll.mean().iloc[ix]),
        std=arr(roll.std().iloc[ix]),interpretation=judgement)

def figures(base,out,inv,frames):
    # One deterministic development session in fold 1 train per driver.
    selected=inv[inv.driver.isin(['D3','D4','D5'])].sort_values('session').groupby('driver').head(1)
    curves=[]
    with zipfile.ZipFile(DEST) as z:
        for r in selected.itertuples():
            t,v,q=sensor(z,'data/original_data/'+r.folder+'/acc_'+str(r.smc)+'_SMC.csv','acc')
            x=v[:,0]
            f,p=signal.welch(x,fs=q['acc_avg_hz'],nperseg=min(8192,len(x)))
            d=frames[r.session]
            fa,pa=signal.welch(d.acc_x.to_numpy(),fs=10,nperseg=256)
            curves.append(dict(session=r.session,hz=q['acc_avg_hz'],std_raw=x.std(),std_filtered=d.acc_x.std(),
                         x_power_above_5hz=p[f>5].sum()/p.sum()))
            fig,ax=plt.subplots(2,1,figsize=(10,6),layout='constrained')
            s=(t-t[0])/1e6
            ax[0].plot(s[s<45],x[s<45],lw=.5,alpha=.5,label='Thô')
            ax[0].plot(d.t[d.t<45],d.acc_x[d.t<45],c='#00645c',lw=1.3,label='Sau lọc')
            ax[0].set(title='Tác động của lọc nhân quả | '+r.session,ylabel='X (m/s²)',xlabel='Giây')
            ax[1].semilogy(f,p,lw=.8,label='Welch trước lọc, tần số mẫu trung bình')
            ax[1].semilogy(fa,pa,c='#00645c',label='Welch đầu ra 10 Hz')
            ax[1].axvline(3,ls='--',c='#99411e',label='Ngưỡng lọc 3 Hz')
            ax[1].set(xlim=(0,12),ylabel='Mật độ công suất',xlabel='Tần số (Hz)')
            for a in ax:a.legend(fontsize=8)
            fig.savefig(out/(r.driver+'_filter.png'),dpi=125)
            plt.close(fig)
    pd.DataFrame(curves).to_csv(out/'power.csv',index=False)
    # Inspect up to ten real training events of each class in fixed time order.
    events=pd.read_csv(base/'audit/events.csv')
    events=events[events.driver.isin(['D3','D4','D5']) & events.session.isin(frames)]
    for k,label in enumerate(['Tăng tốc','Phanh','Vào cua'],1):
        rows=events[events.label==k].head(10)
        if rows.empty:continue
        fig,axs=plt.subplots((len(rows)+1)//2,2,squeeze=False,figsize=(12,1.85*((len(rows)+1)//2)),layout='constrained')
        fig.suptitle(label+' | Gia tốc x (xanh, m/s²), góc z (cam, rad/s), chú thích (vùng tô)',fontsize=12)
        for a in axs.ravel():a.set_visible(False)
        for e,a in zip(rows.itertuples(),axs.ravel()):
            a.set_visible(True)
            d=frames[e.session]
            sub=d[d.idx.between(e.start-30,e.end+30)]
            a.plot(sub.t,sub.acc_x,color='#03627a')
            a.plot(sub.t,sub.gyro_z,color='#cb601a')
            a.axvspan(e.start/10,(e.end+1)/10,color='#008b85',alpha=.12)
            a.set_title(f'{e.driver} · {e.session[-5:]} · {e.start/10:.1f}–{(e.end+1)/10:.1f} s',fontsize=9)
            a.tick_params(labelsize=8)
        fig.savefig(out/f'events_{k}.png',dpi=115)
        plt.close(fig)

def run(base,smoke=False):
    out=base/'analysis'
    out.mkdir(exist_ok=True)
    inv=pd.read_csv(base/'audit/sessions.csv',dtype={'smc':str}).dropna(subset=['driver'])
    if smoke: inv=inv[inv.driver.isin(['D3','D4','D5'])].groupby('driver').head(1)
    frames={s:pd.read_parquet(base/'data'/(s+'.parquet')) for s in inv.session}
    summaries=[]
    panels=[]
    for _,r in inv.iterrows():
        d=frames[r.session]
        # Every row is computed in one representative fold where the driver belongs to train.
        train_folds=[k for k in range(1,6) if int(r.driver[1:]) not in (k,k%5+1)]
        for _,seg in d.groupby('seg'):
            if len(seg)<250 or seg.acc_x.std()<1e-10:continue
            info,chart=panel(seg,train_folds[0],out)
            info['training_folds']=','.join(map(str,train_folds))
            summaries.append(info)
            panels.append(chart)
    csvfile=out/'diagnostics.csv'
    pd.DataFrame(summaries).to_csv(csvfile,index=False)
    text_json(out/'panels.json',panels)
    f=np.array([.1,.5,1,2,3,4,5,10])
    w,h=signal.sosfreqz(FILTER,worN=2*np.pi*f/500)
    delta=1e-6
    _,h2=signal.sosfreqz(FILTER,worN=w+delta)
    pd.DataFrame(dict(hz=f,amplitude=abs(h),delay_s=-np.angle(h2/h)/delta/500)).to_csv(out/'filter_delay.csv',index=False)
    figures(base,out,inv,frames)
    print('Number of train segment profiles',len(summaries),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--run-dir',required=True,type=Path)
    parser.add_argument('--smoke',action='store_true')
    a=parser.parse_args()
    with threadpool_limits(limits=1):run(a.run_dir,a.smoke)
