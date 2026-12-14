# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Cell-level reanalysis of the 54-run factorial.

The published tests treated each run as independent, but the design is 18 cells x 3 seeds.
This script aggregates to the cell, reports CIs, runs a TOST equivalence test for the
independent-residual arm, fits the locatability slope at cell level, and tests the
block-size x residual-range interaction that the paper claims but never reports.
"""
from __future__ import annotations

import json
import pathlib

import numpy as np
import pandas as pd
from scipy import stats

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"


def ci95(x: np.ndarray) -> tuple[float, float]:
    n = len(x)
    half = stats.t.ppf(0.975, n - 1) * x.std(ddof=1) / np.sqrt(n)
    return float(x.mean() - half), float(x.mean() + half)


def tost(x: np.ndarray, bound: float) -> dict:
    """Two one-sided tests against -bound and +bound; equivalence if the larger p < 0.05."""
    low = stats.ttest_1samp(x, -bound, alternative="greater")
    high = stats.ttest_1samp(x, bound, alternative="less")
    return {
        "bound": bound,
        "p_low": float(low.pvalue),
        "p_high": float(high.pvalue),
        "p": float(max(low.pvalue, high.pvalue)),
        "equivalent": bool(max(low.pvalue, high.pvalue) < 0.05),
    }


def ols(y: np.ndarray, X: np.ndarray) -> dict:
    """Least squares with classical standard errors; X already includes an intercept."""
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    n, k = X.shape
    sigma2 = float(resid @ resid / (n - k))
    cov = sigma2 * np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(cov))
    t = beta / se
    p = 2 * stats.t.sf(np.abs(t), n - k)
    return {"beta": beta, "se": se, "t": t, "p": p, "n": n, "k": k, "sse": float(resid @ resid)}


def interaction_test(df: pd.DataFrame, base_cols: list[str], interaction: tuple[str, str]) -> dict:
    """F-test for one product term, using the cell-level table."""
    y = df["inflation"].to_numpy(float)
    Xb = np.column_stack([np.ones(len(df))] + [df[c].to_numpy(float) for c in base_cols])
    inter = df[interaction[0]].to_numpy(float) * df[interaction[1]].to_numpy(float)
    Xf = np.column_stack([Xb, inter])
    rf, rr = ols(y, Xf), ols(y, Xb)
    df1 = 1
    df2 = rf["n"] - rf["k"]
    F = ((rr["sse"] - rf["sse"]) / df1) / (rf["sse"] / df2)
    return {"F": float(F), "df1": int(df1), "df2": int(df2),
            "p": float(stats.f.sf(F, df1, df2))}


def main() -> None:
    runs = pd.read_csv(OUT / "factorial2.csv")
    cell = (runs.groupby(["covariate_range", "residual_range", "block_km"], as_index=False)
                .agg(inflation=("inflation", "mean"),
                     locatability=("locatability", "mean"),
                     random=("random", "mean"),
                     spatial=("spatial", "mean"),
                     sd=("inflation", "std")))
    cell["structured"] = (cell.residual_range > 0).astype(float)
    cell["block_200"] = (cell.block_km == 200).astype(float)
    cell["range_800"] = (cell.residual_range == 800).astype(float)

    ind = cell[cell.structured == 0].inflation.to_numpy()
    strd = cell[cell.structured == 1].inflation.to_numpy()
    lo, hi = ci95(ind)

    # locatability slope among structured cells
    s = cell[cell.structured == 1]
    X = np.column_stack([np.ones(len(s)), s.locatability.to_numpy(float)])
    fit = ols(s.inflation.to_numpy(float), X)
    slope = float(fit["beta"][1])
    slope_se = float(fit["se"][1])
    slope_ci = (slope - stats.t.ppf(0.975, fit["n"] - 2) * slope_se,
                slope + stats.t.ppf(0.975, fit["n"] - 2) * slope_se)
    r = float(np.corrcoef(s.locatability, s.inflation)[0, 1])

    high = s[s.covariate_range == 300]
    low = cell[(cell.structured == 0)]

    result = {
        "runs": int(len(runs)),
        "cells": int(len(cell)),
        "seeds_per_cell": int(runs.groupby(["covariate_range", "residual_range", "block_km"]).size().iloc[0]),
        "independent": {
            "cells": int(len(ind)),
            "mean": float(ind.mean()),
            "sd": float(ind.std(ddof=1)),
            "ci95": [lo, hi],
            "tost": tost(ind, 0.005),
        },
        "structured": {
            "cells": int(len(strd)),
            "mean": float(strd.mean()),
            "sd": float(strd.std(ddof=1)),
            "ci95": list(ci95(strd)),
            "slope_per_locatability": slope,
            "slope_ci95": [float(slope_ci[0]), float(slope_ci[1])],
            "r": r,
            "p": float(fit["p"][1]),
        },
        "high_locatability": {
            "covariate_range_km": 300,
            "independent_cells": int(len(low)),
            "independent_mean": float(low.inflation.mean()),
            "structured_cells": int(len(high)),
            "structured_mean": float(high.inflation.mean()),
            "welch_t": float(stats.ttest_ind(high.inflation, low.inflation, equal_var=False).statistic),
            "welch_p": float(stats.ttest_ind(high.inflation, low.inflation, equal_var=False).pvalue),
        },
        "interactions": {
            "structured_x_block": interaction_test(
                cell, ["structured", "block_200"], ("structured", "block_200")),
            "range_x_block_structured_only": interaction_test(
                cell[cell.structured == 1], ["range_800", "block_200"], ("range_800", "block_200")),
        },
    }

    (OUT / "factorial_celllevel.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    print("\n-> out/factorial_celllevel.json")


if __name__ == "__main__":
    main()
