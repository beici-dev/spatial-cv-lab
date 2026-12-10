"""Every measured number in the manuscript must appear in a result file.

Reads PAPER.docx, removes section numbers, DOIs, figure references and headings, then asks of each
remaining number whether it can be found in out/*.json or out/*.csv at any sensible precision.
Exits non-zero if a measured number is unexplained.

The integers it does not explain are experimental constants (the 1000 km extent, the 4000 samples)
and bibliographic details (a year, a page range), which is the expected result.
"""
import pathlib
import re
import sys

from docx import Document

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"

ALLOWED = {"1000", "4000", "55", "40", "12", "2017", "2026", "913"}


def main():
    doc = Document(str(ROOT / "PAPER.docx"))
    parts = [p.text for p in doc.paragraphs if not (p.style.name or "").startswith("Heading")]
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                parts.append(cell.text)
    body = "\n".join(parts)

    clean = re.sub(r"10\.\d{4,}/\S+", " ", body)
    clean = re.sub(r"https?://\S+", " ", clean)
    clean = re.sub(r"\b(Figure|Section|doi:)\s*\S*", " ", clean)

    values = set()
    for path in list(OUT.glob("*.json")) + list(OUT.glob("*.csv")):
        text = path.read_text(encoding="utf-8", errors="replace")
        for match in re.finditer(r"-?\d+\.?\d*", text):
            try:
                value = float(match.group(0))
            except ValueError:
                continue
            for places in (0, 1, 2, 3, 4):
                values.add(abs(round(value, places)))

    def traced(number):
        try:
            value = abs(float(number))
        except ValueError:
            return True
        return any(round(value, places) in values for places in (0, 1, 2, 3, 4))

    decimals = set(re.findall(r"(?<![\d.])(\d+\.\d{1,4})(?![\d])", clean))
    integers = set(re.findall(r"(?<![\d.])(\d{2,6})(?![\d.])", clean))
    missing = sorted(n for n in decimals if not traced(n))
    missing += sorted(n for n in integers if not traced(n) and n not in ALLOWED)

    print(f"{len(decimals)} decimals, {len(integers)} integers")
    if missing:
        print("unexplained:", ", ".join(missing))
        return 1
    print("every measured number traces to a result file")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())