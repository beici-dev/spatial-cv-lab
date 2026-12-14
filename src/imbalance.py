# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Class imbalance, and the British Columbia survey as a case.

The controlled experiment used balanced labels. Real prospectivity data does not: the British
Columbia survey has 1,397 positives in 48,980 samples, 2.85%. If the inflation depends on that, then
every measurement made on balanced data understates the problem in the applications that matter.

Two things are measured here. First, the inflation as the positive rate falls, with the residual
structure held fixed. Second, as a control, the same sweep with the residual made independent, so
that the effect of imbalance can be separated from the effect of spatial structure.
"""
import json, pathlib, sys

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, StratifiedKFold

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import diagnose
import experiment

OUT = pathlib.Path(__file__).resolve().parent.parent / "out"
OUT.mkdir(exist_ok=True)


def inflation_at(seed, prevalence, residual_range, n=20000, block_km=100.0):
    X, y, xy, _ = experiment.make_dataset(
        seed, n=n, residual_range=residual_range, covariate_range=300.0, prevalence=prevalence)
    if y.sum() < 15:
        return None

    def cv(folds):
        oof = np.zeros(len(y))
        for train, test in folds:
            model = HistGradientBoostingClassifier(
                learning_rate=0.1, max_iter=100, min_samples_leaf=20,
                class_weight="balanced", random_state=0)
            oof[test] = model.fit(X[train], y[train]).predict_proba(X[test])[:, 1]
        return roc_auc_score(y, oof)

    random_folds = list(StratifiedKFold(4, shuffle=True, random_state=0).split(X, y))
    cell = (np.floor(xy[:, 0] / block_km).astype(int).astype(str) + "_"
            + np.floor(xy[:, 1] / block_km).astype(int).astype(str))
    spatial_folds = list(GroupKFold(n_splits=4).split(X, y, cell))
    return cv(random_folds) - cv(spatial_folds)


def sweep(prevalences=(0.5, 0.2, 0.1, 0.05, 0.02, 0.01), residual_ranges=(0.0, 100.0),
          seeds=(0, 1, 2)):
    rows = []
    for prevalence in prevalences:
        for residual_range in residual_ranges:
            values = []
            for seed in seeds:
                try:
                    v = inflation_at(seed, prevalence, residual_range)
                except Exception:
                    v = None
                if v is not None:
                    values.append(v)
            if not values:
                continue
            rows.append({"prevalence": prevalence, "residual_range": residual_range,
                         "inflation": float(np.mean(values)), "sd": float(np.std(values)),
                         "n": len(values)})
            print(rows[-1], flush=True)
    return rows


def british_columbia(cell_km=50.0, block_km=110.0):
    """The survey that motivated all of this, measured with the same diagnostic."""
    import pandas as pd

    root = pathlib.Path(r"D:\geo")
    bc = pd.read_parquet(root / "data" / "litho.parquet")
    bc = bc[bc.TYPE2.isin(["STRM", "LAKE"])].dropna(subset=["LAT", "LONG"]).reset_index(drop=True)
    sd = pd.read_parquet(root / "data" / "samples_dist.parquet")
    bc = bc.merge(sd[["MASTERID", "dist_por_km"]], on="MASTERID", how="inner")
    # The 2-10 km band is ambiguous: the sample is too far to be a positive and too close to be a
    # reliable negative. The geo study discards it; including it as a negative (the earlier version)
    # inflated the denominator to 60,479 and diluted the positive rate to 2.31%.
    bc = bc[(bc.dist_por_km <= 2.0) | (bc.dist_por_km >= 10.0)].reset_index(drop=True)

    units = pd.read_csv(root / "out" / "us_bc_units.csv")
    harmonised = set(units[(units.ratio >= 0.5) & (units.ratio <= 2)].elem.str.upper())
    columns = {}
    for c in bc.columns:
        for suffix in ("_ICP_PPM", "_ICP_PCT", "_ICP_PPB"):
            if c.endswith(suffix):
                columns.setdefault(c[: -len(suffix)].upper(), (c, suffix))
    use = sorted(harmonised & set(columns))

    parts = {}
    for element in use:
        column, suffix = columns[element]
        v = pd.to_numeric(bc[column], errors="coerce").astype(float)
        negative = v < 0
        if negative.any():
            v = v.where(~negative, v[negative].abs().median() / 2)
        if suffix == "_ICP_PPB":
            v = v / 1000.0
        parts[element] = v
    X = np.log(pd.DataFrame(parts).where(lambda d: d > 0)).to_numpy(np.float32)
    y = (bc.dist_por_km <= 2.0).astype(int).to_numpy()

    lat, lon = bc.LAT.to_numpy(), bc.LONG.to_numpy()
    xy = np.column_stack([lon * 111.32 * np.cos(np.radians(lat)), lat * 110.57])

    residual = diagnose.residual(X, y, xy)
    centres, means, _ = diagnose.aggregate_residual(xy, residual, cell=cell_km)
    rng = float("nan")
    if len(centres) >= 8:
        rng, _, _ = diagnose.fit_range(diagnose.pairwise_distance(centres), means)

    def cv(folds):
        oof = np.zeros(len(y))
        for train, test in folds:
            model = HistGradientBoostingClassifier(
                learning_rate=0.08, max_iter=120, min_samples_leaf=40, random_state=0)
            oof[test] = model.fit(X[train], y[train]).predict_proba(X[test])[:, 1]
        return roc_auc_score(y, oof)

    cell = (np.floor(xy[:, 0] / block_km).astype(int).astype(str) + "_"
            + np.floor(xy[:, 1] / block_km).astype(int).astype(str))
    random_folds = list(StratifiedKFold(5, shuffle=True, random_state=0).split(X, y))
    spatial_folds = list(GroupKFold(n_splits=5).split(X, y, cell))
    return {"samples": int(len(y)), "prevalence": float(y.mean()),
            "residual_range_km": round(rng, 1),
            "inflation": round(cv(random_folds) - cv(spatial_folds), 4)}


if __name__ == "__main__":
    result = {"imbalance": sweep()}
    print()
    try:
        result["british_columbia"] = british_columbia()
        print(result["british_columbia"])
    except Exception as exc:
        print("BC failed:", type(exc).__name__, exc)
    (OUT / "imbalance.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    print("\n-> out/imbalance.json")
