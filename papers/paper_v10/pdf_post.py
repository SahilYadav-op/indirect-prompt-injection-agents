# -*- coding: utf-8 -*-
"""After Word has exported the paper: put the figures back as vector graphics.

Word resamples every picture to about 200 ppi when it writes a PDF, whatever the resolution of the file that
was inserted. This replaces each raster figure in the exported PDF with the vector PDF of the same figure, at
exactly the same position and size, so text and lines in the figures stay sharp at any zoom.
"""
from pathlib import Path

import fitz


def figure_slots(doc):
    """Every placed image, in reading order: page, then column, then top to bottom."""
    slots = []
    for pno, page in enumerate(doc):
        mid = page.rect.width / 2
        for img in page.get_images(full=True):
            xref = img[0]
            for rect in page.get_image_rects(xref):
                if rect.width < 36 or rect.height < 36:      # ignore rules and bullets
                    continue
                col = 0 if (rect.x0 + rect.x1) / 2 < mid else 1
                if rect.width > page.rect.width * 0.6:        # a figure spanning both columns
                    col = 0
                slots.append((pno, col, rect.y0, xref, rect))
    return sorted(slots, key=lambda s: (s[0], s[1], s[2]))


def swap_figures(pdf_path, fig_pdfs, out_path=None, tol=0.03):
    """Replace the i-th raster figure with fig_pdfs[i]. Refuses if the count or any aspect ratio disagrees."""
    pdf_path = Path(pdf_path)
    doc = fitz.open(str(pdf_path))
    slots = figure_slots(doc)
    if len(slots) != len(fig_pdfs):
        raise RuntimeError(f"{len(slots)} images in the PDF but {len(fig_pdfs)} figures given")
    for (pno, _col, _y, xref, rect), fp in zip(slots, fig_pdfs):
        src = fitz.open(str(fp))
        sr = src[0].rect
        a_pdf, a_fig = rect.width / rect.height, sr.width / sr.height
        if abs(a_pdf - a_fig) / a_fig > tol:
            raise RuntimeError(f"aspect mismatch for {Path(fp).name}: slot {a_pdf:.3f}, figure {a_fig:.3f} "
                               f"(page {pno + 1}); the figures are not in the order given")
        page = doc[pno]
        page.delete_image(xref)
        page.show_pdf_page(rect, src, 0)
        src.close()
    out = Path(out_path or pdf_path)
    tmp = out.with_suffix(".tmp.pdf")
    doc.save(str(tmp), garbage=4, deflate=True)
    doc.close()
    tmp.replace(out)
    return len(slots)


def report(pdf_path):
    """Page count, remaining raster images with their resolution, and fonts that are not embedded."""
    doc = fitz.open(str(pdf_path))
    info = {"pages": len(doc), "rasters": [], "unembedded_fonts": set()}
    for pno, page in enumerate(doc):
        for img in page.get_images(full=True):
            if img[2] <= 4 or img[3] <= 4:          # the 1-pixel stub that delete_image leaves behind
                continue
            for rect in page.get_image_rects(img[0]):
                if rect.width < 36 or rect.height < 36:
                    continue
                info["rasters"].append({"page": pno + 1, "ppi": round(img[2] / (rect.width / 72))})
        for f in page.get_fonts(full=True):
            if not f[1] or f[1] == "n/a":
                info["unembedded_fonts"].add(f[3])
    info["unembedded_fonts"] = sorted(info["unembedded_fonts"])
    doc.close()
    return info
