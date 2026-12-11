# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Estimate the spatial range of a model's residual, from data alone.

The controlled experiment says the inflation is governed by how far the residual is spatially
correlated, relative to the block size. If that is true, the range is measurable before any blocked
cross-validation is run, and the inflation is predictable.

This module measures it: fit the model, take the probability residual, compute an empirical
semivariogram, and fit an exponential model to it. The fitted range is the number the experiment
says matters.
"""
from __future__ import annotations

import numpy as np


def residual(X, y, xy, model=None, seed=0):
    """Probability residual from an out-of-fold fit, so the residuals are not optimistic.

    A residual computed on the training data would be shrunk toward zero everywhere, which biases
    the variogram toward a shorter range. Out-of-fold prediction avoids that.
    """
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.model_selection import StratifiedKFold

    if model is None:
        model = HistGradientBoostingClassifier(
            learning_rate=0.08, max_iter=120, max_leaf_nodes=31,
            min_samples_leaf=40, random_state=seed)

    p = np.zeros(len(y))
    for train, test in StratifiedKFold(5, shuffle=True, random_state=seed).split(X, y):
        p[test] = model.fit(X[train], y[train]).predict_proba(X[test])[:, 1]
    return p - y


def semivariogram(dist, values, n_bins=20, max_pairs=400_000, seed=0):
    """Binned empirical semivariogram: half the mean squared difference within each distance bin."""
    rng = np.random.default_rng(seed)
    n = len(values)
    i = rng.integers(0, n, size=min(max_pairs, n * 40))
    j = rng.integers(0, n, size=len(i))
    keep = i != j
    i, j = i[keep], j[keep]

    d = dist[i, j]
    g = 0.5 * (values[i] - values[j]) ** 2

    edges = np.linspace(0, np.quantile(d, 0.95), n_bins + 1)
    which = np.digitize(d, edges) - 1
    centres, gamma, counts = [], [], []
    for b in range(n_bins):
        m = which == b
        if m.sum() < 30:
            continue
        centres.append(d[m].mean())
        gamma.append(g[m].mean())
        counts.append(int(m.sum()))
    return np.array(centres), np.array(gamma), np.array(counts)


def fit_range(dist, values, n_bins=20, seed=0):
    """Fit an exponential variogram and return its practical range.

    gamma(h) = nugget + sill * (1 - exp(-3 h / range))

    The factor of three makes the range the distance at which 95% of the sill is reached, which is
    the convention in geostatistics. Returned in the same units as ``dist``.
    """
    from scipy.optimize import curve_fit

    h, g, _ = semivariogram(dist, values, n_bins=n_bins, seed=seed)
    if len(h) < 4:
        return float("nan"), float("nan"), float("nan")

    def model(h, nugget, sill, rng_):
        return nugget + sill * (1.0 - np.exp(-3.0 * h / np.maximum(rng_, 1e-9)))

    p0 = [max(g.min(), 1e-6), max(g.max() - g.min(), 1e-6), float(np.median(h))]
    bounds = ([0.0, 0.0, float(h.min()) * 0.1], [np.inf, np.inf, float(h.max()) * 20.0])
    try:
        popt, _ = curve_fit(model, h, g, p0=p0, bounds=bounds, maxfev=20000)
    except Exception:
        return float("nan"), float("nan"), float("nan")
    return float(popt[2]), float(popt[0]), float(popt[1])


def pairwise_distance(xy):
    """Euclidean distance matrix for a small set of points."""
    diff = xy[:, None, :] - xy[None, :, :]
    return np.sqrt((diff ** 2).sum(-1))

def aggregate_residual(xy, r, cell):
    """Average the residual within spatial cells before looking at its variogram.

    A probability residual from a binary label carries irreducible variance of order p(1-p), which
    is around 0.25 for a balanced problem. That noise is independent between samples and swamps the
    spatial signal entirely: fitting a variogram to raw residuals returns the lower bound of the
    range every time. Averaging within cells divides the noise by the square root of the number of
    samples per cell, and leaves the smooth component almost untouched.
    """
    keys = (np.floor(xy[:, 0] / cell).astype(int).astype(str) + "_"
            + np.floor(xy[:, 1] / cell).astype(int).astype(str))
    uniq, inverse = np.unique(keys, return_inverse=True)
    counts = np.bincount(inverse)
    sums = np.bincount(inverse, weights=r)
    means = sums / counts

    centres = np.array([
        [float(k.split("_")[0]) * cell + cell / 2.0,
         float(k.split("_")[1]) * cell + cell / 2.0] for k in uniq
    ])
    keep = counts >= 5
    return centres[keep], means[keep], counts[keep]
