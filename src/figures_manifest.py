# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Build the manifest this paper's slots resolve against.

Unlike the companion repository, the values here mostly already exist as a purpose-built summary
(out/paper_stats.json). What this script adds is the flat index the binder needs, plus the two values
that live inside lists and would otherwise have to be typed: the California conditions and the
grid-dependence sweep.
"""
from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"


def main() -> None:
    stats = json.loads((OUT / "paper_stats.json").read_text(encoding="utf-8"))
    cal = json.loads((OUT / "california.json").read_text(encoding="utf-8"))

    m: dict[str, object] = {}

    # --- the factorial -------------------------------------------------------
    m["factorial"] = {
        "runs": stats["n_runs"],
        "cells": stats["n_cells"],
        "seeds_per_cell": stats["seeds_per_cell"],
        "independent_cells": stats["n_independent_cells"],
        "structured_cells": stats["n_structured_cells"],
    }

    # --- the two conditions --------------------------------------------------
    m["independent"] = {
        "mean": stats["independent_mean"],
        "max": stats["independent_max"],
        "ci_low": stats["independent_ci_low"],
        "ci_high": stats["independent_ci_high"],
        "tost_p": stats["independent_tost_p"],
        "equivalent": stats["independent_equivalent"],
    }
    m["structured"] = {
        "r": stats["structured_r"],
        "p": stats["structured_p"],
        "slope": stats["structured_slope"],
        "slope_lo": stats["structured_slope_ci_low"],
        "slope_hi": stats["structured_slope_ci_high"],
    }
    m["high_locatability"] = {
        "independent": stats["high_loc_independent"],
        "structured": stats["high_loc_structured"],
        "welch_t": stats["high_loc_welch_t"],
        "p": stats["high_loc_p"],
    }
    m["interaction"] = {
        "structured_block_p": stats["interaction_structured_block_p"],
        "range_block_p": stats["interaction_range_block_p"],
    }
    m["locatability"] = {
        "min": stats["locatability_min"],
        "max": stats["locatability_max"],
    }

    # --- imbalance -----------------------------------------------------------
    imb = stats["imbalance"]
    m["imbalance"] = {
        k: {"inflation": v["inflation"], "sd": v["sd"]} for k, v in imb.items()
    }

    # --- California ----------------------------------------------------------
    without, with_coords = cal["conditions"]
    m["california"] = {
        "without": {
            "locatability": without["locatability"],
            "range_km": without["residual_range_km"],
            "inflation": without["inflation"],
        },
        "with": {
            "locatability": with_coords["locatability"],
            "range_km": with_coords["residual_range_km"],
            "inflation": with_coords["inflation"],
        },
    }

    # --- grid dependence -----------------------------------------------------
    sweep = {g["grid"]: g["locatability"] for g in cal["grid_dependence"]}
    m["grid"] = {
        "sweep": sweep,
        "min": min(sweep.values()),
        "max": max(sweep.values()),
        "min_at": min(sweep, key=sweep.get),
        "max_at": max(sweep, key=sweep.get),
    }

    # --- covariate range sweep ----------------------------------------------
    m["covariate_range"] = {
        k.replace(" km", ""): v for k, v in stats["locatability_by_covariate_range"].items()
    }

    m["_provenance"] = {
        "factorial.*": "paper_stats.json",
        "independent.*": "paper_stats.json",
        "structured.*": "paper_stats.json",
        "high_locatability.*": "paper_stats.json",
        "interaction.*": "paper_stats.json",
        "locatability.*": "paper_stats.json",
        "imbalance.*": "paper_stats.json",
        "california.*": "california.json:conditions",
        "grid.*": "california.json:grid_dependence",
        "covariate_range.*": "paper_stats.json",
    }

    path = OUT / "manifest.json"
    path.write_text(json.dumps(m, indent=2, ensure_ascii=False), encoding="utf-8")

    leaves = 0
    def count(o):
        nonlocal leaves
        for v in o.values():
            if isinstance(v, dict): count(v)
            else: leaves += 1
    count(m)
    print(f"manifest.json written: {leaves} leaf values")
    print(f"grid dependence spans {m['grid']['min']} ({m['grid']['min_at']}) to {m['grid']['max']} ({m['grid']['max_at']})")


if __name__ == "__main__":
    main()