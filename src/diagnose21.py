"""Evidence for the paired comparisons, without any further model selection."""
from pathlib import Path
import argparse
import pandas as pd
import numpy as np
from .recognition import read_json,write_json,sha


def run(out):
    lab=read_json(out/'lab.json')
    assert sha(out/'lab.json')==read_json(out/'web_check.json')['sha256']
    folder=out/'recognition'
    rows=[]
    for case in lab['events']:
        model_hits={key:val is not None for key,val in case['matches'].items()}
        rows.append({k:case[k] for k in ('session','driver','label','start','end')}|model_hits)
    m=pd.DataFrame(rows)
    m.to_csv(out/'pairs.csv',index=False)
    contrasts=[]
    for model in ('RF','LR','ET'):
        for label,part in [(0,m),*m.groupby('label')]:
            a,b=part[model],part['ET-hold']
            contrasts.append(dict(reference=model,label=label if label else 'all',events=len(part),
                 both=int((a&b).sum()),gained=int((~a&b).sum()),lost=int((a&~b).sum()),neither=int((~a&~b).sum())))
    pd.DataFrame(contrasts).to_csv(out/'contrasts.csv',index=False)
    # Count every same-class overlapping piece before one-to-one IoU matching.
    table=pd.read_csv(folder/'events.csv')
    details=[]
    for (model,session,seg,block),d in table.groupby(['model','session','seg','eval_block']):
        truth=d[d.y.notna()]
        alerts=d[d.pred.notna()]
        for e in truth.itertuples():
            count=((alerts.pred==e.y)&(alerts.pred_start_s<e.end_s)&(alerts.pred_end_s>e.start_s)).sum()
            details.append(dict(model=model,driver=e.driver,session=session,seg=seg,eval_block=block,
                label=int(e.y),start=e.start_s,end=e.end_s,matched=e.status=='matched',pieces=int(count)))
    pieces=pd.DataFrame(details)
    pieces.to_csv(out/'overlap.csv',index=False)
    assert pieces.groupby('model').size().eq(len(m)).all()
    summary={}
    for name,part in pieces.groupby('model'):
        summary[name]=dict(zero=int((part.pieces==0).sum()),one=int((part.pieces==1).sum()),
                           multiple=int((part.pieces>=2).sum()),max_pieces=int(part.pieces.max()))
    v=pd.read_csv(folder/'validation.csv')
    shared=v[(v.model=='ET')&v.selected].merge(v[v.model=='ET-hold'],on=['fold','threshold'],
                                                  suffixes=('_direct','_hold'),validate='one_to_one')
    cols=['fold','threshold','macro_f1_direct','macro_f1_hold','false_alarms_direct','false_alarms_hold']
    shared[cols].to_csv(out/'shared_validation.csv',index=False)
    assert len(shared)==5
    wrong=[]
    for b in lab['bands']:
        if not .85<=b['coverage']<=.95:
            wrong.append({k:b[k] for k in ('driver','h','coverage')})
    result=dict(contrasts=contrasts,overlap=summary,validation_at_et_cutoff=shared[cols[2:]].mean().to_dict(),
                outside_85_to_95=wrong)
    write_json(out/'diagnostics.json',result)
    print(summary,wrong)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=Path('results/qm21'))
    run(parser.parse_args().out)
