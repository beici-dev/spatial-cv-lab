# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""The factorial run: residual range crossed with block size crossed with locatability.

Every cell is measured on three independent seeds, so the reported number is a mean and the spread
is visible rather than hidden behind a single draw.
"""
import csv, itertools, pathlib, sys, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import experiment

OUT = pathlib.Path(__file__).resolve().parent.parent / "out"
OUT.mkdir(exist_ok=True)

RESIDUAL = [0.0, 12.5, 25.0, 50.0, 100.0, 200.0, 400.0, 800.0]
BLOCK = [25.0, 50.0, 100.0, 200.0, 400.0]
LOCATABILITY = [0.0, 5.0]
SEEDS = [0, 1, 2]

rows = []
total = len(RESIDUAL) * len(BLOCK) * len(LOCATABILITY) * len(SEEDS)
done = 0
t0 = time.time()
for rr, bk, lo in itertools.product(RESIDUAL, BLOCK, LOCATABILITY):
    for seed in SEEDS:
        done += 1
        try:
            r = experiment.measure(seed, block_km=bk, residual_range=rr, locatability=lo)
        except Exception as exc:
            print(f"  cell rr={rr} bk={bk} lo={lo} seed={seed} failed: {type(exc).__name__}", flush=True)
            continue
        if r is None:
            continue
        rows.append({"residual_range": rr, "block_km": bk, "locatability": lo,
                     "seed": seed, **r})
    print(f"  [{done}/{total}] rr={rr:6.1f} bk={bk:5.1f} lo={lo:3.1f}  "
          f"{time.time()-t0:.0f}s", flush=True)

path = OUT / "factorial.csv"
with path.open("w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(f"\n{len(rows)} 行 -> {path}")
