# spatial-cv-lab

**[Read this as a paper](https://doi.org/10.5281/zenodo.25040929)** — six pages, doi:10.5281/zenodo.25040929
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

Residual structure is the condition that decides whether a gap exists; locatability sets its size.
Block size, crossed at 50 and 200 km, did not change the gap in this design.

| | independent residual | structured residual |
| --- | ---: | ---: |
| locatability 1.7x | no inflation | +0.001 |
| locatability 9.0x | no inflation | +0.012 |
| locatability 36.8x | no inflation | **+0.036 to +0.070** |

![inflation against locatability](figures/inflation_vs_locatability.png)

*Figure 1. Cross-validation inflation as a function of locatability for independent and spatially structured residuals. Residual structure decides whether a gap exists; locatability sets its size.*

Across six independent cells (eighteen runs) with a locatability spanning 1.3 to 39.3 times chance,
the mean inflation is +0.0004 with a 95% interval of [-0.0008, +0.0016], equivalent to zero within
±0.005 (TOST p = 8.4e-5). At high locatability, the difference between an independent and a
structured residual is +0.0004 against +0.0529 (Welch t = 4.87, p = 0.016). Within the structured
cells, locatability predicts the inflation (r = +0.880, p = 1.6e-4, slope +0.00139 per unit, 95%
interval [0.00086, 0.00192]). The block-size interaction is not significant (p = 0.53), so the
data do not support the earlier claim that block size sets how much inflation is available.

![inflation against residual correlation length](figures/inflation_vs_residual.png)

*Figure 2. Inflation against residual correlation length across the factorial design. The interaction with block size is not significant in this design; the earlier block-size claim is withdrawn.*

Residual structure decides whether there is a gap; locatability sets its size. Block size, crossed at
50 and 200 km, did not change the gap in this design.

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

## On real data

The same measurements on California housing, at 55 km blocks.

| condition | locatability | residual range | inflation |
| --- | ---: | ---: | ---: |
| without coordinate columns | 0.85x | 196 km | +0.0082 |
| with coordinate columns | 3.24x | 107 km | +0.0275 |

Adding two coordinate columns raises locatability, shortens the residual, and raises the inflation.
The directions agree with the controlled experiment.

The magnitudes do not transfer, and the reason is worth stating: **the locatability index depends on
how position is binned.** On the same feature set, changing only the grid used to define a position
moves it from 1.76 to 3.72 times chance:

| grid | 2x2 | 3x3 | 5x5 | 8x8 | 11x11 | 20x20 | 40x40 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| locatability | 1.76 | 2.31 | 2.10 | 3.27 | 2.61 | 3.51 | 3.72 |

So a published locatability ratio is not comparable with one measured under a different spatial
partition, and the ratio does not measure a property of the data on its own. The residual's range,
by contrast, is in kilometres and does not depend on the grid.

## Measuring the residual's range

`src/diagnose.py` computes it: out-of-fold probability residuals, aggregated within spatial cells,
then an exponential variogram whose practical range is the statistic the experiment says governs the
inflation.

Aggregation is not optional. A probability residual from a binary label carries irreducible variance
near 0.25, which is independent between samples and swamps the spatial signal: fitting a variogram to
raw residuals returns the lower bound of the search range on every test. Averaging within cells
divides that noise by the root of the count per cell.

The estimator recovers a known range on synthetic fields between 50 and 400 km to within a factor of
about 1.7, and is unreliable outside that window.

## Class imbalance, and the survey that started this

Everything above used balanced labels. Real prospectivity data does not, and the British Columbia
survey has 1,397 positives in 48,980 samples, 2.85%. If the inflation depends on that, then
measurements made on balanced data understate the problem exactly where it matters.

| positive rate | independent residual | structured residual | sd |
| --- | ---: | ---: | ---: |
| 50% | +0.0030 | +0.0720 | 0.048 |
| 20% | +0.0028 | +0.0757 | 0.049 |
| 10% | +0.0056 | +0.0799 | 0.057 |
| 5% | +0.0042 | +0.0809 | 0.045 |
| 2% | +0.0144 | +0.1257 | 0.018 |
| 1% | +0.0132 | +0.2169 | 0.101 |

Two things happen as positives become rarer.

**The inflation triples**, from 0.072 at a balanced rate to 0.217 at one percent, with the residual
structure held fixed.

**Imbalance also acquires an effect of its own.** With an independent residual, the inflation rises
from 0.003 to 0.014 as the positive rate falls. It is still an order of magnitude below the structured
case, so the residual remains the dominant term, but a rarity effect exists and it is not zero.

The spread across three seeds also grows, to 0.101 at one percent. With rare positives the inflation
estimate is itself unstable, which matters for anyone reporting a single number.

### On the real survey

Applied to British Columbia at 1 degree blocks (about 110 km):

| samples | positive rate | residual range | measured inflation |
| ---: | ---: | ---: | ---: |
| 48,980 | 2.85% | 104.6 km | +0.0237 |

The controlled experiment predicts +0.126 for those settings. **It over-predicts by a factor of five.**

That is worth stating plainly rather than tuning away. The mechanism transfers: this dataset has a
long residual range and a rare positive class, the conditions the experiment identifies as relevant.
The magnitude does not. A synthetic generator with four smooth covariates and a single
residual field is not a model of a real geochemical survey, and the honest summary is that the
experiment establishes the mechanism while leaving the magnitudes to be measured case by case.

## The audit tool

`lodestone/audit.py` runs the diagnostic on a map you already have and reports the number a drill
programme faces, rather than the one a cross-validation table prints.

```
python lodestone/audit.py --data bc.parquet --label y --lat lat --lon lon --block-km 110
```

On a public British Columbia survey, 48,980 samples and 1,397 deposit samples:

```
  reported random CV AUC 0.8024
  blocked CV AUC         0.6945   (blocks of 110 km)
  inflation              +0.1080

  residual range         379.8 km over 282 cells
```

The tool is licensed AGPL-3.0 rather than Apache-2.0, because it is the part intended to be a
product rather than a citation. Everything else in this repository stays permissive.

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

`src/run_real_data.py` reproduces the California numbers and `src/imbalance.py` the British Columbia ones. `src/run_factorial.py` is the first attempt, kept because the report of a failed manipulation is part
of the result.

## Cite it

    beici-dev (2026). Residual spatial structure is necessary for the cross-validation gap;
    locatability sets its size. Zenodo. https://doi.org/10.5281/zenodo.25021236

This release specifically: https://doi.org/10.5281/zenodo.25344578

## License

The experiment, figures and manuscript in this repository are licensed under the Apache License
2.0 (`LICENSE`, `NOTICE`), copyright 2026 beici-dev. `lodestone/` is a separate AGPL-3.0-or-later
work by the same author and is governed by its own `lodestone/LICENSE`.

## Related

- [bc-prospectivity](https://github.com/beici-dev/bc-prospectivity) - the observational study this
  experiment follows from, with a preprint at [10.5281/zenodo.25000642](https://doi.org/10.5281/zenodo.25000642)
- [sedchem](https://github.com/beici-dev/sedchem) · [minform](https://github.com/beici-dev/minform)
  · [petrocalc](https://github.com/beici-dev/petrocalc) · [grainstat](https://github.com/beici-dev/grainstat)

All five tools on one page: https://beici-dev.github.io/beici-dev/
