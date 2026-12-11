# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Publication figures for the paper.

Three figures, each carrying one claim. They are drawn from the saved result files, not recomputed,
so a reader can check any number against out/*.json.
"""
import json, pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)

INK = "#111318"
MUTE = "#5c6672"
TEAL = "#0a6b7c"
RUST = "#c8631f"
GREY = "#b0b7c3"
RED = "#a03a3a"

plt.rcParams.update({
    "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
    "axes.edgecolor": MUTE, "axes.linewidth": .7,
    "xtick.color": MUTE, "ytick.color": MUTE,
    "figure.facecolor": "white", "axes.facecolor": "white",
})


def figure1():
    """The central result: two panels, one for each condition."""
    df = pd.read_csv(OUT / "factorial2.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.0, 3.6))

    # (a) the residual, with block size as the second factor
    labels = {0.0: "independent", 100.0: "100 km", 800.0: "800 km"}
    order = sorted(df.residual_range.unique())
    x = np.arange(len(order))
    for block, style, colour in zip(sorted(df.block_km.unique()), ("o-", "s--"), (TEAL, RUST)):
        sub = df[df.block_km == block].groupby("residual_range").inflation.agg(["mean", "std"])
        sub = sub.reindex(order)
        ax1.errorbar(x, sub["mean"], yerr=sub["std"], fmt=style, capsize=3, color=colour,
                     label=f"block {block:.0f} km", ms=5)
    ax1.axhline(0, color=GREY, lw=.7)
    ax1.set_xticks(x); ax1.set_xticklabels([labels[o] for o in order])
    ax1.set_xlabel("correlation length of the model's residual")
    ax1.set_ylabel("random CV minus blocked CV (AUC)")
    ax1.set_title("(a)  an independent residual leaves nothing to inflate")
    ax1.legend(frameon=False, loc="upper left")

    # (b) locatability, split by whether the residual is structured
    z = df[df.residual_range == 0]
    s = df[df.residual_range > 0]
    ax2.scatter(z.locatability, z.inflation, s=22, c=GREY, edgecolors="none",
                label="independent residual")
    ax2.scatter(s.locatability, s.inflation, s=22, c=RED, edgecolors="none",
                label="structured residual")
    ax2.axhline(0, color=GREY, lw=.7)
    ax2.set_xlabel("locatability (times chance)")
    ax2.set_ylabel("inflation (AUC)")
    ax2.set_title("(b)  locatability alone does not inflate the split")
    ax2.legend(frameon=False, loc="upper left")

    fig.tight_layout()
    fig.savefig(FIG / "fig1_conditions.png", dpi=200)
    plt.close(fig)


def figure2():
    """Imbalance."""
    data = json.loads((OUT / "imbalance.json").read_text(encoding="utf-8"))["imbalance"]
    df = pd.DataFrame(data)
    fig, ax = plt.subplots(figsize=(5.4, 3.6))
    for rr, style, colour, label in (
            (0.0, "o-", GREY, "independent residual"),
            (100.0, "s-", RED, "structured residual")):
        sub = df[df.residual_range == rr].sort_values("prevalence")
        ax.errorbar(sub.prevalence * 100, sub.inflation, yerr=sub.sd, fmt=style,
                    capsize=3, color=colour, label=label, ms=5)
    ax.axhline(0, color=GREY, lw=.7)
    ax.set_xscale("log")
    ticks = [1, 2, 5, 10, 20, 50]
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{v}%" for v in ticks])
    ax.minorticks_off()
    ax.set_xlabel("positive rate  (rarer to the right)")
    ax.set_ylabel("inflation (AUC)")
    ax.set_title("Fewer positives, more inflation")
    ax.invert_xaxis()
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(FIG / "fig2_imbalance.png", dpi=200)
    plt.close(fig)


def figure3():
    """The locatability index is not a property of the data."""
    data = json.loads((OUT / "california.json").read_text(encoding="utf-8"))["grid_dependence"]
    sides = [int(d["grid"].split("x")[0]) for d in data]
    values = [d["locatability"] for d in data]
    fig, ax = plt.subplots(figsize=(5.4, 3.2))
    ax.plot(sides, values, "o-", color=TEAL, ms=5)
    ax.set_xscale("log", base=2)
    ax.set_xticks(sides); ax.set_xticklabels([f"{s}x{s}" for s in sides], fontsize=8)
    ax.set_ylim(1, 4.2)
    ax.set_xlabel("grid used to define a position")
    ax.set_ylabel("locatability (times chance)")
    ax.set_title("The same features, seven different answers")
    ax.axhline(np.mean(values), color=GREY, lw=.8, ls=":")
    fig.tight_layout()
    fig.savefig(FIG / "fig3_grid.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    figure1(); figure2(); figure3()
    for f in sorted(FIG.glob("fig*.png")):
        print(f"  {f.name}  {f.stat().st_size // 1024} KB")
