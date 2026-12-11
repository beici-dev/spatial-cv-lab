# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Every statistic quoted in the paper, computed once and saved.

A number in a manuscript that is not in a result file cannot be checked by a reader. This script
recomputes each claim from the saved runs and writes them to out/paper_stats.json, so the audit has
something to point at.

It also records the two values that appear in the text but came from a different study, and the two
from the manipulation that failed, so their provenance is explicit rather than implied.
"""
import json, pathlib, sys

import numpy as np
import pandas as pd
from scipy import stats as st

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import experiment

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"


def main():
    result = {}
    df = pd.read_csv(OUT / "factorial2.csv")
    result["n_runs"] = int(len(df))

    independent = df[df.residual_range == 0]
    structured = df[df.residual_range > 0]
    result["n_independent"] = int(len(independent))
    result["n_structured"] = int(len(structured))
    result["independent_mean"] = round(float(independent.inflation.mean()), 4)
    result["independent_max"] = round(float(independent.inflation.max()), 4)
    result["locatability_min"] = round(float(independent.locatability.min()), 1)
    result["locatability_max"] = round(float(independent.locatability.max()), 1)

    t, p = st.ttest_1samp(independent.inflation, 0.0)
    result["independent_t"] = round(float(t), 2)
    result["independent_p"] = round(float(p), 3)

    hi = df[df.locatability > 20]
    hi_indep = hi[hi.residual_range == 0].inflation
    hi_struct = hi[hi.residual_range > 0].inflation
    result["high_loc_independent"] = round(float(hi_indep.mean()), 4)
    result["high_loc_structured"] = round(float(hi_struct.mean()), 4)
    tw, pw = st.ttest_ind(hi_indep, hi_struct, equal_var=False)
    result["high_loc_welch_t"] = round(float(tw), 2)
    result["high_loc_p"] = float(pw)

    r, pr = st.pearsonr(structured.locatability, structured.inflation)
    slope = np.polyfit(structured.locatability, structured.inflation, 1)[0]
    result["structured_r"] = round(float(r), 3)
    result["structured_p"] = float(pr)
    result["structured_slope"] = round(float(slope), 5)

    # 可定位性的标定值：协变量长度 -> 倍数
    calib = {}
    for cov in sorted(df.covariate_range.unique()):
        v = df[df.covariate_range == cov].locatability.mean()
        calib[f"{cov:g} km"] = round(float(v), 1)
    result["locatability_by_covariate_range"] = calib

    # 不平衡
    imb = json.loads((OUT / "imbalance.json").read_text(encoding="utf-8"))
    by = {}
    for row in imb["imbalance"]:
        key = f"{row['prevalence']:g}_{row['residual_range']:g}"
        by[key] = {"inflation": round(row["inflation"], 4), "sd": round(row["sd"], 4)}
    result["imbalance"] = by
    result["british_columbia"] = imb["british_columbia"]
    result["bc_positives"] = int(round(imb["british_columbia"]["samples"]
                                       * imb["british_columbia"]["prevalence"]))

    # California
    ca = json.loads((OUT / "california.json").read_text(encoding="utf-8"))
    for c in ca["conditions"]:
        key = "california_" + c["condition"].replace(" ", "_")
        result[key] = {"locatability": c["locatability"],
                       "residual_range_km": c["residual_range_km"],
                       "inflation": c["inflation"]}
    coasts = [g["locatability"] for g in ca["grid_dependence"]]
    result["locatability_grid_min"] = min(coasts)
    result["locatability_grid_max"] = max(coasts)

    # 失败的操作：加坐标列后可定位性只从 18.3 变到 19.5
    failed = {}
    for weight in (0.0, 5.0):
        X, y, xy, _ = experiment.make_dataset(0, n=4000, locatability=weight,
                                              residual_range=100.0)
        cell = (np.floor(xy[:, 0] / 100).astype(int) * 10
                + np.floor(xy[:, 1] / 100).astype(int))
        from sklearn.ensemble import HistGradientBoostingClassifier
        from sklearn.model_selection import cross_val_score
        acc = cross_val_score(HistGradientBoostingClassifier(max_iter=60, random_state=0),
                              X, cell, cv=3, scoring="accuracy").mean()
        failed[f"weight_{weight:g}"] = round(float(acc / (np.bincount(cell).max() / len(cell))), 1)
    result["failed_manipulation"] = failed

    # 引自观察性研究的数值，原样记录以便审计
    result["quoted_from_observational_study"] = {
        "locatability_without_noise": 25.0,
        "locatability_with_noise": 17.9,
        "inflation_without_noise": 0.003,
        "inflation_with_noise": 0.050,
        "locatability_fine_cells": 24.3,
        "locatability_coarse_cells": 18.0,
        "inflation_coarse_cells": 0.049,
        "inflation_fine_cells": 0.041,
        "source": "doi:10.5281/zenodo.25000643",
    }

    path = OUT / "paper_stats.json"
    path.write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=1, ensure_ascii=False)[:1800])
    print(f"\n-> {path}")


if __name__ == "__main__":
    main()
