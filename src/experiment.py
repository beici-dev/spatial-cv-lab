# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""A controlled experiment on what drives the spatial cross-validation inflation.

Observational studies cannot separate the candidate causes, because on real data they move together.
On a public geochemical survey, adding coordinate noise lowered a locatability index from 25.0 to
17.9 while the measured inflation rose from 0.003 to 0.050; coarsening the location cells raised the
index from 18.0 to 24.3 while the inflation fell from 0.049 to 0.041. Two manipulations, opposite
directions, on the same data.

This module builds data where each factor is set independently:

* the **range** of the target's spatial structure, in kilometres;
* the **locatability**, the accuracy with which the features can recover a sample's position;
* the **block size**, relative to that range rather than in absolute terms.

Then it measures the inflation, random CV minus blocked CV, in each cell of the factorial design.
"""
from __future__ import annotations

import numpy as np


def smooth_field(xy: np.ndarray, scale: float, rng, n_waves: int = 24) -> np.ndarray:
    """A stationary random field on a plane, with correlation length roughly ``scale``.

    A sum of plane waves is cheap, needs no linear solve, and gives a field whose correlation length
    is set by the wavelengths rather than by a covariance model. That is enough for a controlled
    experiment: what matters is that the range can be dialled and known.
    """
    value = np.zeros(len(xy))
    for _ in range(n_waves):
        angle = rng.uniform(0, 2 * np.pi)
        wavelength = scale * rng.uniform(0.5, 2.0)
        phase = rng.uniform(0, 2 * np.pi)
        k = 2 * np.pi / wavelength
        value += np.sin(k * (xy[:, 0] * np.cos(angle) + xy[:, 1] * np.sin(angle)) + phase)
    return (value - value.mean()) / (value.std() + 1e-12)


def make_dataset(seed: int, n: int = 4000, extent: float = 1000.0,
                 covariate_range: float = 300.0, residual_range: float = 100.0,
                 locatability: float = 0.0, n_features: int = 4,
                 residual_weight: float = 1.0, prevalence: float = 0.5):
    """A classification problem in which each candidate cause can be switched off.

    The mechanism this isolates is the one the observational studies cannot: a spatially correlated
    **residual**. The covariates are smooth fields, so the model has real structure to learn. The
    label depends on that structure plus a second smooth field, the residual, whose range is
    ``residual_range``.

    Setting ``residual_range`` to zero leaves independent noise: there is then nothing local for a
    randomly held-out point to borrow from its neighbours, and the inflation should vanish. Turning
    it up makes the residual smooth in space, which is what lets a random split leak.

    ``locatability`` adds explicit position columns, so that its effect can be measured separately
    from the residual's.
    """
    rng = np.random.default_rng(seed)
    xy = rng.uniform(0, extent, size=(n, 2))

    X = np.column_stack([smooth_field(xy, covariate_range, rng) for _ in range(n_features)])
    weights = rng.normal(size=n_features)
    signal = X @ weights

    if residual_range > 0:
        signal = signal + residual_weight * smooth_field(xy, residual_range, rng)
    else:
        signal = signal + rng.normal(size=n)

    y = (signal > np.quantile(signal, 1.0 - prevalence)).astype(int)

    if locatability > 0:
        position = np.column_stack([(xy[:, 0] / extent - 0.5), (xy[:, 1] / extent - 0.5)])
        X = np.column_stack([X, locatability * position])
    return X, y, xy, signal


def measure(seed, block_km, extent=1000.0, **kwargs):
    """Random CV against blocked CV, on one synthetic dataset."""
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import GroupKFold, StratifiedKFold

    X, y, xy, _ = make_dataset(seed, extent=extent, **kwargs)
    if len(np.unique(y)) < 2:
        return None

    def model():
        return HistGradientBoostingClassifier(
            learning_rate=0.1, max_iter=80, max_leaf_nodes=31,
            min_samples_leaf=20, random_state=0)

    def cv(folds):
        oof = np.zeros(len(y))
        for train, test in folds:
            oof[test] = model().fit(X[train], y[train]).predict_proba(X[test])[:, 1]
        return roc_auc_score(y, oof)

    random_folds = list(StratifiedKFold(4, shuffle=True, random_state=0).split(X, y))
    cells = (np.floor(xy[:, 0] / block_km).astype(int).astype(str) + "_"
             + np.floor(xy[:, 1] / block_km).astype(int).astype(str))
    if len(np.unique(cells)) < 4:
        return None
    spatial_folds = list(GroupKFold(n_splits=4).split(X, y, cells))

    r, s = cv(random_folds), cv(spatial_folds)
    return {"random": r, "spatial": s, "inflation": r - s,
            "n_blocks": len(np.unique(cells))}
