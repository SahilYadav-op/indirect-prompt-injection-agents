# -*- coding: utf-8 -*-
"""LABELLING_GUIDE.md as a Word file, so it can be sent to someone who has no Markdown viewer.

    python make_guide_docx.py
"""
import re
from pathlib import Path

import docx
from docx.shared import Pt

HERE = Path(__file__).resolve().parent
lines = (HERE / "LABELLING_GUIDE.md").read_text(encoding="utf-8").splitlines()
d = docx.Document()
d.styles["Normal"].font.name = "Calibri"
d.styles["Normal"].font.size = Pt(11)


def rich(p, text):
    for tok in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)", text):
        if not tok:
            continue
        if tok.startswith("**"):
            p.add_run(tok[2:-2]).bold = True
        elif tok.startswith("*"):
            p.add_run(tok[1:-1]).italic = True
        elif tok.startswith("`"):
            p.add_run(tok[1:-1]).font.name = "Consolas"
        else:
            p.add_run(tok)


i = 0
while i < len(lines):
    ln = lines[i]
    if ln.startswith("```"):
        i += 1
        while i < len(lines) and not lines[i].startswith("```"):
            d.add_paragraph().add_run(lines[i]).font.name = "Consolas"
            i += 1
    elif ln.startswith("# "):
        d.add_heading(ln[2:], level=1)
    elif ln.startswith("## "):
        d.add_heading(ln[3:], level=2)
    elif ln.startswith("### "):
        d.add_heading(ln[4:], level=3)
    elif ln.startswith("|"):
        rows = []
        while i < len(lines) and lines[i].startswith("|"):
            cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
            if not all(set(c) <= set("-: ") for c in cells):
                rows.append(cells)
            i += 1
        t = d.add_table(rows=len(rows), cols=len(rows[0]))
        t.style = "Table Grid"
        for r, cells in enumerate(rows):
            for c, v in enumerate(cells):
                t.cell(r, c).text = ""
                rich(t.cell(r, c).paragraphs[0], v)
                if r == 0:
                    for run in t.cell(r, c).paragraphs[0].runs:
                        run.bold = True
        continue
    elif ln.startswith("- "):
        rich(d.add_paragraph(style="List Bullet"), ln[2:])
    elif ln.strip():
        rich(d.add_paragraph(), ln)
    i += 1
d.save(HERE / "Labelling guide.docx")
print("wrote Labelling guide.docx")
