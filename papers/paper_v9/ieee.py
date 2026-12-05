# -*- coding: utf-8 -*-
"""IEEE conference layout in Word (python-docx): US Letter, two columns of 3.5 in, Times New Roman.

Follows the IEEE conference template: 24 pt title, 9 pt bold abstract, 10 pt body with first-line
indent, small-caps section heads numbered with Roman numerals, italic lettered subsections, table
captions above (TABLE I, small caps), figure captions below (Fig. 1.), 8 pt references.
"""
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

TNR = "Times New Roman"
J, C, L = WD_ALIGN_PARAGRAPH.JUSTIFY, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT
COL_W = 3.5
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]


class Paper:
    def __init__(self, doc):
        self.doc = doc
        self.sec_n = 0
        self.sub_n = 0
        self.tab_n = 0
        self.fig_n = 0
        self.cites = []          # keys in order of first citation

    # ---------------------------------------------------------------- setup --
    def setup(self):
        d = self.doc
        st = d.styles["Normal"]
        st.font.name = TNR
        st.font.size = Pt(10)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), TNR)
        pf = st.paragraph_format
        pf.space_before = pf.space_after = Pt(0)
        pf.line_spacing = 1.0
        s = d.sections[0]
        s.page_width, s.page_height = Inches(8.5), Inches(11)
        s.top_margin, s.bottom_margin = Inches(0.75), Inches(1.0)
        s.left_margin = s.right_margin = Inches(0.625)
        self.cols(s, 1)
        # automatic hyphenation keeps justified narrow columns even
        sp = d.settings.element
        h = OxmlElement("w:autoHyphenation")
        z = OxmlElement("w:hyphenationZone")      # narrower zone: more hyphenation, smaller word gaps
        z.set(qn("w:val"), "144")
        anchor = sp.find(qn("w:defaultTabStop"))
        if anchor is not None:
            anchor.addnext(h)
        else:
            sp.insert(0, h)
        h.addnext(z)
        # keep figures at full resolution (Word otherwise downsamples them to 220 ppi on save)
        sp.insert_element_before(OxmlElement("w:doNotAutoCompressPictures"), "w:forceUpgrade", "w:captions",
                                 "w:readModeInkLockDown", "w:smartTagType", "w:shapeDefaults",
                                 "w:doNotEmbedSmartTags", "w:decimalSymbol", "w:listSeparator")

    @staticmethod
    def cols(section, n, space=0.25):
        sp = section._sectPr
        c = sp.find(qn("w:cols"))
        if c is None:
            c = OxmlElement("w:cols")
            sp.append(c)
        c.set(qn("w:num"), str(n))
        c.set(qn("w:space"), str(int(space * 1440)))

    def columns(self, n):
        """Start a continuous section with n columns (the content before keeps its own layout)."""
        self.doc.add_section(WD_SECTION.CONTINUOUS)
        brk = self.doc.paragraphs[-1]
        brk.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        brk.paragraph_format.line_spacing = Pt(1)
        brk.paragraph_format.space_after = Pt(0)
        self.cols(self.doc.sections[-1], n)

    @staticmethod
    def word(n, cap=False):
        """Numbers up to twelve as words, as IEEE style asks for in running text."""
        w = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
             "twelve"]
        s = w[n] if 0 <= n <= 12 else str(n)
        return s.capitalize() if cap else s

    # ------------------------------------------------------------- citations --
    def c(self, *keys):
        nums = []
        for k in keys:
            if k not in self.cites:
                self.cites.append(k)
            nums.append(self.cites.index(k) + 1)
        nums = sorted(set(nums))
        # IEEE style: [1], [3]-[5]
        out, i = [], 0
        while i < len(nums):
            j = i
            while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
                j += 1
            out.append(f"[{nums[i]}]" if j == i else (f"[{nums[i]}], [{nums[j]}]" if j == i + 1 else f"[{nums[i]}]–[{nums[j]}]"))
            i = j + 1
        return ", ".join(out)

    # -------------------------------------------------------------- text ----
    def run(self, p, text, size=10, bold=False, italic=False, sc=False, mono=False, sup=False):
        if not getattr(self, "keep_spelling", False):     # IEEE style: American spelling (spelling.py)
            from spelling import americanize
            text = americanize(text)
        # names such as GPT-4 must never break at their hyphen
        text = text.replace("GPT-4", "GPT‑4")
        if "‑" in text:
            r = p.add_run()
            for i, part in enumerate(text.split("‑")):
                if i:
                    r._r.append(OxmlElement("w:noBreakHyphen"))
                t = OxmlElement("w:t")
                t.set(qn("xml:space"), "preserve")
                t.text = part
                r._r.append(t)
        else:
            r = p.add_run(text)
        r.font.name = "Courier New" if mono else TNR
        r._element.get_or_add_rPr()
        rf = r._element.rPr.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts")
            r._element.rPr.insert(0, rf)
        rf.set(qn("w:eastAsia"), r.font.name)
        r.font.size = Pt(size)
        r.bold, r.italic = bold, italic
        r.font.small_caps = sc
        if sup:
            r.font.superscript = True
        return r

    def rich(self, p, text, size=10, base_italic=False):
        """*italic* and **bold** markup, `code` for monospace."""
        import re
        for tok in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)", text):
            if not tok:
                continue
            if tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
                self.run(p, tok[2:-2], size, bold=True, italic=base_italic)
            elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
                self.run(p, tok[1:-1], size, italic=not base_italic)
            elif tok.startswith("`") and tok.endswith("`") and len(tok) > 2:
                # tool names in italics: monospace words cannot hyphenate and open wide gaps in justified columns
                self.run(p, tok[1:-1], size, italic=not base_italic)
            else:
                self.run(p, tok, size, italic=base_italic)
        return p

    def para(self, text, size=10, align=J, indent=True, before=0, after=0, italic=False, keep=False):
        p = self.doc.add_paragraph()
        p.alignment = align
        f = p.paragraph_format
        f.first_line_indent = Inches(0.2) if indent else None
        f.space_before, f.space_after = Pt(before), Pt(after)
        f.keep_with_next = keep
        self.rich(p, text, size, base_italic=italic)
        return p

    def bullet(self, text, size=10):
        p = self.doc.add_paragraph()
        p.alignment = J
        f = p.paragraph_format
        f.left_indent = Inches(0.25)
        f.first_line_indent = Inches(-0.13)
        self.run(p, "•  ", size)
        self.rich(p, text, size)
        return p

    def title(self, text):
        p = self.para(text, 24, C, indent=False, after=10)
        return p

    def section(self, name):
        self.sec_n += 1
        self.sub_n = 0
        p = self.doc.add_paragraph(style="Heading 1")
        p.alignment = C
        f = p.paragraph_format
        f.space_before, f.space_after = Pt(8), Pt(4)
        f.keep_with_next = True
        f.first_line_indent = None
        label = f"{ROMAN[self.sec_n - 1]}. {name}" if name not in ("References", "Acknowledgment") else name
        r = self.run(p, label, 10, sc=True)
        r.font.color.rgb = None
        self._plain_heading(p)
        return p

    def subsection(self, name):
        self.sub_n += 1
        p = self.doc.add_paragraph(style="Heading 2")
        p.alignment = L
        f = p.paragraph_format
        f.space_before, f.space_after = Pt(4), Pt(2)
        f.keep_with_next = True
        self.run(p, f"{chr(64 + self.sub_n)}. {name}", 10, italic=True)
        self._plain_heading(p)
        return p

    @staticmethod
    def _plain_heading(p):
        """Heading styles carry colour and theme fonts in the default template; force black Times."""
        from docx.shared import RGBColor
        for r in p.runs:
            r.font.color.rgb = RGBColor(0, 0, 0)
            r.font.name = TNR
        rpr = p.style.element.get_or_add_rPr()
        for tag in ("w:color", "w:rFonts"):
            for el in rpr.findall(qn(tag)):
                rpr.remove(el)

    # -------------------------------------------------------- floats ----------
    def table_caption(self, text):
        self.tab_n += 1
        p = self.para(f"TABLE {ROMAN[self.tab_n - 1]}", 8, C, indent=False, before=6, keep=True)
        p.runs[0].font.small_caps = False
        q = self.doc.add_paragraph()
        q.alignment = C
        q.paragraph_format.space_after = Pt(3)
        q.paragraph_format.keep_with_next = True
        self.run(q, text, 8, sc=True)
        return f"Table {ROMAN[self.tab_n - 1]}"

    def table(self, header, rows, widths, size=7.5, align=None, bold_first_col=False, mono_cols=()):
        t = self.doc.add_table(rows=1 + len(rows), cols=len(header))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        align = align or ["l"] * len(header)
        amap = {"l": L, "c": C, "r": WD_ALIGN_PARAGRAPH.RIGHT}
        tblPr = t._tbl.tblPr
        borders = OxmlElement("w:tblBorders")
        # rows and columns keep their grid, but no border is printed (Word shows the grid only on screen)
        for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
            e = OxmlElement(f"w:{side}")
            e.set(qn("w:val"), "nil")
            borders.append(e)
        tblPr.append(borders)
        mar = OxmlElement("w:tblCellMar")
        for side, v in (("top", 45), ("left", 60), ("bottom", 45), ("right", 60)):
            e = OxmlElement(f"w:{side}")
            e.set(qn("w:w"), str(v))
            e.set(qn("w:type"), "dxa")
            mar.append(e)
        tblPr.append(mar)
        for ri, vals in enumerate([header] + rows):
            row = t.rows[ri]
            trPr = row._tr.get_or_add_trPr()
            trPr.append(OxmlElement("w:cantSplit"))
            if ri == 0:
                trPr.append(OxmlElement("w:tblHeader"))
            for ci, v in enumerate(vals):
                cell = row.cells[ci]
                cell.width = Inches(widths[ci])
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                cell.text = ""
                p = cell.paragraphs[0]
                p.alignment = amap[align[ci]]
                p.paragraph_format.first_line_indent = None
                p.paragraph_format.line_spacing = 1.0
                # never hyphenate inside a table cell ("reword-ings" across two lines reads badly)
                ppr = p._p.get_or_add_pPr()
                ppr.insert_element_before(OxmlElement("w:suppressAutoHyphens"), "w:kinsoku", "w:wordWrap",
                                          "w:overflowPunct", "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN",
                                          "w:bidi", "w:adjustRightInd", "w:snapToGrid", "w:spacing", "w:ind",
                                          "w:contextualSpacing", "w:mirrorIndents", "w:suppressOverlap", "w:jc",
                                          "w:textDirection", "w:textAlignment", "w:textboxTightWrap", "w:outlineLvl",
                                          "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr", "w:pPrChange")
                p.paragraph_format.keep_with_next = ri < len(rows)
                if ri == 0:
                    self.run(p, str(v), size, bold=True)
                else:
                    if ci in mono_cols:
                        self.run(p, str(v), size - 0.5, mono=True)
                    else:
                        self.rich(p, str(v), size)
                        if bold_first_col and ci == 0:
                            for r in p.runs:
                                r.bold = True
        for gc, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), widths):
            gc.set(qn("w:w"), str(int(w * 1440)))
        # shaded header row
        for cell in t.rows[0].cells:
            tcPr = cell._tc.get_or_add_tcPr()
            shd = OxmlElement("w:shd")
            shd.set(qn("w:val"), "clear")
            shd.set(qn("w:color"), "auto")
            shd.set(qn("w:fill"), "D9D9D9")
            va = tcPr.find(qn("w:vAlign"))
            if va is not None:
                va.addprevious(shd)
            else:
                tcPr.append(shd)
        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(6)
        sp.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        sp.paragraph_format.line_spacing = Pt(4)
        return t

    def figure(self, path, width, caption):
        self.fig_n += 1
        p = self.doc.add_paragraph()
        p.alignment = C
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(str(path), width=Inches(width))
        q = self.doc.add_paragraph()
        q.alignment = J
        q.paragraph_format.space_before = Pt(3)
        q.paragraph_format.space_after = Pt(6)
        self.run(q, f"Fig. {self.fig_n}.  ", 8)
        self.rich(q, caption, 8)
        return f"Fig. {self.fig_n}"

    def reference(self, n, text):
        p = self.doc.add_paragraph()
        p.alignment = L        # justified reference lines with long titles and URLs open very wide gaps
        f = p.paragraph_format
        f.left_indent = Inches(0.3)
        f.first_line_indent = Inches(-0.3)
        f.space_after = Pt(0)
        p.paragraph_format.tab_stops.add_tab_stop(Inches(0.3))
        self.run(p, f"[{n}]\t", 8)
        self.keep_spelling = True          # a cited title is a quotation: published spelling
        try:
            self.rich(p, text, 8)
        finally:
            self.keep_spelling = False
