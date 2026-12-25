"""Check the independent GRU layer against the locked, out-of-fold predictions."""
import json
from hashlib import sha256

import numpy as np
import pandas as pd
import pytest

from src import gru_export23 as gru


@pytest.fixture(scope='module')
def scores():
    report = gru.read(gru.GRU/'summary.json')
    manifest = gru.read(gru.DEST/'index.json')
    assert manifest['export_id'] == sha256((gru.GRU/'summary.json').read_bytes()).hexdigest()
    assert manifest['base_run'] == report['base_run'] == 'qmv1'
    assert manifest['run_id'] == 'gru23' and manifest['exploratory']
    assert manifest['model'] == report['model'] == 'GRU-6'
    return manifest


def test_gru_all_sessions_and_forecast_keys(scores):
    base = gru.read(gru.WEB/'index.json')
    v22 = gru.read(gru.WEB/'v22.json')
    assert scores['sessions'] == [s['session'] for s in base['sessions']]
    assert len(scores['sessions']) == 80
    keys = {f'GRU-6:{s}:{h}' for s in (42,43,44) for h in (5,10,20)}
    for session in base['sessions']:
        name = session['session']
        trip = gru.read(gru.DEST/(name+'.json'))
        assert trip['session'] == name and trip['driver'] == session['driver']
        for field in ('base_run','run_id','version','export_id','model','exploratory'):
            assert trip[field] == scores[field]
        assert set(trip['forecast']) == keys
        idx = np.array(trip['idx'])
        assert len(idx) == session['points']
        ranges = v22['segments'][name]
        np.testing.assert_array_equal(idx, np.concatenate([np.arange(a,b) for a,b,_ in ranges]))
        for h in (5,10,20):
            eligible = np.concatenate([np.arange(a+49,b-h) for a,b,_ in ranges])
            for seed in (42,43,44):
                series = np.asarray(trip['forecast'][f'GRU-6:{seed}:{h}'], dtype=float)
                assert len(series) == len(idx) and not np.isinf(series).any()
                np.testing.assert_array_equal(idx[np.isfinite(series)],eligible)


def test_gru_catalog_driver_support_and_report(scores):
    columns = ['driver','label','scenario','seed','h','n']
    def ordered(rows):
        return rows[columns].sort_values(columns).reset_index(drop=True)
    ref = pd.DataFrame(gru.read(gru.WEB/'index.json')['forecast'])
    web = pd.DataFrame(scores['forecast'])
    assert web.model.eq('GRU-6').all()
    pd.testing.assert_frame_equal(ordered(ref[ref.model=='LSTM-6']),ordered(web))
    basic = web[(web.label==-2)&(web.scenario=='All')]
    for row in gru.read(gru.GRU/'summary.json')['results']:
        driver = 'Mean' if row['scope']=='macro' else 'All'
        rows = basic[(basic.h==row['h'])&(basic.driver==driver)]
        assert set(rows.seed) == {42,43,44} and rows.n.eq(row['n']).all()
        assert rows.rmse.mean() == pytest.approx(row['rmse'],abs=1.e-11)
        assert rows.rmse.std(ddof=1) == pytest.approx(row['sd'],abs=1.e-11)
        assert rows.mae.mean() == pytest.approx(row['mae'],abs=1.e-11)


@pytest.mark.parametrize('driver,seed,h,scenario,label',[
    ('D1',42,10,'All',2), ('D2',43,5,'Pressure',-2), ('D5',44,20,'All',-1)
])
def test_gru_error_gain_and_true_target_label(scores,driver,seed,h,scenario,label):
    pred = pd.read_parquet(gru.GRU/f'pred_{driver}_{seed}.parquet').dropna(subset=[f'pred_{h}'])
    predictions,truth,base = [],[],[]
    for name,frame in pred.groupby('session'):
        d = pd.read_parquet(gru.BASE/'data'/(name+'.parquet')).set_index('idx')
        if scenario!='All' and d.scenario.iloc[0]!=scenario:
            continue
        origin = frame.idx.to_numpy()
        target = d.loc[origin+h]
        keep = (target.label.to_numpy()==label) if label!=-2 else np.ones(len(frame),dtype=bool)
        actual = target.acc_x.to_numpy()
        np.testing.assert_array_equal(frame[f'y_{h}'],actual)
        yhat = frame[f'pred_{h}'].to_numpy()
        trip = gru.read(gru.DEST/(name+'.json'))
        v = np.array(trip['forecast'][f'GRU-6:{seed}:{h}'],dtype=float)
        ix = np.searchsorted(trip['idx'],origin)
        np.testing.assert_allclose(v[ix],yhat,atol=5.1e-8,rtol=0)
        predictions.extend(yhat[keep])
        truth.extend(actual[keep])
        base.extend(d.loc[origin[keep]].acc_x.to_numpy())
    result, = [r for r in scores['forecast'] if (r['driver'],r['seed'],r['h'],r['scenario'],r['label']) ==
               (driver,seed,h,scenario,label)]
    errors = np.array(predictions)-truth
    rmse = np.sqrt(np.mean(errors**2))
    baseline = np.sqrt(np.mean((np.array(base)-truth)**2))
    assert len(errors)==result['n']
    assert result['rmse']==pytest.approx(rmse,abs=1e-11)
    assert result['mae']==pytest.approx(np.mean(np.abs(errors)),abs=1e-11)
    assert result['gain']==pytest.approx(100*(1-rmse/baseline),abs=1e-10)


def test_gru_joins_reject_misaligned_keys_gaps_and_targets():
    values = np.arange(71,dtype=float)
    origin = np.array([49,61,65])
    room = 70-origin
    reference = pd.DataFrame(dict(driver='D3',session='A',seg=0,idx=origin))
    pred = reference.copy()
    for h in (5,10,20):
        pred[f'y_{h}'] = np.where(room>=h,origin+h,np.nan)
        pred[f'pred_{h}'] = np.where(room>=h,0.,np.nan)
    gru.match_origins(pred,reference,room,values,origin)
    for key,value in [('session','B'),('seg',1),('idx',50),('driver','D5'),('y_5',3.),('pred_5',np.nan)]:
        other=pred.copy()
        other.loc[0,key]=value
        with pytest.raises(ValueError):
            gru.match_origins(other,reference,room,values,origin)
    pred.loc[2,'pred_10']=.5
    with pytest.raises(ValueError):
        gru.match_origins(pred,reference,room,values,origin)


def test_gru_preserves_published_files(tmp_path):
    first = {'x.json': json.dumps({'point':42}).encode()}
    gru.publish(tmp_path,first)
    gru.publish(tmp_path,first)
    with pytest.raises(ValueError,match='preserving'):
        gru.publish(tmp_path,{'other.json':b'{}','x.json':b'null'})
    assert (tmp_path/'x.json').read_bytes() == first['x.json']
    assert not (tmp_path/'other.json').exists()

