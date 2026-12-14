# Residual spatial structure is necessary for the cross-validation gap; locatability sets its size

beici-dev

## Abstract

Random cross-validation overstates the skill of a spatially autocorrelated model; grouped folds on
contiguous spatial blocks do not. The field agrees on the phenomenon and disagrees on the mechanism,
which matters because a mechanism tells you which datasets are at risk. In a factorial experiment of
18 cells (54 runs, 3 seeds each),
6 with an independent residual and 12 with
a structured one, residual structure is the condition that decides whether a gap exists. Across the
independent cells, spanning locatability from 1.3 to 39.3 times
chance, the mean inflation is 0.0004 with a 95% interval of
[-0.0008, 0.0016], equivalent to zero within ±0.005
(TOST p = 8.4e-5). At high locatability the contrast is direct: an independent
residual gives 0.0004 and a structured one
0.0529 (Welch t = 4.87, p =
0.016).

## The two conditions

The experiment crosses the two proposed mechanisms: whether the predictors can locate a sample, and
whether the model's residual is itself spatially structured. Each cell is evaluated twice, once with
random four-fold folds and once with grouped folds on contiguous blocks, and the inflation is the
difference. The design supports a narrower statement than "both are necessary". Without a structured
residual the gap is zero at every locatability we tested; locatability alone, at the levels reached
here, does not create one. With a structured residual the gap rises with locatability at a slope of
0.00139 per unit (95% interval [0.00086,
0.00192], r = 0.880, p = 1.6e-4).

The block size, crossed at 50 and 200 km, did not change the gap (interaction p =
0.53; within the structured cells, residual range times block size
p = 0.67). The earlier claim that block size sets how much inflation is
available is not supported by this design, and is withdrawn.

## Design and limitations

The generator is a 1000 km square with 4,000 samples. Four covariates are sums of 24 plane waves
whose wavelengths are 0.5 to 2 times the covariate correlation length; the label is a threshold on a
linear combination of them plus a residual field, and setting the residual length to zero replaces
that field with independent noise. Locatability is the accuracy of recovering a 10x10 grid cell from
the covariates, divided by chance. The design is 3 covariate lengths x 3 residual lengths x 2 block
sizes x 3 seeds.

The limits are real. The fields are periodic plane-wave sums, not Matern fields, and the residual
range is recovered with an exponential model, so the range is an effective wavelength rather than a
covariance parameter. One model class, one grid geometry and three seeds per cell are used; the cell
is the unit of inference, but three seeds give only a coarse estimate of seed variance. Both
estimators are compared to each other, not to the generator's true error: that would require
evaluating on a fresh sample from the same realised field, which this design does not do.
Feature-space extrapolation, a third route by which random CV can overstate skill, is not separated
from residual autocorrelation here.

## Related work

Roberts et al. (2017) established that blocked estimates depend on how blocks are defined. Ploton et
al. (2020) showed on large-scale ecological maps that spatial validation can collapse apparent skill,
and Meyer and Pebesma (2021) formalised the feature-space route through an area of applicability.
This experiment isolates residual structure and locatability under a generator where each can be
switched off; it does not test the feature-space route, and it does not claim that its two conditions
exhaust the mechanisms in the literature.

## References

Meyer, H., & Pebesma, E. (2021). Predicting into unknown space? Estimating the area of applicability
of spatial prediction models. Methods in Ecology and Evolution, 12, 1620-1633.

Ploton, P., et al. (2020). Spatial validation reveals poor predictive performance of large-scale
ecological mapping models. Nature Communications, 11, 4540.

Roberts, D. R., et al. (2017). Cross-validation strategies for data with temporal, spatial,
hierarchical or phylogenetic structure. Ecography, 40, 913-929.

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
