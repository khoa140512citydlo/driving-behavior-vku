"""Unit checks and end-to-end checks of the optional V2.1 extension."""
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from src import et21 as et
from src.lab21 import streams

BASE=Path(__file__).resolve().parents[1]/'results/qmv1'
OUT=BASE.parent/'qm21'
real_data=pytest.mark.skipif(not (OUT/'lab.json').is_file(),reason='Run the optional V2.1 experiment first')


def test_reset_and_grace_period():
    p=np.array([[.15,0,.85,0],[.65,0,.35,0],[1,0,0,0],[1,0,0,0],[1,0,0,0],
                [.2,.8,0,0],[.15,0,0,.85],[.65,0,0,.35]])
    cuts=np.array([True,False,False,False,False,False,False,True])
    assert et.decode(p,cuts,.6,False).tolist()==[2,0,0,0,0,1,3,0]
    assert et.decode(p,cuts,.6,True).tolist()==[2,2,2,2,0,1,3,0]
    for stop in range(1,len(p)):
        np.testing.assert_array_equal(et.decode(p[:stop],cuts[:stop],.6,True),et.decode(p,cuts,.6,True)[:stop])


def test_state_resets_on_any_discontinuity():
    d=pd.DataFrame(dict(session=['a','a','a','a','b','b'],seg=[0,0,0,1,1,1],idx=[39,41,45,47,49,51]))
    assert et.boundaries(d).tolist()==[True,False,True,True,True,False]


def test_rle_cannot_fill_missing_tick():
    d=pd.DataFrame({'idx':[39,41,43,47,49,51],'seg':[0,0,0,0,1,1],'pred':[2,2,1,1,1,1]})
    assert streams(d)==[[39,43,2],[43,45,1],[47,49,1],[49,53,1]]


def test_training_only_weights():
    d=pd.DataFrame({'driver':['D1']*4+['D2']*16,'y':list(range(4))*5})
    w=et.weights(d)
    assert np.isclose(w.mean(),1) and np.isclose(w[0]/w[4],2)
    np.testing.assert_allclose(d.assign(w=w).groupby('y').w.sum(),[5]*4)
    with pytest.raises(ValueError):
        et.weights(d[d.y!=1])


@real_data
def test_no_metadata_in_signal_features():
    f=pd.read_parquet(BASE/'data/20240730_Aggressive_ami_db_2_46680.parquet').head(140)
    a=et.extract(f)
    b=et.extract(f.assign(label=-1,driver='D4',scenario='other',session='other'))
    np.testing.assert_array_equal(a[et.FEATURES],b[et.FEATURES])
    assert len(set(et.FEATURES))==117 and not set(et.FEATURES).intersection(et.rc.META)
    np.testing.assert_allclose(a.iloc[0]['contrast_4_acc_x'],f.acc_x.iloc[16:20].mean()-f.acc_x.iloc[:16].mean())


@real_data
def test_training_lock_precedes_opening_and_thresholds_come_from_validation():
    folder=OUT/'recognition'
    lock=et.read_json(folder/'lock.json')
    first=et.read_json(folder/'opened.json')
    assert lock['frozen_unix']<=first['opened_unix'] and first['key']==et.sha(folder/'lock.json')
    assert et.checked(folder/'lock.json',folder,et.sha(folder/'plan.json'))
    trials=pd.read_csv(folder/'validation.csv')
    assert len(trials)==100
    for (fold,kind),d in trials.groupby(['fold','model']):
        meta=et.read_json(folder/f'fold_{fold}.json')
        assert set(meta['train_support'])==set(et.rc.fold_split(fold)['train'])
        assert d.selected.sum()==1
        best=d.sort_values(['macro_f1','false_alarms','threshold'],ascending=[False,True,False]).iloc[0]
        assert best.selected and best.threshold==meta['thresholds'][kind]


@real_data
def test_export_uses_only_locked_decisions():
    bundle=et.read_json(OUT/'lab.json')
    d=pd.read_parquet(OUT/'recognition/predictions.parquet')
    assert len(bundle['streams'])==80 and len(bundle['events'])==226
    for (s,m),r in d.groupby(['session','model']):
        decoded=[(t,c) for i,j,c in bundle['streams'][s][m] for t in range(i,j,2)]
        np.testing.assert_array_equal(decoded,r[['idx','pred']].sort_values('idx').to_numpy())
    for m in et.MODELS:
        r=d[d.model.eq(m)]
        assert len(r)==236530 and r.scored.sum()==40130
        for _,fold in r.groupby('fold'):
            p=fold[['p0','p1','p2','p3']].to_numpy()
            assert fold.threshold.nunique()==1
            np.testing.assert_array_equal(et.decode(p,et.boundaries(fold),fold.threshold.iloc[0],m=='ET-hold'),fold.pred)


@real_data
def test_band_and_reference_event_totals():
    a=et.read_json(OUT/'lab.json')
    assert len(a['by_label'])==90 and len(a['bands'])==15
    for d in a['bands']:
        label_rows=[v for v in a['by_label'] if v['driver']==d['driver'] and v['h']==d['h']]
        assert sum(v['hits'] for v in label_rows)==d['hits']
        assert sum(v['n'] for v in label_rows)==d['n']
    for model,values in a['sensitivity'].items():
        scores=[r for r in a['scores'] if r['model']==model and r['driver']!='All']
        assert np.isclose(np.mean([s['f1'] for s in scores]),values['0.3'])
        assert sum(s['detected']+s['missed'] for s in scores)==226
