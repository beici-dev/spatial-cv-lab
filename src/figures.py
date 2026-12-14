# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Publication figures for the paper.

Three figures, each carrying one claim. Drawn from the saved result files, aggregated to the
experimental unit (18 cells x 3 seeds) wherever runs would otherwise be treated as independent.
"""
import json
import pathlib
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import figstyle
from figstyle import GREY, INK, RED, RUST, TEAL, save

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)


def panel(ax, letter, x=-0.13, y=1.05):
    ax.text(x, y, letter, transform=ax.transAxes, fontsize=9, fontweight="bold",
            ha="left", va="bottom", color=INK)


def cells(df: pd.DataFrame) -> pd.DataFrame:
    return (df.groupby(["covariate_range", "residual_range", "block_km"], as_index=False)
              .agg(inflation=("inflation", "mean"), locatability=("locatability", "mean"),
                   infl_sd=("inflation", "std"), cov=("covariate_range", "first")))


def figure1():
    """The central result: residual structure (a) and locatability (b), at cell level."""
    raw = pd.read_csv(OUT / "factorial2.csv")
    cell = cells(raw)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.0, 3.6))

    # (a) residual correlation length by block size: cell means (dots) + mean and SD across cells
    order = sorted(cell.residual_range.unique())
    labels = {0.0: "independent", 100.0: "100 km", 800.0: "800 km"}
    x = np.arange(len(order))
    offsets = {50.0: -0.08, 200.0: 0.08}
    for block, style, colour in zip(sorted(cell.block_km.unique()), ("o-", "s--"), (TEAL, RUST)):
        sub = cell[cell.block_km == block]
        means = sub.groupby("residual_range").inflation.mean().reindex(order)
        sds = sub.groupby("residual_range").inflation.std().reindex(order)
        ax1.errorbar(x + offsets[block], means, yerr=sds, fmt=style, capsize=2.5, color=colour,
                     ms=4.5, lw=1.2, mfc="white", mew=1.2, label=f"block {block:.0f} km", zorder=3)
        for i, rr in enumerate(order):
            pts = sub[sub.residual_range == rr].inflation.to_numpy()
            ax1.scatter(np.full(len(pts), x[i] + offsets[block]) +
                        np.linspace(-0.02, 0.02, len(pts)), pts, s=8, color=colour,
                        alpha=0.45, linewidths=0, zorder=2)
    ax1.axhline(0, color=GREY, lw=0.7, zorder=1)
    ax1.set_xticks(x)
    ax1.set_xticklabels([labels[o] for o in order])
    ax1.set_xlabel("residual correlation length")
    ax1.set_ylabel("random − blocked CV (AUC)")
    ax1.set_xlim(-0.45, len(order) - 0.55)
    ax1.legend(loc="upper left", handlelength=1.6)
    panel(ax1, "a")

    # (b) locatability, cells only, with equivalence band and structured fit
    z = cell[cell.residual_range == 0]
    s = cell[cell.residual_range > 0]
    ax2.axhspan(-0.005, 0.005, color="#dfe6ea", zorder=0, label="equivalence ±0.005")
    ax2.scatter(z.locatability, z.inflation, s=26, c=GREY, edgecolors="white", linewidths=0.5,
                label="independent residual", zorder=3)
    ax2.scatter(s.locatability, s.inflation, s=26, c=RED, edgecolors="white", linewidths=0.5,
                label="structured residual", zorder=3)
    # OLS fit on structured cells + 95% band
    xs = np.linspace(s.locatability.min(), s.locatability.max(), 60)
    b, a = np.polyfit(s.locatability, s.inflation, 1)
    ax2.plot(xs, a + b * xs, color=RED, lw=1.2, zorder=2)
    resid = s.inflation - (a + b * s.locatability)
    se = np.sqrt((resid ** 2).sum() / (len(s) - 2))
    band = 1.96 * se * np.sqrt(1 / len(s) + (xs - s.locatability.mean()) ** 2 /
                               ((s.locatability - s.locatability.mean()) ** 2).sum())
    ax2.fill_between(xs, a + b * xs - band, a + b * xs + band, color=RED, alpha=0.12, lw=0)
    ax2.axhline(0, color=GREY, lw=0.7, zorder=1)
    ax2.set_xlabel("locatability (times chance)")
    ax2.set_ylabel("inflation (AUC)")
    ax2.legend(loc="upper left", handlelength=1.2)
    panel(ax2, "b")

    save(fig, FIG / "fig1_conditions.png")


def figure2():
    """Imbalance: structured vs independent residual as the positive rate falls."""
    data = json.loads((OUT / "imbalance.json").read_text(encoding="utf-8"))["imbalance"]
    df = pd.DataFrame(data)
    fig, ax = plt.subplots(figsize=(5.4, 3.6))
    for rr, style, colour, label in (
            (0.0, "o-", GREY, "independent residual"),
            (100.0, "s-", RED, "structured residual")):
        sub = df[df.residual_range == rr].sort_values("prevalence")
        ax.errorbar(sub.prevalence * 100, sub.inflation, yerr=sub.sd, fmt=style,
                    capsize=2.5, color=colour, label=label, ms=4.5, lw=1.1,
                    mfc="white", mew=1.2)
    ax.axhline(0, color=GREY, lw=0.7)
    ax.set_xscale("log")
    ticks = [1, 2, 5, 10, 20, 50]
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{v}%" for v in ticks])
    ax.minorticks_off()
    ax.set_xlabel("positive rate (rarer to the right)")
    ax.set_ylabel("inflation (AUC)")
    ax.invert_xaxis()
    ax.legend(loc="upper left", handlelength=1.6)
    save(fig, FIG / "fig2_imbalance.png")


def figure3():
    """The locatability index is not a property of the data."""
    data = json.loads((OUT / "california.json").read_text(encoding="utf-8"))["grid_dependence"]
    sides = [int(d["grid"].split("x")[0]) for d in data]
    values = [d["locatability"] for d in data]
    fig, ax = plt.subplots(figsize=(5.4, 3.2))
    ax.plot(sides, values, "o-", color=TEAL, ms=4.5, lw=1.2, mfc="white", mew=1.2)
    ax.set_xscale("log", base=2)
    ax.set_xticks(sides)
    ax.set_xticklabels([f"{s}×{s}" for s in sides], fontsize=7)
    ax.minorticks_off()
    ax.set_ylim(1, 4.2)
    ax.set_xlabel("grid used to define a position")
    ax.set_ylabel("locatability (times chance)")
    ax.axhline(np.mean(values), color=GREY, lw=0.8, ls=":")
    ax.text(sides[-1], np.mean(values) + 0.08, "mean", fontsize=6, color="#5b6570", ha="right")
    for x, y in zip(sides, values):
        ax.annotate(f"{y:.2f}", (x, y), textcoords="offset points", xytext=(0, 6),
                    ha="center", fontsize=6, color=INK)
    save(fig, FIG / "fig3_grid.png")


if __name__ == "__main__":
    figure1(); figure2(); figure3()
    for f in sorted(FIG.glob("fig*.png")):
        print(f"  {f.name}  {f.stat().st_size // 1024} KB")
