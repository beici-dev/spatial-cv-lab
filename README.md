# spatial-cv-lab
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25021236.svg)](https://doi.org/10.5281/zenodo.25021236)

What actually causes the spatial cross-validation inflation? A controlled experiment, on data where
each candidate cause can be switched off.

## The question

Random cross-validation overstates the skill of a spatially autocorrelated model. Observational
studies agree on that and disagree on why. The best available evidence is correlational, and the
correlations point in two directions at once: on a public geochemical survey, adding coordinate noise
lowered a locatability index from 25.0 to 17.9 while the measured inflation rose from 0.003 to 0.050,
and coarsening the location cells raised the index from 18.0 to 24.3 while the inflation fell from
0.049 to 0.041.

Two manipulations, opposite directions, same data. A correlation cannot settle that. An experiment
can.

## The answer

Neither condition is sufficient on its own. Both are necessary.

| | independent residual | structured residual |
| --- | ---: | ---: |
| locatability 1.7x | no inflation | +0.001 |
| locatability 9.0x | no inflation | +0.012 |
| locatability 36.8x | no inflation | **+0.036 to +0.070** |

![inflation against locatability](figures/inflation_vs_locatability.png)

Across eighteen runs with an independent residual, and a locatability spanning 1.3 to 39.3 times
chance, the mean inflation is +0.0004 and does not differ from zero (t = 0.92, p = 0.37). At high
locatability, the difference between an independent and a structured residual is +0.0005 against
+0.0529 (Welch t = -7.82, p < 1e-4). Within the structured regime, locatability predicts the
inflation almost linearly (r = +0.844, p = 1e-10).

![inflation against well size](figures/inflation_vs_residual.png)

The residual's spatial structure, and the block size relative to it, set how much inflation is
available. Locatability sets how much of it a random split can reach.

## Why this matters in practice

The field has been measuring locatability, because it is easy to measure: train a classifier to
recover position from the features and report the ratio to chance. This experiment says that
measurement is silent on the thing that matters unless the residual is also spatially structured,
and that a low locatability number does not mean the problem is absent.

It also explains the two contradictory manipulations in the observational study. Both were changing
the residual's effective range as well as locatability, and the two effects ran in opposite
directions.

## Method

The generator has three dials that are set independently.

- **covariate correlation length** sets locatability. At 30 km the features recover a 10x10 grid cell
  1.7 times better than chance; at 300 km, 36.8 times.
- **residual correlation length** sets whether there is anything local for a random split to leak.
  At zero the residual is independent noise.
- **block size**, crossed with both, at 50 and 200 km on a 1000 km square.

Everything else is held fixed: 4000 samples, `HistGradientBoostingClassifier`, four-fold CV, the same
label balance. Each cell is run on three seeds.

The locatability manipulation was verified before it was used. A first attempt appended coordinate
columns to the features and moved locatability from 18.3 to 19.5 times chance, which is not a
manipulation at all; the null result from that run is not reported as a finding.

## What this does not do

The evidence is synthetic. It establishes that the mechanism is sufficient and necessary in a
controlled setting, not that it accounts for every inflation seen on real data. One model class, one
spatial geometry, two block sizes. A real dataset may have structure this generator does not.

The generator's fields are sums of plane waves, so their correlation structure is periodic rather
than a Matérn or exponential covariance. The ranges are approximate.

## Reproduce it

    python -m venv .venv
    .venv/Scripts/activate
    pip install -r requirements.txt
    python src/run_factorial2.py     # about 16 minutes
    python src/analyse.py
    pytest tests -q

`src/run_factorial.py` is the first attempt, kept because the report of a failed manipulation is part
of the result.

## Cite it

    beici-dev (2026). What causes the spatial cross-validation inflation: a controlled experiment.
    Zenodo. https://doi.org/10.5281/zenodo.25021236

This release specifically: https://doi.org/10.5281/zenodo.25021237

## Related

- [bc-prospectivity](https://github.com/beici-dev/bc-prospectivity) - the observational study this
  experiment follows from, with a preprint at [10.5281/zenodo.25000643](https://doi.org/10.5281/zenodo.25000643)
- [sedchem](https://github.com/beici-dev/sedchem) · [minform](https://github.com/beici-dev/minform)
  · [petrocalc](https://github.com/beici-dev/petrocalc) · [grainstat](https://github.com/beici-dev/grainstat)

All five tools on one page: https://beici-dev.github.io/beici-dev/
