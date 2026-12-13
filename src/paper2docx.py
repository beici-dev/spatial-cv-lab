# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Render a bound manuscript to .docx, carrying the verdict it earned.

The input is the output of `sciagent paper`, so the numbers in it are already bound to result files.
This script formats; it does not decide.

The stamp on the last line is read from the sidecar that `sciagent paper` writes next to the
manuscript. An earlier version took it as command-line arguments, which made the stamp a claim typed
in by whoever ran the renderer rather than a record of an audit that happened. A manuscript that says
"audited: PASS" must mean that the audit ran and passed, not that someone said so.

Usage
    python src/paper2docx.py paper-build.md MANUSCRIPT.docx

If the sidecar is absent the document is still rendered, with a stamp that says so. An unstamped
document is honest; a falsely stamped one is not.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

import docx
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH


def style_document(document: docx.Document) -> None:
    normal = document.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.25


def read_sidecar(markdown_path: pathlib.Path) -> dict | None:
    """The audit record `sciagent paper` writes beside the manuscript, if it exists."""
    sidecar = markdown_path.with_suffix("").with_suffix(".audit.json")
    if not sidecar.exists():
        return None
    try:
        return json.loads(sidecar.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def stamp_text(record: dict | None) -> str:
    if record is None:
        return "no audit record found beside this manuscript; the numbers are bound but unverified here"
    parts = [f"audited: {record.get('verdict', '?')}"]
    slots = record.get("slots")
    if slots is not None:
        parts.append(f"{slots} numbers bound by name")
    numbers = record.get("numbers") or {}
    if numbers.get("checked"):
        parts.append(f"{numbers.get('traced', 0)}/{numbers.get('checked')} traced")
    if record.get("issues"):
        parts.append(f"{len(record['issues'])} open issue(s)")
    built = record.get("built")
    if built:
        parts.append(built[:10])
    return " \u00b7 ".join(parts)


def add_stamp(document: docx.Document, text: str, rejected: bool) -> None:
    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.font.size = Pt(8)
    run.italic = True
    run.font.color.rgb = RGBColor(0xA0, 0x3A, 0x3A) if rejected else RGBColor(0x5C, 0x66, 0x72)


def render(markdown: str, document: docx.Document) -> None:
    lines = markdown.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if not line:
            i += 1
            continue

        if line.startswith("# ") and not line.startswith("## "):
            p = document.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(line[2:].strip())
            run.bold = True
            run.font.size = Pt(17)
            i += 1
            continue

        if line.startswith("## "):
            p = document.add_paragraph()
            p.paragraph_format.space_before = Pt(14)
            run = p.add_run(line[3:].strip())
            run.bold = True
            run.font.size = Pt(13)
            i += 1
            continue

        # The first short line after the title is the author.
        if len(line) < 60 and not re.search(r"[.!?]", line) and i < 4:
            p = document.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.add_run(line.strip()).font.size = Pt(11)
            i += 1
            continue

        block = [line]
        j = i + 1
        while j < len(lines) and lines[j].strip() and not lines[j].startswith("#"):
            block.append(lines[j].strip())
            j += 1
        p = document.add_paragraph(" ".join(block))
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        i = j


def main() -> int:
    if len(sys.argv) < 3:
        sys.stderr.write("usage: paper2docx.py <paper-build.md> <out.docx>\n")
        return 2

    src = pathlib.Path(sys.argv[1])
    dst = pathlib.Path(sys.argv[2])

    markdown = src.read_text(encoding="utf-8")
    record = read_sidecar(src)

    document = docx.Document()
    style_document(document)
    section = document.sections[0]
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(1.0)

    render(markdown, document)
    document.add_paragraph()
    add_stamp(document, stamp_text(record), bool(record and record.get("rejected")))

    document.save(str(dst))
    print(f"  written {dst}")
    print(f"  stamp: {stamp_text(record)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
