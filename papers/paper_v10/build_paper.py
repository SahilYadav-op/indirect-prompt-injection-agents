# -*- coding: utf-8 -*-
"""Research paper, IEEE conference format (Word + PDF).

    python paper_stats.py      # numbers.json from the run logs
    python figures.py          # figs/*.png and figs/*.pdf
    python build_paper.py      # build/<NAME>.docx and .pdf

No number is typed into the text. Each one is read from numbers.json and formatted by common.py, and every
qualitative statement that depends on the data ("X was the most secure setting") is guarded by a check() call
that stops the build if the data no longer supports it.
"""
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

import docx
import fitz

import common
from common import load
from ieee import C, J, Paper
from pdf_post import report, swap_figures
from refs import REFS

HERE = Path(__file__).resolve().parent
FIG = HERE / "figs"
OUT = HERE / "build"
OUT.mkdir(exist_ok=True)
NAME = "Research Paper - IEEE (revised v10)"
if os.environ.get("PAPER_DRAFT"):          # built from an incomplete grid: never to be mistaken for the paper
    NAME += " DRAFT"
TITLE = ("What Do Prompt Injection Defences Cost? A Matched-Pair Benchmark for Small Tool-Calling "
         "LLM Agents on a Read-Only Task")
AUTHORS = ["Sahil Yadav", "Khushi Bhagat", "Vibha Nehra"]
AFFIL = ["Department of Computer Science and Engineering, Amity School of Engineering and Technology",
         "Amity University Uttar Pradesh, Noida, Uttar Pradesh, India"]
# E-mails and the corresponding author (third review, point 14) come from authors_private.json, which is not
# published with the code. Without that file the paper is built without e-mails.
PRIVATE = HERE / "authors_private.json"
CONTACT = json.loads(PRIVATE.read_text(encoding="utf-8")) if PRIVATE.exists() else None


def to_pdf(docx_path, pdf_path, tries=4):
    """Word's own PDF export, from a private temporary copy (retries when Word returns without a file)."""
    Path(pdf_path).unlink(missing_ok=True)
    import pythoncom
    import win32com.client
    pythoncom.CoInitialize()
    for attempt in range(tries):
        tmp = Path(tempfile.mkdtemp(prefix="paper_export_"))
        src, out = tmp / "paper.docx", tmp / "paper.pdf"
        shutil.copy(docx_path, src)
        word = win32com.client.DispatchEx("Word.Application")
        word.Visible = False
        try:
            d = word.Documents.Open(str(src), ReadOnly=True)
            d.ExportAsFixedFormat(OutputFileName=str(out), ExportFormat=17, OpenAfterExport=False, OptimizeFor=0,
                                  IncludeDocProps=True, CreateBookmarks=1, DocStructureTags=True)
            d.Close(False)
        except Exception as e:  # noqa: BLE001
            print("export attempt", attempt + 1, "failed:", str(e)[:80], flush=True)
        finally:
            try:
                word.Quit()
            except Exception:  # noqa: BLE001
                pass
        if out.exists():
            shutil.move(str(out), str(pdf_path))
            shutil.rmtree(tmp, ignore_errors=True)
            return
        time.sleep(3)
    raise RuntimeError("Word produced no PDF")


def build(draft=False):
    N = load()
    doc = docx.Document()
    P = Paper(doc)
    P.setup()
    P.figs = []                      # figure files in the order they are placed, for the vector swap
    _figure = P.figure

    def figure(path, width, caption):
        P.figs.append(Path(path).with_suffix(".pdf"))
        return _figure(path, width, caption)
    P.figure = figure

    import sec_front
    import sec_results

    # ------------------------------------------------------------ title block --
    P.title(TITLE.replace("Cost? ", "Cost?\n"))      # the subtitle starts its own line
    # a line that ends with a manual line break is not stretched (the line before the repository link)
    from docx.oxml import OxmlElement as _ox
    from docx.oxml.ns import qn as _qn
    doc.settings.element.find(_qn("w:compat")).insert(0, _ox("w:doNotExpandShiftReturn"))
    k = CONTACT["corresponding"] if CONTACT else None
    names = [a + ("*" if i == k else "") for i, a in enumerate(AUTHORS)]
    P.para(", ".join(names[:-1]) + ", and " + names[-1], 11, C, indent=False, after=2)
    for i, line in enumerate(AFFIL):
        last = i == len(AFFIL) - 1 and not CONTACT
        P.para(f"*{line}*", 10, C, indent=False, after=12 if last else 0)
    if CONTACT:
        assert len(CONTACT["emails"]) == len(AUTHORS), "one e-mail per author, in author order"
        p = P.para("", 10, C, indent=False, after=12 if k is None else 0)
        P.run(p, ", ".join(CONTACT["emails"]), 10)
        if k is not None:           # fourth review, C1: the guide's format, "*Corresponding author: <e-mail>"
            p = P.para("", 10, C, indent=False, after=12)
            P.run(p, "*Corresponding author: " + CONTACT["emails"][k], 10)
    else:
        print("authors_private.json not found: built without e-mails")
    P.columns(2)

    sec_results.abstract(P, N, doc)
    sec_results.introduction(P, N)
    sec_front.related(P)
    sec_front.threat(P, N)          # Table I is placed inside, after the threat-model paragraph
    sec_front.design(P, N, FIG)
    sec_front.setup(P, N)
    sec_results.results(P, N, FIG)
    sec_results.discussion(P, N)
    sec_results.limitations(P, N)
    sec_results.closing(P, N)
    sec_results.acknowledgment(P, N)

    # ------------------------------------------------------------ references --
    P.section("References")
    missing = [k for k in P.cites if k not in REFS]
    assert not missing, missing
    for i, k in enumerate(P.cites, start=1):
        P.reference(i, REFS[k])
    unused = [k for k in REFS if k not in P.cites]
    if unused:
        print("references defined but not cited:", unused)
    P.columns(2)   # a closing continuous break balances the two columns on the last page, as IEEE expects
    # The break lives in an empty paragraph. When the last page is full to the bottom, that paragraph alone spills
    # onto an otherwise empty extra page, so it is made 1 pt high: it can never add a page by itself.
    from docx.enum.text import WD_LINE_SPACING
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt
    # The final (empty) section also needs a paragraph; without an explicit one Word supplies a full-height line,
    # which spills onto a new page in the same way. So the final section gets its own 1 pt paragraph too.
    def one_point(par):
        pf = par.paragraph_format
        pf.space_before, pf.space_after = Pt(0), Pt(0)
        pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        pf.line_spacing = Pt(1)
        ppr = par._p.get_or_add_pPr()
        rpr = ppr.find(qn("w:rPr"))
        if rpr is None:
            rpr = OxmlElement("w:rPr")
            sect = ppr.find(qn("w:sectPr"))        # schema order: w:rPr comes before w:sectPr
            if sect is not None:
                sect.addprevious(rpr)
            else:
                ppr.append(rpr)
        for tag in ("w:sz", "w:szCs"):
            el = OxmlElement(tag)
            el.set(qn("w:val"), "2")
            rpr.append(el)

    brk = doc.paragraphs[-1]
    if not brk.text.strip():
        one_point(brk)
        one_point(doc.add_paragraph())

    cpr = doc.core_properties
    cpr.author, cpr.last_modified_by = "; ".join(AUTHORS), AUTHORS[0]
    from spelling import americanize
    cpr.title = americanize(TITLE)
    cpr.comments = ""
    out_docx, out_pdf = OUT / f"{NAME}.docx", OUT / f"{NAME}.pdf"
    doc.save(out_docx)
    to_pdf(out_docx, out_pdf)
    n_swapped = swap_figures(out_pdf, P.figs)
    rep = report(out_pdf)
    (OUT / "number_registry.json").write_text(json.dumps(sorted(common.REG), indent=0), encoding="utf-8")
    print("pages:", rep["pages"], "| references:", len(P.cites), "| tables:", P.tab_n, "| figures:", P.fig_n,
          "| vector figures:", n_swapped, "| raster images left:", rep["rasters"],
          "| fonts not embedded:", rep["unembedded_fonts"])
    return P


if __name__ == "__main__":
    build(draft="--draft" in sys.argv)
