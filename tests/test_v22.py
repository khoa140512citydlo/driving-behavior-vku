"""Independent V2.2 checks on existing data. Never create model or release files."""
from hashlib import sha256
from io import BytesIO
import json
from zipfile import ZipFile

import numpy as np
import pandas as pd
import pytest

from src import v22
from src.package22 import MANIFEST, verify_archive, notices


@pytest.fixture(scope='module')
def bundle():
    index, lab = v22.verify_originals()
    supplement = v22.read(v22.DATA/'v22.json')
    report = v22.read(v22.OUT/'verification.json')
    assert report['status']=='passed' and report['sha256']==v22.sha(v22.DATA/'v22.json')
    assert report['exporter_sha256']==v22.sha(v22.ROOT/'src/v22.py')
    assert (supplement['version'],supplement['base_run'],supplement['run_id'])==('2.2','qmv1','qm21')
    return index, lab, supplement


def test_segment_ticks_and_invalid_keys():
    ranges = v22.segments([1,2,3,4,6,7,8,9],[0,0,1,1,1,1,1,1])
    assert ranges==[[1,3,0],[3,5,1],[6,10,1]]
    np.testing.assert_array_equal(v22.origins(ranges,2,1),[7,8])
    with pytest.raises(ValueError):
        v22.segments([8,8],[1,1])
    with pytest.raises(ValueError):
        v22.unpack([[40,41,1]])
    assert v22.iou([10,13],[13,17])==0
    assert v22.iou([10,13],[10,20])==pytest.approx(.3)


def test_incompatible_run_cannot_join(bundle):
    index, lab, _ = bundle
    with pytest.raises(ValueError):
        v22.validate_catalog(index | {'smoke':True},lab)
    for key in ['base_run','run_id']:
        with pytest.raises(ValueError):
            v22.validate_catalog(index,lab | {key:'wrong'})
    with pytest.raises(ValueError):
        v22.validate_catalog(index,lab | {'streams':{}})


def test_duration_and_driver_denominators(bundle):
    index, _, supplement = bundle
    rows = pd.DataFrame(index['sessions'])
    assert rows.points.sum()==474500
    assert rows.knownRows.sum()/600 == pytest.approx(134.12)
    assert rows.annotated.sum()==12
    assert rows.groupby('scenario').driver.nunique().to_dict() | {'All':5} == supplement['drivers']
    assert supplement['drivers']['Pressure']==3
    assert set(supplement['segments'])==set(rows.session)
    for i in rows.itertuples():
        assert sum(b-a for a,b,_ in supplement['segments'][i.session])==i.points


@pytest.mark.parametrize('session,tick,model,seed,h',[
    (v22.SESSION,2467,'LSTM-6',42,10),
    (v22.SESSION,2467,'AR',0,10),
    (v22.SESSION,69,'LSTM-6',42,20),
    ('20250306_Pressure_ami_tp_4_46767',8772,'LSTM-6',42,5),
])
def test_scene_one_direct_row_and_other_cases(bundle,session,tick,model,seed,h):
    index,_,extra = bundle
    trip = v22.read(v22.DATA/(session+'.json'))
    driver, = [r['driver'] for r in index['sessions'] if r['session']==session]
    segment, = [s for a,b,s in extra['segments'][session] if a<=tick-49 and tick+h<b]
    criteria = {'session':session,'driver':driver,'idx':tick,'h':h,'model':model,'seed':seed,
                'partition':'test','seg':segment,'fold':int(driver[1:])}
    raw = pd.read_parquet(v22.BASE/'forecast/predictions.parquet',
                          filters=[(k,'=',v) for k,v in criteria.items()])
    row, = raw.itertuples()
    i = trip['idx'].index(tick)
    assert row.target_idx==tick+h==trip['idx'][i+h]
    assert trip['label'][i+h]==row.label
    actual = trip['signals'][0][i+h]
    point = trip['forecast'][f'{model}:{seed}:{h}'][i]
    assert point==pytest.approx(row.pred,abs=5.1e-8)
    assert actual==pytest.approx(row.y,abs=5.1e-8)
    if model=='LSTM-6' and tick==2467:
        assert (trip['label'][i],row.label)==(2,0)
        assert abs(actual-point)==pytest.approx(1.7758209,abs=1.e-7)


def test_scene_two_weighting_changes_the_leader(bundle):
    index,_,extra = bundle
    by_driver = pd.DataFrame(index['forecast'])
    by_driver = by_driver.query("scenario=='All' and label==-2 and h==10 and driver.str.startswith('D')")
    models = ['LSTM-6','AR','Persistence']
    macro,pooled = [],[]
    for model in models:
        profile = by_driver[by_driver.model==model]
        assert profile.groupby('seed').n.sum().eq(469780).all()
        macro.append(profile.groupby('seed').rmse.mean().mean())
        weighted = [np.sqrt(np.average(g.rmse**2,weights=g.n)) for _,g in profile.groupby('seed')]
        pooled.append(np.mean(weighted))
    np.testing.assert_allclose(macro,extra['rmse']['macro'],rtol=1e-12)
    np.testing.assert_allclose(pooled,extra['rmse']['pooled'],rtol=1e-12)
    assert np.argmin(macro)==0 and np.argmin(pooled)==1


def test_scene_three_independent_rasters(bundle):
    _,lab,extra = bundle
    trip = v22.read(v22.DATA/(v22.SESSION+'.json'))
    # A reference tick is a tenth of a second. Predictions persist for two ticks.
    y = {tick for tick,v in zip(trip['idx'],trip['label']) if 1480<=tick<=1550 and v==2}
    rf = {t for tick,v in zip(trip['idx'],trip['pred']['RF']) if 1480<=tick<=1550 and v==2
          for t in (tick,tick+1)}
    hold = {tick for a,b,v in lab['streams'][v22.SESSION]['ET-hold'] if v==2
            for tick in range(a,b) if 1480<=tick<=1550}
    for expected,actual in zip([y,rf,hold],extra['intervals'],strict=True):
        begin,end,overlap = actual
        assert expected==set(range(round(begin*10),round(end*10)))
        assert overlap==pytest.approx(len(expected & y)/len(expected | y))
    assert extra['intervals'][1][2]<.3<extra['intervals'][2][2]


def test_scene_four_recompute_across_drivers_and_classes(bundle):
    _,lab,extra = bundle
    metrics = pd.DataFrame(extra['perClass'])
    assert len(metrics)==5*6*3 and set(metrics.model)==set(v22.MODELS)
    for model in ('RF','ET','ET-hold'):
        data = metrics[metrics.model==model]
        driver = data[data.driver!='All'].copy()
        single = data[data.driver=='All'].set_index('label').sort_index()
        columns = ['tp','fp','fn']
        np.testing.assert_array_equal(driver.groupby('label')[columns].sum(),single[columns])
        n = sum(e['matches'][model] is not None for e in lab['events'])
        assert single.tp.sum()==n
        assert single.fn.sum()+n==len(lab['events'])
        if model=='ET-hold':
            assert single.fp.sum()+n==416 and n==119
            by_driver = 2*driver.tp/(2*driver.tp+driver.fp+driver.fn)
            f1 = by_driver.groupby(driver.driver).mean().mean()
            assert f1==pytest.approx(0.4269523505)
            assert (2*single.tp/(2*single.tp+single.fp+single.fn)).mean()==pytest.approx(0.384726,abs=1e-6)
    assert extra['scoredMinutes']==pytest.approx(133.665)
    assert len(extra['shared'])==5
    assert sum(s['hold']>s['et'] for s in extra['shared'])==4


def test_scene_five_targets_only(bundle):
    _,lab,extra = bundle
    raw = pd.read_parquet(v22.BASE/'forecast/predictions.parquet',
                          filters=[('model','=','LSTM-6'),('seed','=',42),('h','=',10)],
                          columns=['driver','y','pred','label'])
    q = raw.driver.map({r['driver']:r['q'] for r in lab['bands'] if r['h']==10})
    inside = raw.y.between(raw.pred-q,raw.pred+q)
    for k,mask in enumerate([raw.y.notna(),raw.label.eq(2)]):
        assert [int(inside[mask].sum()),int(mask.sum())]==extra['coverage'][k]
    assert extra['coverage']==[[418594,469780],[1627,3454]]


def test_all_scored_confusion_cells_have_the_right_examples(bundle):
    index,lab,extra = bundle
    owner = {r['session']:r['driver'] for r in index['sessions']}
    selected = set()
    for e in extra['examples']+index['examples']:
        if e['kind']=='confusion':
            selected.add((owner[e['session']],e['model'],e['y'],e['pred']))
    for r in extra['recognition']+index['recognition']:
        for i,row in enumerate(r['cm']):
            for j,value in enumerate(row):
                matches = any((driver,r['model'],i,j) in selected for driver in
                              (v22.DRIVERS if r['driver']=='All' else [r['driver']]))
                assert matches==(value>0)
    assert len(lab['streams'])==80


def test_package_verifier_refuses_corruption_without_creating_release():
    payload = b'local'
    manifest = {'files':{'demo.txt':sha256(payload).hexdigest()}}
    for changed in (False,True):
        stream = BytesIO()
        with ZipFile(stream,'w') as z:
            z.writestr(MANIFEST,json.dumps(manifest))
            z.writestr('demo.txt',b'changed' if changed else payload)
        if changed:
            with pytest.raises(ValueError,match='Corrupted'):
                verify_archive(stream,manifest)
        else:
            verify_archive(stream,manifest)
    assert 'CC BY-NC 4.0' in notices()

