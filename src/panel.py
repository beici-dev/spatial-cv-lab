"""Does the two-condition result hold in the time dimension?

A reader asked whether a market-wide variable that carries the same value for every stock on a given
day inflates a random split the way coordinates do. The question is well posed, and panel data
carries two leakage structures that are easy to conflate.

  same-day group leakage   a day appears once per stock, so a random split over rows puts the same
                           day in training and test many times. Grouping by day removes it.
  time autocorrelation     adjacent days resemble each other, so a model can interpolate across the
                           boundary between a training and a test period. Grouping by day does not
                           remove this; only contiguous time blocks do.

The first is what a VIX-like feature invites. The second is what a time-series split is for. This
script measures both, with three splits on the same data:

  random         uniform at random over rows, the naive baseline
  group by day   GroupKFold on the calendar day
  time blocks    contiguous blocks of days, the rule a live strategy actually faces

Three dials:
  market_strength  how much of the label a day-level factor explains, holding the features fixed
  residual_ar      autocorrelation of the model's residual in time
  cross_section    correlation of the residual across stocks on the same day
"""
import json
import pathlib

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, StratifiedKFold

OUT = pathlib.Path(__file__).resolve().parent.parent / "out"


def ar1(n, rho, rng):
    """A unit-variance AR(1) series."""
    x = np.empty(n)
    x[0] = rng.normal()
    innovation = np.sqrt(max(1.0 - rho ** 2, 0.0))
    for t in range(1, n):
        x[t] = rho * x[t - 1] + innovation * rng.normal()
    return x


def panel(seed, n_stocks=60, n_days=600, market_strength=1.0, residual_ar=0.0,
          cross_section=0.0, feature_noise=0.3):
    rng = np.random.default_rng(seed)

    market = ar1(n_days, 0.95, rng)
    stock_factor = rng.normal(size=n_stocks)

    rows_stock = np.repeat(np.arange(n_stocks), n_days)
    rows_day = np.tile(np.arange(n_days), n_stocks)
    n = n_stocks * n_days

    day_shock = ar1(n_days, residual_ar, rng) if residual_ar > 0 else rng.normal(size=n_days)
    own_shock = rng.normal(size=n)
    residual = np.sqrt(cross_section) * day_shock[rows_day] + np.sqrt(1.0 - cross_section) * own_shock
    residual /= residual.std()

    latent = market_strength * market[rows_day] + 0.6 * stock_factor[rows_stock] + residual
    label = (latent > np.quantile(latent, 0.7)).astype(int)

    X = np.empty((n, 4))
    X[:, 0] = market[rows_day] + feature_noise * rng.normal(size=n)   # the VIX analogue
    X[:, 1] = stock_factor[rows_stock] + feature_noise * rng.normal(size=n)
    X[:, 2] = rng.normal(size=n)
    X[:, 3] = rng.normal(size=n)
    return X, label, rows_day, rows_stock


def cv_auc(X, y, folds):
    oof = np.zeros(len(y))
    for train, test in folds:
        model = HistGradientBoostingClassifier(
            learning_rate=0.1, max_iter=120, min_samples_leaf=25,
            class_weight="balanced", random_state=0)
        oof[test] = model.fit(X[train], y[train]).predict_proba(X[test])[:, 1]
    return roc_auc_score(y, oof)


def splits(X, y, day, n_blocks=8):
    random_folds = list(StratifiedKFold(4, shuffle=True, random_state=0).split(X, y))
    day_folds = list(GroupKFold(n_splits=4).split(X, y, day))
    block = (day * n_blocks // (day.max() + 1))
    block_folds = list(GroupKFold(n_splits=n_blocks).split(X, y, block))
    return random_folds, day_folds, block_folds


def measure(seed, **kwargs):
    X, y, day, _ = panel(seed, **kwargs)
    r, d, b = splits(X, y, day)
    base = cv_auc(X, y, r)
    return (base - cv_auc(X, y, d), base - cv_auc(X, y, b), base)


if __name__ == "__main__":
    print(f"{'市场':>6}{'残差AR':>7}{'横截面':>7}{'随机AUC':>9}{'虚高/按日':>11}{'虚高/时间块':>12}")
    rows = []
    for market_strength in (0.0, 2.0):
        for residual_ar in (0.0, 0.9):
            for cross_section in (0.0, 0.3):
                got = [measure(s, market_strength=market_strength, residual_ar=residual_ar,
                               cross_section=cross_section) for s in (0, 1)]
                gaps_day = float(np.mean([g[0] for g in got]))
                gaps_block = float(np.mean([g[1] for g in got]))
                base = float(np.mean([g[2] for g in got]))
                rows.append({"market": market_strength, "residual_ar": residual_ar,
                             "cross_section": cross_section,
                             "random_auc": round(base, 4),
                             "gap_by_day": round(gaps_day, 4),
                             "gap_by_block": round(gaps_block, 4)})
                print(f"{market_strength:>6.1f}{residual_ar:>7.1f}{cross_section:>7.1f}"
                      f"{base:>9.4f}{gaps_day:>+11.4f}{gaps_block:>+12.4f}", flush=True)
    (OUT / "panel_leakage.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print("\n-> out/panel_leakage.json")
