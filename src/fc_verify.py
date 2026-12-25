"""Recompute forecast metrics independently from Parquet, one session at a time."""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil

import numpy as np
import pandas as pd
import pyarrow.parquet as pq


def require(condition, description):
    if not condition:
        raise ValueError(description)


def hash_file(path):
    with path.open('rb') as f:
        data = sha256()
        for chunk in iter(lambda: f.read(2**20), b''):
            data.update(chunk)
        return data.hexdigest()


def summarize(folder, errors, extra, prefix):
    keys = [*extra, 'model', 'seed', 'h']
    raw_scores = []
    for pool in (True, False):
        by = keys if pool else ['driver', *keys]
        grouped = errors.groupby(by, as_index=False)[['sum_abs', 'sum_sq', 'n']].sum()
        grouped['scope'] = 'pooled' if pool else 'driver'
        if pool:
            grouped['driver'] = 'ALL'
        grouped['rmse'] = np.sqrt(grouped.sum_sq / grouped.n)
        grouped['mae'] = grouped.sum_abs / grouped.n
        reference = ['driver', 'h', *extra]
        base = grouped[grouped.model == 'Persistence'].set_index(reference)['rmse']
        grouped['gain_pct'] = [100*(1-score/base_value) if base_value > 0 else np.nan
                               for score, base_value in zip(grouped.rmse, base.reindex(
                                   pd.MultiIndex.from_frame(grouped[reference])).to_numpy())]
        raw_scores.append(grouped)
    metric_cols = ['mae','rmse','gain_pct']
    driver = raw_scores[1]
    macro = driver.groupby(keys, as_index=False).agg(n=('n','sum'), mae=('mae','mean'),
                                                   rmse=('rmse','mean'),
                                                   gain_pct=('gain_pct',lambda x: np.mean(x.to_numpy())))
    macro['scope'], macro['driver'] = 'macro', 'ALL'
    check = pd.concat([*raw_scores, macro], ignore_index=True)
    index = ['scope','driver',*keys]
    calc = check.set_index(index).sort_index()
    saved = pd.read_csv(folder/f'{prefix}metrics.csv').set_index(index).sort_index()
    pd.testing.assert_index_equal(calc.index, saved.index, exact=False)
    cols = ['n', *metric_cols]
    np.testing.assert_allclose(calc[cols], saved[cols], atol=1e-9, rtol=1e-10, equal_nan=True)
    seed_groups = [v for v in index if v != 'seed']
    expected = check.groupby(seed_groups)[metric_cols].mean()
    for name in metric_cols:
        expected[name+'_sd'] = check.groupby(seed_groups)[name].std()
    expected['seeds'] = check.groupby(seed_groups).size()
    expected['n'] = check.groupby(seed_groups).n.first()
    summary = pd.read_csv(folder/f'{prefix}summary.csv').set_index(seed_groups).sort_index()
    pd.testing.assert_index_equal(expected.index, summary.index, exact=False)
    np.testing.assert_allclose(expected, summary[expected.columns], atol=1e-9, rtol=1e-10, equal_nan=True)
    return dict(by_seed=len(saved), summaries=len(summary))


def audit(run):
    folder = run/'forecast'
    meta = json.loads((folder/'SUCCESS.json').read_text(encoding='utf8'))
    require(meta['run_id'] == run.name, 'Run ID mismatch')
    for name, digest in meta['hashes'].items():
        require(hash_file(folder/name) == digest, f'Changed {name}')
    parquet = pq.ParquetFile(folder/'predictions.parquet')
    paths = {pd.read_parquet(p, columns=['session']).session.iat[0]:p for p in (run/'data').glob('*.parquet')}
    combinations = {('Persistence',0), ('AR',0), ('ARIMA',0)}
    combinations.update((m,s) for m in ('LSTM-1','LSTM-6')
                         for s in ([42] if meta['smoke'] else [42,43,44]))
    count, acc, seen = 0, [], set()
    for k in range(parquet.num_row_groups):
        block = parquet.read_row_group(k).to_pandas()
        s, h, d = block.session.iat[0], int(block.h.iat[0]), block.driver.iat[0]
        require(block.session.eq(s).all() and block.h.eq(h).all() and (s,h) not in seen, 'Duplicate group')
        seen.add((s,h))
        source = pd.read_parquet(paths[s], columns=['driver','idx','seg','t','label','scenario','acc_x'])
        source = source.sort_values('idx').set_index('idx')
        require(block.driver.eq(d).all() and source.driver.eq(d).all(), 'Wrong driver')
        require(h in [5,10,20], 'Unexpected horizon')
        expected_role = 'validation' if meta['smoke'] else 'test'
        expected_driver = 'D2' if meta['smoke'] else f'D{block.fold.iat[0]}'
        require(block.partition.eq(expected_role).all() and expected_driver == d, 'Wrong fold or role')
        discontinuity = source.seg.ne(source.seg.shift()) | source.index.to_series().diff().ne(1)
        groups = discontinuity.cumsum()
        expected = source.index[(groups.groupby(groups).cumcount()>=49) &
                                (groups.groupby(groups).cumcount(ascending=False)>=h)].to_numpy()
        pairs = set(block[['model','seed']].drop_duplicates().itertuples(index=False, name=None))
        require(pairs == combinations, 'Missing model or seed')
        require(len(block) == len(combinations) * len(expected), 'Window count mismatch')
        ticks = block.idx.to_numpy()
        require(np.array_equal(ticks, np.tile(expected,len(combinations))), 'Wrong origin indices')
        require(not block.duplicated(['model','seed','idx']).any(), 'Duplicate predictions')
        require(np.array_equal(block.target_idx.to_numpy(), ticks+h), 'Wrong target indices')
        origin, target = source.loc[ticks], source.loc[ticks+h]
        np.testing.assert_allclose(block.origin_t, origin.t, rtol=0, atol=1e-6)
        np.testing.assert_allclose(block.target_t, target.t, rtol=0, atol=1e-6)
        np.testing.assert_allclose(block.y, target.acc_x, rtol=0, atol=1e-12)
        for column in ('seg','label','scenario'):
            require(np.array_equal(block[column], target[column]), f'Wrong target {column}')
        naive = block[block.model.eq('Persistence')]
        np.testing.assert_allclose(naive.pred, source.loc[naive.idx].acc_x, atol=1e-12)
        residual = block.pred - block.y
        require(np.isfinite(residual).all(), 'Invalid residual')
        block['ae'], block['se'] = residual.abs(), residual**2
        group = ['driver','model','seed','h','label','scenario']
        acc.append(block.groupby(group, as_index=False).agg(
            sum_abs=('ae','sum'), sum_sq=('se','sum'), n=('ae','size')))
        count += len(block)
    if not meta['smoke']:
        for session,path in paths.items():
            local = pd.read_parquet(path, columns=['seg','idx'])
            gaps = (local.seg.ne(local.seg.shift()) | local.idx.diff().ne(1)).cumsum()
            longest = gaps.value_counts().max()
            for h in [5,10,20]:
                require(((session,h) in seen) == (longest >= 50+h), 'Missing usable session')
    require(count == meta['rows'], 'Wrong row count')
    data = pd.concat(acc, ignore_index=True)
    checks = {name: summarize(folder, data, extra, prefix) for name, extra, prefix in [
        ('all', [], ''), ('target_event', ['label'], 'event_'), ('scenario', ['scenario'], 'scenario_')]}
    result = dict(run_id=meta['run_id'], smoke=meta['smoke'], rows=count, sessions=len({s for s,h in seen}),
                  models_and_seeds=len(combinations), checked_tables=checks,
                  script_sha256=hash_file(Path(__file__)), predictions_sha256=meta['hashes']['predictions.parquet'],
                  status='verified')
    shutil.copyfile(__file__, folder/'fc_verify.py')
    (folder/'qa.json').write_text(json.dumps(result, indent=2), encoding='utf8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir', type=Path, required=True)
    print(audit(parser.parse_args().run_dir))

