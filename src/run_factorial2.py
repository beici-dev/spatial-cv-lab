# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""The corrected factorial.

The first attempt manipulated locatability by appending coordinate columns, which did nothing: the
smooth covariates were already locatable to 18 times chance, and two more columns took that to 19.
A null result from a manipulation that did not manipulate is not a result.

This run uses the knob that does work. The covariates' own correlation length sets how well the
features can locate a sample, from 0.6 times chance at 10 km to 18 times at 300 km. That is crossed
with the correlation length of the model's residual, which the first run identified as the driver.

The question this answers is the one the observational study could not: with the residual made
independent, does a highly locatable feature set still inflate the random split?
"""
import csv, itertools, pathlib, sys, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import experiment
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import cross_val_score
import numpy as np

OUT = pathlib.Path(__file__).resolve().parent.parent / "out"
OUT.mkdir(exist_ok=True)

COVARIATE = [30.0, 100.0, 300.0]
RESIDUAL = [0.0, 100.0, 800.0]
BLOCK = [50.0, 200.0]
SEEDS = [0, 1, 2]


def locatability(covariate_range, residual_range, seed, n_cells=10, extent=1000.0):
    X, _, xy, _ = experiment.make_dataset(
        seed, covariate_range=covariate_range, residual_range=residual_range)
    cell = (np.floor(xy[:, 0] / (extent / n_cells)).astype(int) * n_cells
            + np.floor(xy[:, 1] / (extent / n_cells)).astype(int))
    acc = cross_val_score(HistGradientBoostingClassifier(max_iter=40, random_state=0),
                          X[::2], cell[::2], cv=3, scoring="accuracy").mean()
    return acc / (np.bincount(cell).max() / len(cell))


rows = []
t0 = time.time()
_total = len(COVARIATE) * len(RESIDUAL) * len(BLOCK) * len(SEEDS)
_done = 0

# locatability does not depend on the block size, so it is computed once per
# (covariate range, residual range, seed) and reused. Computing it inside the block loop doubled
# the runtime of the first attempt for no extra information.
_L_CACHE = {}


def cached_locatability(cv_r, rr, seed):
    key = (cv_r, rr, seed)
    if key not in _L_CACHE:
        _L_CACHE[key] = locatability(cv_r, rr, seed)
    return _L_CACHE[key]


for cv_r, rr in itertools.product(COVARIATE, RESIDUAL):
    for seed in SEEDS:
        cached_locatability(cv_r, rr, seed)

print(f"locatability cached: {len(_L_CACHE)} values in {time.time()-t0:.0f}s", flush=True)

for cv_r, rr, bk in itertools.product(COVARIATE, RESIDUAL, BLOCK):
    for seed in SEEDS:
        _done += 1
        try:
            r = experiment.measure(seed, block_km=bk, covariate_range=cv_r, residual_range=rr,
                                   locatability=0.0)
            L = cached_locatability(cv_r, rr, seed)
        except Exception as exc:
            print(f"  failed {cv_r} {rr} {bk} {seed}: {type(exc).__name__}", flush=True)
            continue
        if r is None:
            continue
        rows.append({"covariate_range": cv_r, "residual_range": rr, "block_km": bk,
                     "seed": seed, "locatability": L, **r})
    print(f"  [{_done}/{_total}] cov={cv_r:5.0f} res={rr:5.0f}  {time.time()-t0:.0f}s", flush=True)

path = OUT / "factorial2.csv"
with path.open("w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(f"\n{len(rows)} rows -> {path}")
