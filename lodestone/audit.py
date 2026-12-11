# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright 2026 beici-dev
# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright 2026 beici-dev
"""The audit.

Given a prospectivity map and the data it was fitted on, return the numbers a drill programme
actually faces: how well the model ranks targets when the ground it has already seen is taken away,
how far the model's own error reaches across the map, and how much of the reported skill is
artefact.

The method is not a secret. It is a specific, published procedure, and its value comes from being
run rather than asserted.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, StratifiedKFold

HERE = pathlib.Path(__file__).resolve().parent
# the diagnostic lives in the parent package; there is one copy of it, not two
sys.path.insert(0, str(HERE.parent / "src"))
import diagnose


def haversine_km(lat1, lon1, lat2, lon2):
    from math import asin, cos, radians, sin, sqrt
    la1, lo1, la2, lo2 = map(radians, [lat1, lon1, lat2, lon2])
    h = sin((la2 - la1) / 2) ** 2 + cos(la1) * cos(la2) * sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * asin(sqrt(h))


class Audit:
    def __init__(self, frame, feature_columns, label_column, lat_column, lon_column,
                 block_km=100.0, buffer_km=None):
        self.frame = frame.reset_index(drop=True)
        self.features = feature_columns
        self.label = label_column
        self.lat = lat_column
        self.lon = lon_column
        self.block_km = block_km
        self.buffer_km = buffer_km

    def _model(self):
        return HistGradientBoostingClassifier(
            learning_rate=0.08, max_iter=120, min_samples_leaf=40,
            class_weight="balanced", random_state=0)

    def _project(self):
        lat = self.frame[self.lat].to_numpy(float)
        lon = self.frame[self.lon].to_numpy(float)
        return np.column_stack([lon * 111.32 * np.cos(np.radians(lat)), lat * 110.57])

    def _cv(self, folds):
        X = self.frame[self.features].to_numpy(np.float32)
        y = self.frame[self.label].to_numpy(int)
        oof = np.zeros(len(y))
        for train, test in folds:
            oof[test] = self._model().fit(X[train], y[train]).predict_proba(X[test])[:, 1]
        return roc_auc_score(y, oof), oof

    def reported(self, folds=5):
        X = self.frame[self.features].to_numpy(np.float32)
        y = self.frame[self.label].to_numpy(int)
        return self._cv(list(StratifiedKFold(folds, shuffle=True, random_state=0).split(X, y)))

    def blocked(self, folds=5):
        X = self.frame[self.features].to_numpy(np.float32)
        y = self.frame[self.label].to_numpy(int)
        xy = self._project()
        cell = (np.floor(xy[:, 0] / self.block_km).astype(int).astype(str) + "_"
                + np.floor(xy[:, 1] / self.block_km).astype(int).astype(str))
        return self._cv(list(GroupKFold(n_splits=folds).split(X, y, cell)))

    def residual_range(self, cell_km=None):
        X = self.frame[self.features].to_numpy(np.float32)
        y = self.frame[self.label].to_numpy(int)
        xy = self._project()
        _, oof = self.reported()
        r = oof - y
        step = cell_km or max(self.block_km / 2.0, 10.0)
        centres, means, counts = diagnose.aggregate_residual(xy, r, cell=step)
        if len(centres) < 8:
            return float("nan"), len(centres)
        estimate, nugget, sill = diagnose.fit_range(diagnose.pairwise_distance(centres), means)
        return float(estimate), len(centres)

    def locatability(self, grid=10):
        """Recover a spatial cell from the features, relative to chance.

        Reported with its own caveat: this number depends on the grid, so it is not comparable with
        a value published under a different partition.
        """
        X = self.frame[self.features].to_numpy(np.float32)
        xy = self._project()
        low = xy.min(axis=0)
        span = np.maximum(xy.max(axis=0) - low, 1e-9)
        index = np.clip((xy - low) / span * grid, 0, grid - 1e-9).astype(int)
        cell = index[:, 0] * grid + index[:, 1]

        counts = np.bincount(cell)
        keep = np.isin(cell, np.where(counts >= 5)[0])
        if keep.sum() < 50 or len(np.unique(cell[keep])) < 3:
            return float("nan")

        from sklearn.model_selection import cross_val_score
        accuracy = cross_val_score(self._model(), X[keep], cell[keep], cv=3,
                                   scoring="accuracy").mean()
        chance = np.bincount(cell[keep]).max() / keep.sum()
        return float(accuracy / chance)

    def report(self):
        reported, _ = self.reported()
        blocked, _ = self.blocked()
        loc = self.locatability()
        span, cells = self.residual_range()
        return {
            "samples": int(len(self.frame)),
            "positives": int(self.frame[self.label].sum()),
            "reported_random_cv_auc": round(reported, 4),
            "blocked_cv_auc": round(blocked, 4),
            "inflation": round(reported - blocked, 4),
            "block_km": self.block_km,
            "residual_range_km": round(span, 1),
            "residual_cells": cells,
            "locatability_x": round(loc, 2),
        }


def load(path):
    p = pathlib.Path(path)
    if p.suffix == ".parquet":
        return pd.read_parquet(p)
    return pd.read_csv(p)


def main(argv=None):
    ap = argparse.ArgumentParser(description="audit a prospectivity map")
    ap.add_argument("--data", required=True, help="parquet or csv with coordinates, label and features")
    ap.add_argument("--label", required=True)
    ap.add_argument("--lat", default="LAT")
    ap.add_argument("--lon", default="LONG")
    ap.add_argument("--features", nargs="*", default=None, help="default: every numeric column that is not label or coordinate")
    ap.add_argument("--block-km", type=float, default=100.0)
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)

    frame = load(args.data)
    features = args.features
    if not features:
        skip = {args.label, args.lat, args.lon}
        features = [c for c in frame.columns
                    if c not in skip and frame[c].dtype.kind in "fi"]
    # Only rows without a label or a position are unusable. Missing feature values are kept: the
    # gradient-boosted model handles them natively, and dropping every row that has one missing
    # value across eighty-six features leaves nothing at all.
    frame = frame.dropna(subset=[args.label, args.lat, args.lon])
    dropped = len(frame)
    if not dropped:
        sys.exit("no rows left after dropping missing labels and coordinates")

    audit = Audit(frame, features, args.label, args.lat, args.lon, block_km=args.block_km)
    result = audit.report()

    print()
    print("  samples                {0}".format(result["samples"]))
    print("  positives              {0}  ({1:.2%})".format(
        result["positives"], result["positives"] / result["samples"]))
    print()
    print("  reported random CV AUC {0}".format(result["reported_random_cv_auc"]))
    print("  blocked CV AUC         {0}   (blocks of {1:.0f} km)".format(
        result["blocked_cv_auc"], result["block_km"]))
    print("  inflation              {0:+.4f}".format(result["inflation"]))
    print()
    print("  residual range         {0:.1f} km over {1} cells".format(
        result["residual_range_km"], result["residual_cells"]))
    print("  locatability           {0:.2f}x chance (grid dependent, see note)".format(
        result["locatability_x"]))
    print()

    if args.out:
        pathlib.Path(args.out).write_text(json.dumps(result, indent=1), encoding="utf-8")
        print("  -> {0}".format(args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())