"""Deterministic fixtures test invariants, not experimental data."""
import numpy as np
import pandas as pd
import pytest
from pathlib import Path
from src.ingest import align, reference, events, CHANNELS

def sample():
    t=np.arange(0,20_000_000,2237)
    t=t[(t<9_000_000)|(t>10_000_000)]
    a=np.column_stack([np.sin(t/c) for c in [1e6,2e6,3e6]])
    return t,a

@pytest.mark.parametrize("tick",[20,61,89,121,156,190])
def test_causal_at_gap_and_boundary(tick):
    t,a=sample()
    d,_=align(t,a,t,a)
    b=a.copy()
    b[t>tick*100000]+=321
    x,_=align(t,b,t,b)
    assert d.source_us.le(d.idx*100000).all()
    # At 9.0s the last reading is still younger than 50ms, until the hold expires.
    assert d.idx.eq(90).any()
    assert not d.idx.between(91,120).any()
    assert d.seg.nunique()==2
    np.testing.assert_allclose(d.loc[d.idx<=tick,CHANNELS],x.loc[x.idx<=tick,CHANNELS],atol=1e-12)

def test_reference_unknown():
    proc=pd.DataFrame({'timestamp':pd.date_range('2026-01-01',periods=8,freq='100ms'),
                       'event':['', 'None','braking','braking','braking','None','bump','curve'],
                       'driving_behaviour':['normal']*5+['None']*3})
    d=pd.DataFrame(dict(idx=range(8),session='s',driver='D2',seg=[0]*4+[1]*4))
    start=int(np.datetime64('2026-01-01','us').astype(int))
    reference(proc,d,start)
    assert d.label.tolist()==[-1,0,2,2,2,-1,-1,3]
    assert events(d).n.tolist()==[2,1,1]
    reference(proc.drop(columns='event'),d,start)
    assert (d.label==-1).all()
