# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Every measured number in the manuscript must appear in a result file.

A limitation worth stating rather than hiding: this audit matches by value, and value matching
produces coincidences. A stored proportion of 0.0782 registers as 7.82 once percentages are
considered, so a manuscript figure can appear traceable without having come from that file. The
check catches a hand-edited number that appears nowhere, and it does not prove provenance. The
statistics the paper quotes in prose are additionally produced by src/paper_stats.py, which writes
them to out/paper_stats.json in one pass, so their provenance is the script rather than the match.


Reads PAPER.docx, removes section numbers, DOIs, figure references and headings, then asks of each
remaining number whether it can be found in out/*.json or out/*.csv at any sensible precision.
Exits non-zero if a measured number is unexplained.

The integers it does not explain are experimental constants (the 1000 km extent, the 4000 samples).
"""
import pathlib
import re
import sys

from docx import Document

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"

# Experimental constants, bibliographic details, and one theoretical quantity: 0.25 is the
# irreducible variance p(1-p) of a probability residual at a balanced label rate.
ALLOWED = {"1000", "4000", "55", "40", "12", "2017", "2026", "913", "0.25"}


def main():
    doc = Document(str(ROOT / "PAPER.docx"))
    parts = []
    for p in doc.paragraphs:
        # Citations are not results: stop at the bibliography so years and page ranges are not
        # reported as unexplained measurements.
        if p.text.strip().lower() in ("references", "bibliography"):
            break
        if not (p.style.name or "").startswith("Heading"):
            parts.append(p.text)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                parts.append(cell.text)
    body = "\n".join(parts)

    clean = re.sub(r"10\.\d{4,}/\S+", " ", body)
    clean = re.sub(r"https?://\S+", " ", clean)
    clean = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", " ", clean)  # a date stamp is metadata, not a measurement
    clean = re.sub(r"\b(Figure|Section|doi:)\s*\S*", " ", clean)

    values = set()
    for path in list(OUT.glob("*.json")) + list(OUT.glob("*.csv")):
        text = path.read_text(encoding="utf-8", errors="replace")
        for match in re.finditer(r"-?\d+\.?\d*", text):
            try:
                value = float(match.group(0))
            except ValueError:
                continue
            # results are stored as proportions and the text sometimes writes percentages,
            # so register both forms or the audit silently skips every percentage
            for places in (0, 1, 2, 3, 4):
                values.add(abs(round(value, places)))
                values.add(abs(round(value * 100.0, places)))

    def traced(number):
        try:
            value = abs(float(number))
        except ValueError:
            return True
        # the comparison must never be coarser than the manuscript's own precision:
        # rounding 7.82 to zero places gives 8.0, which matches any 8 in any file, and
        # an audit that accepts that is reporting a coincidence as provenance
        places = len(number.split(".")[1]) if "." in number else 0
        return any(round(value, q) in values for q in (places, places + 1, places + 2))

    decimals = set(re.findall(r"(?<![\d.])(\d+\.\d{1,4})(?![\d])", clean))
    integers = set(re.findall(r"(?<![\d.])(\d{2,6})(?![\d.])", clean))
    missing = sorted(n for n in decimals if not traced(n) and n not in ALLOWED)
    missing += sorted(n for n in integers if not traced(n) and n not in ALLOWED)

    print(f"{len(decimals)} decimals, {len(integers)} integers")
    if missing:
        print("unexplained:", ", ".join(missing))
        return 1
    print("every measured number traces to a result file")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())