# Two conditions are necessary for the spatial cross-validation gap

beici-dev

## Abstract

Random cross-validation overstates the skill of a spatially autocorrelated model; grouped folds on
contiguous spatial blocks do not. The field agrees on the phenomenon and disagrees on the mechanism,
which matters because a mechanism tells you which datasets are at risk. In a factorial experiment of 54 runs, 18
with an independent residual and 36 with a structured one, neither
condition is sufficient alone. Across the independent runs, spanning locatability from
1.3 to 39.3 times chance, the mean inflation is
0.0004 and does not differ from zero (t = 0.92, p =
0.371). At high locatability the contrast is direct: an independent residual gives
0.0005 and a structured one 0.0529
(Welch t = -7.82).

## The two conditions

The experiment crosses the two proposed mechanisms: whether the predictors can locate a sample, and
whether the model's residual is itself spatially structured. Each run is evaluated twice, once with
random four-fold folds and once with grouped folds on contiguous blocks, and the inflation is the
difference. The first condition alone moves nothing. The second alone moves little. Together they
produce the gap.

Across the structured runs the inflation rises with locatability at a slope of
0.00139 per unit of locatability (r = 0.844, p =
1.0e-10).

## Imbalance

At a balanced positive rate with a structured residual the inflation is
0.072; at one percent it is 0.217. With
an independent residual the corresponding numbers are 0.003 and
0.013, and the spread across seeds at one percent reaches
0.101, so the estimate is itself unstable where positives are rare.

## California, as a worked case

On California housing at 55 km blocks, adding two coordinate columns raises locatability from
0.85 to 3.24 times chance, shortens
the residual range from 196.3 km to
107.3 km, and raises the inflation from
0.0082 to 0.0275.

## Why locatability is quoted with a warning

On one feature set, changing only the grid used to define a position moves the index from
1.76 at 2x2 to 3.72 at 40x40. It is a ratio of
cell-classification accuracy to chance and both change with the binning, so it is comparable within
one study at one grid and not comparable across studies that used different grids, which is the form
in which it is usually quoted.
