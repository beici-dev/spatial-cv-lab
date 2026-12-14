---
title: Two conditions are necessary for the spatial cross-validation gap
authors: beici-dev
---

## Abstract

Random cross-validation overstates the skill of a spatially autocorrelated model; grouped folds on
contiguous spatial blocks do not. The field agrees on the phenomenon and disagrees on the mechanism,
which matters because a mechanism tells you which datasets are at risk. In a factorial experiment of {{factorial.runs}} runs, {{factorial.independent_runs}}
with an independent residual and {{factorial.structured_runs}} with a structured one, neither
condition is sufficient alone. Across the independent runs, spanning locatability from
{{locatability.min}} to {{locatability.max}} times chance, the mean inflation is
{{independent.mean:.4f}} and does not differ from zero (t = {{independent.t:.2f}}, p =
{{independent.p:.3f}}). At high locatability the contrast is direct: an independent residual gives
{{high_locatability.independent:.4f}} and a structured one {{high_locatability.structured:.4f}}
(Welch t = {{high_locatability.welch_t:.2f}}).

## The two conditions

The experiment crosses the two proposed mechanisms: whether the predictors can locate a sample, and
whether the model's residual is itself spatially structured. Each run is evaluated twice, once with
random four-fold folds and once with grouped folds on contiguous blocks, and the inflation is the
difference. The first condition alone moves nothing. The second alone moves little. Together they
produce the gap.

Across the structured runs the inflation rises with locatability at a slope of
{{structured.slope:.5f}} per unit of locatability (r = {{structured.r:.3f}}, p =
{{structured.p:.1e}}).

## Imbalance

At a balanced positive rate with a structured residual the inflation is
{{imbalance.0.5_100.inflation:.3f}}; at one percent it is {{imbalance.0.01_100.inflation:.3f}}. With
an independent residual the corresponding numbers are {{imbalance.0.5_0.inflation:.3f}} and
{{imbalance.0.01_0.inflation:.3f}}, and the spread across seeds at one percent reaches
{{imbalance.0.01_100.sd:.3f}}, so the estimate is itself unstable where positives are rare.

## California, as a worked case

On California housing at 55 km blocks, adding two coordinate columns raises locatability from
{{california.without.locatability:.2f}} to {{california.with.locatability:.2f}} times chance, shortens
the residual range from {{california.without.range_km:.1f}} km to
{{california.with.range_km:.1f}} km, and raises the inflation from
{{california.without.inflation:.4f}} to {{california.with.inflation:.4f}}.

## Why locatability is quoted with a warning

On one feature set, changing only the grid used to define a position moves the index from
{{grid.min:.2f}} at {{grid.min_at}} to {{grid.max:.2f}} at {{grid.max_at}}. It is a ratio of
cell-classification accuracy to chance and both change with the binning, so it is comparable within
one study at one grid and not comparable across studies that used different grids, which is the form
in which it is usually quoted.