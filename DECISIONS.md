# Decisions

Dated records of the forks in the road, what was chosen, and what it cost.

## 2026-12-10 — The first locatability manipulation did nothing

**The problem.** Appending two coordinate columns to the features moved locatability from 18.3 to 19.5 times chance. That is not a manipulation; the model already had the coordinates in effect. The null result from that run was initially read as evidence and then retracted.

**The choice.** Replaced with covariate correlation length, verified to move the index from 1.0 to 36.8 across the range used. run_factorial.py stays in the repository as the record of the failure.

## 2026-12-10 — Variogram on raw probability residuals always returned the lower bound

**The problem.** A probability residual from a binary label carries irreducible variance near 0.25 that is independent between samples. It swamps the spatial signal completely.

**The choice.** Aggregate the residual within cells before fitting. The nugget-to-sill ratio is the diagnostic that the aggregation worked.

## 2026-12-11 — The locatability index is not a property of the data

**The problem.** On one feature set, changing only the grid used to define a position moved the index from 1.76 to 3.72 times chance. Published ratios are therefore not comparable across studies.

**The choice.** The tool leads with the blocked score and reports the residual range in kilometres instead.

## 2026-12-11 — Two identifiers shared one field name

**The problem.** The daemon protocol used `id` for both the request correlation and the session name. A request that named a session overwrote its own correlation id, so the caller waited for a timeout.

**The choice.** Split into `rid` for correlation and `id` for the session, and documented the distinction in protocol.mjs so it is not reunited by accident.

## 2026-12-13 — Figures follow the journal style, not the notebook style

**The problem.** The three figures in this paper were drawn with ad-hoc rcParams, which is why the
type in them did not match the type in the manuscript and the two papers in this line looked like
they came from different hands.

**The choice.** SciencePlots with the `no-latex` variant, which sets type sizes and line weights to a
journal's proportions without pulling LaTeX in as a dependency. Colour choices follow Crameri's maps
where a continuous scale is involved, so the ramp stays ordered for a colour-vision-deficient reader
and in greyscale print.
