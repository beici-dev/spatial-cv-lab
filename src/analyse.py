# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Analysis and the two figures."""
import pathlib, sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import figstyle  # noqa: F401  applies the shared SciencePlots style
OUT = ROOT / "out"
FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)


def load(name):
    return pd.read_csv(OUT / name)


def summarise(df):
    print(f"{len(df)} runs\n")
    print("=== 可定位性（由协变量相关长度设定）===")
    g = df.groupby("covariate_range").locatability.agg(["mean", "std"])
    for k, r in g.iterrows():
        print(f"  协变量 {k:6.0f} km   可定位性 {r['mean']:5.2f}x")

    print("\n=== 虚高 vs 残差范围 × 块大小 ===")
    piv = df.pivot_table(index="residual_range", columns="block_km",
                         values="inflation", aggfunc="mean")
    print(piv.round(4).to_string())

    print("\n=== 关键检验：残差独立时，可定位性有没有作用 ===")
    z = df[df.residual_range == 0.0]
    piv = z.pivot_table(index="covariate_range", columns="block_km",
                        values="inflation", aggfunc="mean")
    print(piv.round(4).to_string())
    print(f"  最大虚高 {z.inflation.max():+.4f}   平均 {z.inflation.mean():+.4f}")

    print("\n=== 残差平滑时，可定位性有没有作用 ===")
    s = df[df.residual_range >= 100]
    piv = s.pivot_table(index="covariate_range", columns="block_km",
                        values="inflation", aggfunc="mean")
    print(piv.round(4).to_string())

    print("\n=== 相关性（全部 54 次运行）===")
    for col in ("locatability", "residual_range", "block_km"):
        r, p = stats.pearsonr(df[col], df.inflation)
        print(f"  {col:<18} r={r:+.3f}  p={p:.2e}")
    return df


def figure_residual(df):
    """Inflation against the residual's correlation length, with block size as the second factor."""
    labels = {0.0: "independent\n(no spatial structure)", 100.0: "100 km", 800.0: "800 km"}
    order = sorted(df.residual_range.unique())
    x = np.arange(len(order))

    fig, ax = plt.subplots(figsize=(5.6, 3.2))
    for block, style, colour in zip(sorted(df.block_km.unique()), ("o-", "s--"),
                                     ("#0a6b7c", "#b8561a")):
        sub = df[df.block_km == block].groupby("residual_range").inflation.agg(["mean", "std"])
        sub = sub.reindex(order)
        ax.errorbar(x, sub["mean"], yerr=sub["std"], fmt=style, capsize=2.5, color=colour,
                    label=f"block {block:.0f} km", ms=4.5, mfc="white", mew=1.2)
    ax.axhline(0, color="#9aa3ae", lw=.7)
    ax.set_xticks(x)
    ax.set_xticklabels([labels[o] for o in order])
    ax.set_xlabel("correlation length of the model's residual")
    ax.set_ylabel("random − blocked CV (AUC)")
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(FIG / "inflation_vs_residual.png", dpi=400)
    plt.close(fig)


def figure_locatability(df):
    fig, ax = plt.subplots(figsize=(5.6, 3.2))
    z = df[df.residual_range == 0.0]
    s = df[df.residual_range >= 100]
    ax.scatter(z.locatability, z.inflation, s=22, c="#9aa3ae", edgecolors="white", linewidths=0.5,
               label="independent residual", zorder=3)
    ax.scatter(s.locatability, s.inflation, s=22, c="#a03a3a", edgecolors="white", linewidths=0.5,
               label="spatially correlated residual", zorder=3)
    ax.axhline(0, color="#9aa3ae", lw=.7)
    ax.set_xlabel("locatability (times chance)")
    ax.set_ylabel("inflation (AUC)")
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(FIG / "inflation_vs_locatability.png", dpi=400)
    plt.close(fig)


if __name__ == "__main__":
    df = summarise(load("factorial2.csv"))
    figure_residual(df)
    figure_locatability(df)
    print("\n图已保存到 figures/")
