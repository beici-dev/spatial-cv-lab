# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Two measurements on real data, using the diagnostic module.

1. On California housing, does adding coordinate columns move locatability and inflation in the same
   direction, as the controlled experiment predicts?
2. If it does, is the locatability index itself a fixed property of the data, or does it depend on
   how position is defined?

The answer to the second question turns out to matter for the first.
"""
import json, pathlib, sys

import numpy as np
from sklearn.datasets import fetch_california_housing
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, StratifiedKFold, cross_val_score

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import diagnose

OUT = pathlib.Path(__file__).resolve().parent.parent / "out"
OUT.mkdir(exist_ok=True)

FEATURES = ["MedInc", "HouseAge", "AveRooms", "AveBedrms", "Population", "AveOccup"]


def load():
    frame = fetch_california_housing(as_frame=True).frame
    y = (frame.MedHouseVal > frame.MedHouseVal.quantile(0.80)).astype(int).to_numpy()
    xy = np.column_stack([
        frame.Longitude.to_numpy() * 111.32 * np.cos(np.radians(35)),
        frame.Latitude.to_numpy() * 110.57,
    ])
    return frame, y, xy


def locatability(X, cell, min_per_cell=10):
    _, code = np.unique(cell, return_inverse=True)
    counts = np.bincount(code)
    keep = counts[code] >= min_per_cell
    Xk, ck = X[keep], code[keep]
    _, ck = np.unique(ck, return_inverse=True)
    acc = cross_val_score(HistGradientBoostingClassifier(max_iter=40, random_state=0),
                          Xk, ck, cv=3, scoring="accuracy").mean()
    return float(acc / (np.bincount(ck).max() / len(ck)))


def inflation(X, y, cell):
    def cv(folds):
        oof = np.zeros(len(y))
        for train, test in folds:
            m = HistGradientBoostingClassifier(max_iter=120, random_state=0)
            oof[test] = m.fit(X[train], y[train]).predict_proba(X[test])[:, 1]
        return roc_auc_score(y, oof)

    r = cv(list(StratifiedKFold(5, shuffle=True, random_state=0).split(X, y)))
    s = cv(list(GroupKFold(n_splits=5).split(X, y, cell)))
    return r - s


def main():
    frame, y, xy = load()
    block = 55.0
    cell = (np.floor(xy[:, 0] / block).astype(int).astype(str) + "_"
            + np.floor(xy[:, 1] / block).astype(int).astype(str))

    rows = []
    for label, cols in (("without coordinates", FEATURES),
                        ("with coordinates", FEATURES + ["Latitude", "Longitude"])):
        X = frame[cols].to_numpy(np.float32)
        L = locatability(X, cell)
        gap = inflation(X, y, cell)
        r = diagnose.residual(X, y, xy)
        centres, means, _ = diagnose.aggregate_residual(xy, r, cell=block)
        rng = float("nan")
        if len(centres) >= 8:
            rng, _, _ = diagnose.fit_range(diagnose.pairwise_distance(centres), means)
        rows.append({"condition": label, "locatability": round(L, 2),
                     "residual_range_km": round(rng, 1), "inflation": round(gap, 4)})
        print(rows[-1], flush=True)

    # the grid dependence of the index itself
    grid_rows = []
    X = frame[FEATURES + ["Latitude", "Longitude"]].to_numpy(np.float32)
    for side in (2, 3, 5, 8, 11, 20, 40):
        lat_b = np.floor((frame.Latitude - frame.Latitude.min()) /
                         (frame.Latitude.max() - frame.Latitude.min() + 1e-9) * side).astype(int)
        lon_b = np.floor((frame.Longitude - frame.Longitude.min()) /
                         (frame.Longitude.max() - frame.Longitude.min() + 1e-9) * side).astype(int)
        c = lat_b * side + lon_b
        L = locatability(X, c)
        grid_rows.append({"grid": f"{side}x{side}", "locatability": round(L, 2)})
        print(grid_rows[-1], flush=True)

    (OUT / "california.json").write_text(
        json.dumps({"conditions": rows, "grid_dependence": grid_rows}, indent=1), encoding="utf-8")
    print("\n-> out/california.json")


if __name__ == "__main__":
    main()
