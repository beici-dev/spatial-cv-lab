# AGENTS.md

Instructions for anyone working in this repository, human or model.

## What this is

A controlled experiment on synthetic data that separates the two conditions which inflate spatial cross-validation, plus the diagnostic that measures them on real data.

## Run it

```
python src/run_factorial2.py   # 54 runs, about 16 minutes
python src/figures.py          # the three figures in the paper
python src/paper_stats.py      # every statistic the paper quotes, written to out/
python src/audit_paper.py      # every decimal in PAPER.docx against a result file
```

**Verify before you claim a change works:** python src/audit_paper.py and python -m pytest tests -q must both pass.

## Rules

- run_factorial.py is the first attempt whose manipulation failed (locatability 18.3 -> 19.5, not a manipulation). It stays in the repository and its null result is not a finding.
- The locatability index depends on the grid; never compare it across studies.
- lodestone/ is AGPL-3.0 while the rest of the repository is Apache-2.0. That split is deliberate.

## Do not

- Do not report the magnitudes as transferring to real data; the paper says they do not.
- Do not remove the -0.25 allowlist entry in audit_paper.py; it is p(1-p), not a measurement.

## Licence

Apache-2.0 (lodestone/ is AGPL-3.0) — copyright beici-dev.
