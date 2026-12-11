# LODESTONE

Prospectivity maps, audited.

A mineral prospectivity map is a claim about where to drill. Almost all of them are validated by
random cross-validation, which on spatially autocorrelated data reports a skill the map does not
have. The difference is paid for in dry holes.

LODESTONE measures that difference, on a map you already have, in one command.

## Run it

```
python src/audit.py --data out/bc_input.parquet --label y --lat lat --lon lon --block-km 110
```

Output on a public British Columbia stream-sediment survey, 48,980 samples, 1,397 deposit sites:

```
  samples                48980
  positives              1397  (2.85%)

  reported random CV AUC 0.8024
  blocked CV AUC         0.6945   (blocks of 110 km)
  inflation              +0.1080

  residual range         379.8 km over 282 cells
  locatability           3.24x chance (grid dependent, see note)
```

The first line is what a cross-validation table reports. The second is what survives when the model
cannot memorise the ground it has already seen. **A tenth of an AUC point, on the same model, same
features, same data.**

## What each number means

| field | what it is | what to do with it |
| --- | --- | --- |
| `reported_random_cv_auc` | the number a paper would print | treat as an upper bound |
| `blocked_cv_auc` | the same model, held out in contiguous blocks | the number to plan on |
| `inflation` | the difference | the part that is artefact |
| `residual_range_km` | how far the model's own error reaches | if it is long, blocking will cost a lot, and that cost is the honest number |
| `locatability_x` | how well the features recover a position | **reported with a warning: not comparable across studies** |

## Why the locatability column carries a warning

The usual diagnostic in the literature is locatability, and published values cannot be compared
across studies. On one feature set, changing only the grid used to define a position moves the index
from 1.76 to 3.72 times chance. A number that depends on an undocumented binning choice is not a
measurement of the data.

That is why this tool leads with the blocked score and reports the residual range in kilometres.

## What is behind it

Three results, all published, all reproducible.

1. **The mechanism.** A controlled experiment on synthetic data where each candidate cause can be
   switched off, 54 runs. Neither locatability nor a structured residual inflates anything on its
   own: a locatability of 39 times chance produced +0.0004 (p = 0.37) when the residual was
   independent. Both together produced up to +0.070. Both are necessary.
2. **The diagnostic.** The range of the model's residual is measurable from a map you already have,
   with one non-obvious step: probability residuals from a binary label carry irreducible variance
   near 0.25 that swamps the spatial signal, so the residual must be aggregated within cells before
   a variogram will fit.
3. **The limit.** The mechanism transfers to real data and the magnitudes do not. On the same British
   Columbia survey the experiment predicts +0.126 where +0.029 is observed. The tool reports what it
   measures and does not extrapolate.

## Where this sits against the state of the art

Frontier exploration companies now sell explainability: every target carries the geology that drove
it, so a geologist can ask whether it makes sense. That is necessary and it is not sufficient. A
leaked feature produces a target with a perfectly plausible geological rationale, and legibility does
not detect leakage.

What detects leakage is measuring the score with the ground taken away. That is a different product,
it is cheap to run, and no one currently sells it.

## Honest position

- Research and open-source software. No revenue, no team, no client.
- The audit has been run on public data only.
- The British Columbia deployment figure in the accompanying paper rests on 117 deposit samples,
  interval [26.2, 43.2].
- The tool reports its own limits; `--help` lists what it does not do.

## Citing

Concept DOI, observational work: 10.5281/zenodo.25000642
Concept DOI, controlled experiment: 10.5281/zenodo.25040929

Licence: MIT for code, CC-BY-4.0 for text.