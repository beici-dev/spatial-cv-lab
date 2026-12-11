# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Tests for the synthetic experiment.

These check the generator rather than the findings. If the generator stops producing data with the
properties it claims, every conclusion drawn from the factorial run is void, so the properties are
asserted directly: a field's correlation length, the effect of the residual switch, and the recovery
of a known signal.
"""
import pathlib
import sys

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
import experiment


def test_smooth_field_is_standardised():
    rng = np.random.default_rng(0)
    xy = rng.uniform(0, 1000, size=(2000, 2))
    f = experiment.smooth_field(xy, 100.0, rng)
    assert f.mean() == pytest.approx(0.0, abs=0.05)
    assert f.std() == pytest.approx(1.0, abs=0.05)


def test_longer_scale_gives_smoother_field():
    """A field with a longer correlation length changes less between nearby points."""
    rng = np.random.default_rng(1)
    xy = rng.uniform(0, 1000, size=(1500, 2))
    near = xy + rng.normal(scale=5.0, size=xy.shape)

    def roughness(scale):
        f1 = experiment.smooth_field(xy, scale, np.random.default_rng(2))
        f2 = experiment.smooth_field(near, scale, np.random.default_rng(2))
        return np.abs(f1 - f2).mean()

    assert roughness(400.0) < roughness(25.0)


def test_residual_switch_changes_the_label():
    """Residual range zero and residual range large must not give the same labels."""
    a = experiment.make_dataset(0, residual_range=0.0, n=1500)
    b = experiment.make_dataset(0, residual_range=800.0, n=1500)
    assert not np.array_equal(a[1], b[1])


def test_labels_are_balanced():
    _, y, _, _ = experiment.make_dataset(0, n=2000, residual_range=100.0)
    assert abs(y.mean() - 0.5) < 0.03


def test_features_predict_the_label():
    """The task must be learnable, or the inflation measurement is meaningless."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import cross_val_score

    X, y, _, _ = experiment.make_dataset(0, n=2000, residual_range=100.0)
    auc = cross_val_score(LogisticRegression(), X, y, cv=3, scoring="roc_auc").mean()
    assert auc > 0.65


def test_position_columns_are_optional():
    a = experiment.make_dataset(0, locatability=0.0, n=500)
    b = experiment.make_dataset(0, locatability=5.0, n=500)
    assert a[0].shape[1] == 4
    assert b[0].shape[1] == 6


def test_measure_returns_a_plausible_inflation():
    r = experiment.measure(0, block_km=100.0, residual_range=100.0)
    assert r is not None
    assert 0.0 <= r["random"] <= 1.0
    assert 0.0 <= r["spatial"] <= 1.0
    assert r["inflation"] == pytest.approx(r["random"] - r["spatial"])
    assert r["n_blocks"] >= 4


def test_too_few_blocks_returns_none():
    assert experiment.measure(0, block_km=5000.0, residual_range=100.0) is None
