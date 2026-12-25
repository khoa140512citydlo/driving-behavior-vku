"""Causal windows, pooled statistical models and independent diagnostics."""
from __future__ import annotations

from dataclasses import dataclass
import warnings

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.innovations.arma_innovations import arma_innovations

HZ = 10
H = np.array([5, 10, 20])
HISTORY = 50
CHANNELS = ['acc_x', 'acc_y', 'acc_z', 'gyro_x', 'gyro_y', 'gyro_z']
SEEDS = (42, 43, 44)
TRAIN_STRIDE = 5
AR_LAGS = (5, 10, 20, 50)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def split(fold):
    drivers = [f'D{i}' for i in range(1, 6)]
    check(fold in range(1, 6), 'Invalid fold')
    test, val = drivers[fold - 1], drivers[fold % 5]
    return {'train': [d for d in drivers if d not in (test, val)],
            'validation': [val], 'test': [test]}


@dataclass
class Panel:
    """Rows may be adjacent in memory, never across a window or a filter state."""
    rows: pd.DataFrame
    x: np.ndarray
    intervals: list[tuple[int, int]]

    @classmethod
    def from_frame(cls, rows):
        rows = rows.sort_values(['driver', 'session', 'idx'], kind='stable').reset_index(drop=True)
        check(len(rows) > 0, 'Empty partition')
        check(not rows.duplicated(['session', 'idx']).any(), 'Duplicate session/index')
        check(rows.groupby('session').driver.nunique().eq(1).all(), 'Session shared across drivers')
        check(rows[['session', 'driver', 'seg', 'scenario', 'idx', 't']].notna().all().all(),
              'Missing metadata')
        idx = rows.idx.to_numpy()
        check(np.all(idx == idx.astype('int64')), 'Non-integer ticks')
        check(np.allclose(idx / HZ, rows.t, rtol=0, atol=1e-6), 'Expected 10 Hz ticks')
        x = np.ascontiguousarray(rows[CHANNELS], dtype=np.float64)
        check(np.isfinite(x).all(), 'Non-finite sensor data')
        same = (rows.session.eq(rows.session.shift()) & rows.seg.eq(rows.seg.shift()) &
                rows.idx.diff().eq(1)).fillna(False)
        edges = np.r_[np.flatnonzero(~same.to_numpy(dtype=bool)), len(rows)]
        intervals = [(int(i), int(j)) for i, j in zip(edges, edges[1:])]
        return cls(rows, x, intervals)

    def origins(self, history=HISTORY, ahead=5, stride=1):
        """At least ahead future ticks. Track available horizons separately."""
        where, room = [], []
        for i, j in self.intervals:
            ix = np.arange(i + history - 1, j - ahead, stride, dtype=np.int64)
            where.append(ix)
            room.append(j - 1 - ix)
        return np.concatenate(where), np.concatenate(room)

    def segments(self):
        # A train segment needs at least one complete 5s to 2s training pair.
        return [(i, j) for i, j in self.intervals if j - i >= HISTORY + max(H)]

    def stats(self):
        train = np.concatenate([self.x[i:j] for i, j in self.segments()])
        mean, std = train.mean(axis=0), train.std(axis=0)
        check(std[0] > 1e-12, 'Constant training target')
        return dict(mean=mean.tolist(), std=np.where(std > 1e-12, std, 1.).tolist(),
                    n=len(train), segments=len(self.segments()))

    def windows(self, origins, history, channels=1):
        v = np.lib.stride_tricks.sliding_window_view(self.x[:, :channels], history, axis=0)
        return v[origins - history + 1].transpose(0, 2, 1)

    def training_series(self):
        return [self.x[i:j, 0] for i, j in self.segments()]


def validation_metrics(panel, origins, room, pred):
    """Use the largest valid set separately for each horizon."""
    check(pred.shape == (len(origins), 3), 'Forecast shape does not match origins')
    rmses = []
    for k, h in enumerate(H):
        valid = room >= h
        check(np.any(valid), f'No validation origins for horizon {h}')
        rmses.append(float(np.sqrt(np.mean((panel.x[origins[valid]+h, 0] - pred[valid, k])**2))))
    return {'rmse_' + str(h): rmse for h, rmse in zip(H, rmses)} | {'score': float(np.mean(rmses))}


def fit_ar(series, p):
    """Per-segment lag rows, one common least squares fit with intercept."""
    pairs = np.concatenate([np.lib.stride_tricks.sliding_window_view(y, p+1)
                            for y in series if len(y) > p])
    x = np.column_stack((np.ones(len(pairs)), pairs[:, :-1]))
    return np.linalg.lstsq(x, pairs[:, -1], rcond=None)[0]


def ar_predict(params, history):
    """History ordered oldest to newest, recursively feed forecasts back."""
    p = len(params) - 1
    check(history.shape[1] >= p, 'AR needs longer histories')
    basis = np.eye(p + 1)
    future = np.zeros((p+max(H), p+1))
    future[:p] = basis[1:]
    for k in range(max(H)):
        future[p+k] = params[0]*basis[0] + params[1:] @ future[k:k+p]
    maps = future[p + H - 1]
    return history[:, -p:] @ maps[:, 1:].T + maps[:, 0]


def select_ar(series, validation, origins, room, history, candidates=None):
    windows = validation.windows(origins, history)[:, :, 0]
    scores, options = [], []
    for p in AR_LAGS:
        if p > history:
            continue
        coef = fit_ar(series, p) if candidates is None else candidates[p]
        pred = ar_predict(coef, windows)
        scores.append(dict(history=history, model='AR', order=p,
                           **validation_metrics(validation, origins, room, pred)))
        options.append((p, coef))
    k = min(range(len(scores)), key=lambda j: scores[j]['score'])
    return scores, dict(options), options[k]


def _buckets(series):
    # Columns are independent series. Padding affects no earlier innovation
    # and is masked out of likelihood. Grouping limits redundant computation.
    groups = {}
    for y in series:
        groups.setdefault(len(y).bit_length(), []).append(y)
    for group in groups.values():
        sizes = np.array([len(y) for y in group])
        block = np.zeros((max(sizes), len(sizes)), order='F')
        for j, y in enumerate(group):
            block[:len(y), j] = y
        mask = np.arange(max(sizes))[:, None] < sizes
        yield block, mask, mask.sum(axis=1)


def _profile_likelihood(buckets, n, mu, ar, ma):
    """Exact stationary ARMA likelihood, common innovation variance profiled out."""
    ss, logdiag = 0., 0.
    for block, mask, count in buckets:
        residuals, variance = arma_innovations(block - mu, ar, ma, sigma2=1.)
        ss += np.sum(np.square(residuals) * mask / variance[:, None])
        logdiag += np.log(variance) @ count
    sigma2 = max(float(ss / n), 1e-14)
    return float(.5 * (n * (1. + np.log(2 * np.pi * sigma2)) + logdiag)), sigma2


def fit_arima(series, d):
    """Maximize the joint likelihood of all segments, conditional on initial
    levels when d=1. PACF coordinates enforce stationarity and invertibility.
    """
    check(d in (0, 1), 'Unsupported integration order')
    base = [np.diff(y) if d else y for y in series]
    data = list(_buckets(base))
    n = sum(map(len, base))
    center = sum(y.sum() for y in base)/n if d == 0 else 0.
    init_ar = fit_ar(base, 2)[1:][::-1]
    beta = np.clip(init_ar[1], -.96, .96)
    alpha = np.clip(init_ar[0] / (1.-beta), -.96, .96)
    init = np.arctanh([alpha, beta, .2])
    if d == 0:
        init = np.r_[init, center]

    def decode(z):
        a, b, ma = np.tanh(z[:3])
        return (float(z[3]) if d == 0 else 0.), np.array([a*(1.-b), b]), np.array([ma])

    def objective(z):
        return _profile_likelihood(data, n, *decode(z))[0] / n

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        opt = minimize(objective, init, method='L-BFGS-B',
                       bounds=[(-5., 5.)]*3 + ([(None, None)] if not d else []),
                       options={'maxiter': 120, 'ftol': 1e-11, 'gtol': 1e-7})
    mu, ar, ma = decode(opt.x)
    nll, sigma2 = _profile_likelihood(data, n, mu, ar, ma)
    params = np.r_[ar, ma, sigma2] if d else np.r_[mu, ar, ma, sigma2]
    check(np.isfinite(params).all() and np.isfinite(nll), 'Invalid ARIMA optimizer result')
    return dict(d=d, params=params.tolist(), llf=-nll, n=n, segments=len(series),
                converged=bool(opt.success), iterations=int(opt.nit), status=str(opt.message),
                warnings=[str(w.message) for w in caught])


def direct_arima(info, y, residuals=False):
    """Direct Statsmodels reference with exact diffuse initialization for d=1."""
    d = info['d']
    model = ARIMA(np.asarray(y), order=(2, d, 1), trend='n' if d else 'c')
    if d:
        model.use_exact_diffuse = True
        model.loglikelihood_burn = 0
        model.initialize_default()
    result = model.filter(info['params'])
    if residuals:
        return np.asarray(result.resid)[d:]
    return np.asarray(result.forecast(steps=int(max(H))))[H-1]


def arima_map(info, val_histories):
    # Fixed-parameter forecasts are affine in the observed history. Build the
    # exact linear operator on coordinate vectors, then check actual histories.
    size = val_histories.shape[1]
    b = direct_arima(info, np.zeros(size))
    w = np.vstack([direct_arima(info, unit)-b for unit in np.eye(size)])
    chosen = np.linspace(0, len(val_histories)-1, min(24, len(val_histories)), dtype=int)
    subset = val_histories[chosen]
    ref = np.vstack([direct_arima(info, hist) for hist in subset])
    error = float(np.max(np.abs(subset @ w + b - ref)))
    ok = len(chosen) >= 20 and error <= 1e-6
    return info | dict(affine=ok, bias=b.tolist(), weights=w.tolist(),
                       n_checked=len(chosen), max_abs_difference=error)


def arima_predict(info, histories):
    if info['affine']:
        return histories @ np.asarray(info['weights']) + np.asarray(info['bias'])
    return np.vstack([direct_arima(info, hist) for hist in histories])


def diagnostics(train, ar, arima):
    """Within-segment one-step training errors only, never overlapping h-step errors."""
    p = len(ar) - 1
    result = []
    for i, j in train.segments():
        y = train.x[i:j, 0]
        windows = np.lib.stride_tricks.sliding_window_view(y, p+1)
        residual = windows[:, -1] - windows[:, :-1] @ ar[1:] - ar[0]
        for name, errors, df in [('AR', residual, p), ('ARIMA', direct_arima(arima, y, True), 3)]:
            meta = dict(model=name, session=str(train.rows.session.iat[i]),
                        seg=int(train.rows.seg.iat[i]), first_idx=int(train.rows.idx.iat[i]),
                        n=len(errors), model_df=df)
            lags = [k for k in (max(20, df+5), max(40, df+10)) if k <= len(errors)//5]
            if not lags or errors.std() < 1e-12:
                result.append(meta | dict(status='too_short_or_constant'))
                continue
            lb = acorr_ljungbox(errors, lags=lags, model_df=df, return_df=True)
            for k in lags:
                result.append(meta | dict(lag=int(k), stat=float(lb.loc[k, 'lb_stat']),
                                          pvalue=float(lb.loc[k, 'lb_pvalue']), status='ok'))
    return result

