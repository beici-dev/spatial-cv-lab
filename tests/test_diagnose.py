# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Tests for the diagnostic module.

The estimator is the part of this project most likely to be reused on real data, so its properties
are asserted rather than assumed: it should recover a known range, it should be robust to the
binomial noise that a probability residual carries, and it should degrade visibly rather than return
a confident wrong number.
"""
import pathlib
import sys

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
import diagnose
import experiment


def test_pairwise_distance_is_symmetric_with_zero_diagonal():
    xy = np.array([[0.0, 0.0], [3.0, 0.0], [0.0, 4.0]])
    d = diagnose.pairwise_distance(xy)
    assert np.allclose(d, d.T)
    assert np.allclose(np.diag(d), 0.0)
    assert d[0, 1] == pytest.approx(3.0)
    assert d[1, 2] == pytest.approx(5.0)


def test_semivariogram_rises_with_distance():
    """For a correlated field, pairs further apart differ more, so gamma rises then flattens."""
    rng = np.random.default_rng(0)
    xy = rng.uniform(0, 1000, size=(800, 2))
    field = experiment.smooth_field(xy, 150.0, rng)
    h, g, _ = diagnose.semivariogram(diagnose.pairwise_distance(xy), field)
    assert len(h) >= 5
    assert g[0] < g[-1]


def test_fit_range_recovers_a_known_length():
    """The estimator must return roughly the generator's scale for mid-range lengths."""
    rng = np.random.default_rng(1)
    xy = rng.uniform(0, 1000, size=(1200, 2))
    field = experiment.smooth_field(xy, 200.0, rng)
    est, nugget, sill = diagnose.fit_range(diagnose.pairwise_distance(xy), field)
    assert np.isfinite(est)
    assert 60 < est < 600, est
    assert sill > 0


def test_too_few_bins_returns_nan():
    xy = np.array([[0.0, 0.0], [1.0, 0.0]])
    est, _, _ = diagnose.fit_range(diagnose.pairwise_distance(xy), np.array([0.0, 1.0]))
    assert np.isnan(est)


def test_residual_is_centred_and_bounded():
    X, y, xy, _ = experiment.make_dataset(0, n=800, residual_range=100.0)
    r = diagnose.residual(X, y, xy)
    assert len(r) == len(y)
    assert r.min() >= -1.0 - 1e-6
    assert r.max() <= 1.0 + 1e-6
    assert abs(r.mean()) < 0.25


def test_aggregation_removes_the_binomial_noise():
    """This is the step the whole diagnostic depends on.

    Raw probability residuals from a binary label are dominated by Bernoulli noise, and a variogram
    fitted to them returns the lower bound of the search range. Aggregating within cells must
    change that, which is visible as a much lower nugget-to-sill ratio.
    """
    X, y, xy, field = experiment.make_dataset(0, n=3000, residual_range=100.0)
    r = diagnose.residual(X, y, xy)

    raw_est, raw_nugget, raw_sill = diagnose.fit_range(diagnose.pairwise_distance(xy), r)
    centres, means, counts = diagnose.aggregate_residual(xy, r, cell=50.0)
    assert len(centres) >= 30

    agg_est, agg_nugget, agg_sill = diagnose.fit_range(
        diagnose.pairwise_distance(centres), means)

    if np.isfinite(raw_sill) and raw_sill > 0 and np.isfinite(agg_sill) and agg_sill > 0:
        assert agg_nugget / agg_sill < raw_nugget / raw_sill


def test_aggregation_drops_thin_cells():
    rng = np.random.default_rng(0)
    xy = rng.uniform(0, 100, size=(200, 2))
    r = rng.normal(size=200)
    centres, means, counts = diagnose.aggregate_residual(xy, r, cell=50.0)
    assert (counts >= 5).all()
