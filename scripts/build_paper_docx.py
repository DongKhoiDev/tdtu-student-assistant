#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""
Build a publication-ready English journal manuscript (.docx and .pdf) from
docs/paper/manuscript_en.md.

Formatting conventions (PLOS ONE / IEEE Access review manuscript):
- A4 paper (21.0 x 29.7 cm), 2.54 cm margins on all sides
- Times New Roman 12 pt body, 1.5 line spacing, justified paragraphs
- Academic 3-line tables (top/header/bottom rules, no vertical gridlines,
  repeating header rows, cantSplit rows, smart proportional column widths)
- Native Word OMML equations converted via Pandoc with right-aligned equation numbers
- Native vector SVG embedding (<asvg:svgBlip>) with 600 DPI PNG fallback and
  <w:doNotCompressPictures/> so PDF zoom remains infinitely crisp
- Running header (suppressed on page 1) and centered page numbering
- IEEE hanging-indent References section
- Word COM print-quality PDF export (OptimizeFor=0, CreateBookmarks=1)

Run:
    python scripts/build_paper_docx.py
"""

import copy
import datetime
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import docx
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from lxml import etree
from PIL import Image

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_DIR = SCRIPT_DIR.parent
BASE_DIR = REPO_DIR.parent.parent  # D:\source\HK7\DATN

MANUSCRIPT_MD = REPO_DIR / "docs" / "paper" / "manuscript_en.md"
FIGURES_DIR = REPO_DIR / "docs" / "paper" / "figures"
PANDOC_EXE = BASE_DIR / "tools" / "pandoc.exe"

OUT_BASENAME = f"Paper_TDTU_RAG_v1_{datetime.date.today().isoformat()}"
OUTPUT_DOCX = BASE_DIR / "word" / f"{OUT_BASENAME}.docx"
OUTPUT_PDF = BASE_DIR / "word" / f"{OUT_BASENAME}.pdf"

USABLE_WIDTH_CM = 17.0  # A4 (21.0 cm) - 2 * 2.0 cm margins

# ---------------------------------------------------------------------------
# LaTeX math -> Word OMML via Pandoc
# ---------------------------------------------------------------------------
MATH_SPLIT = re.compile(r"(`[^`]+`)|(\$\$.+?\$\$)|(?<![\\$])(\$[^$\n]+?\$)")
_MATH_CACHE = {}


def normalize_display_math(raw_dollar_block: str):
    """Extract optional \\tag{N} from $$...$$ and return (clean_math, eq_num_or_None)."""
    inner = raw_dollar_block[2:-2].strip()
    m = re.search(r"\\tag\{([^}]+)\}\s*$", inner)
    eq_num = None
    if m:
        eq_num = m.group(1).strip()
        inner = inner[: m.start()].strip()
    return f"$${inner}$$", eq_num


def prepare_math(md_text: str):
    """Convert all unique inline and display LaTeX expressions in md_text into OMML elements."""
    snippets = []
    for m in MATH_SPLIT.finditer(md_text):
        s = m.group(2) or m.group(3)
        if not s:
            continue
        if m.group(2):
            s, _ = normalize_display_math(s)
        if s not in snippets:
            snippets.append(s)

    if not snippets:
        return
    if not PANDOC_EXE.exists():
        print(f"[WARNING] Pandoc not found at {PANDOC_EXE}; math will remain raw LaTeX.")
        return

    with tempfile.TemporaryDirectory() as tmp:
        md_path = Path(tmp) / "math.md"
        out_path = Path(tmp) / "math.docx"
        md_path.write_text("\n\n".join(snippets) + "\n", encoding="utf-8")
        subprocess.run(
            [str(PANDOC_EXE), str(md_path), "-f", "markdown", "-t", "docx", "-o", str(out_path)],
            check=True,
        )
        root = etree.fromstring(zipfile.ZipFile(out_path).read("word/document.xml"))

    paras = root.find(qn("w:body")).findall(qn("w:p"))
    if len(paras) != len(snippets):
        print(f"[WARNING] Pandoc returned {len(paras)} paragraphs for {len(snippets)} math snippets.")
        return

    m_ns = "http://schemas.openxmlformats.org/officeDocument/2006/math"
    for s, p in zip(snippets, paras):
        el = p.find(f"{{{m_ns}}}oMathPara")
        if el is None:
            el = p.find(f"{{{m_ns}}}oMath")
        if el is not None:
            _MATH_CACHE[s] = el
    print(f"Converted {len(_MATH_CACHE)}/{len(snippets)} LaTeX formulas into Word OMML equations.")


# ---------------------------------------------------------------------------
# XML / Typography Helpers
# ---------------------------------------------------------------------------
def set_run_font(run, font_name="Times New Roman", size_pt=12.0, bold=False, italic=False, color=None, superscript=False):
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color
    if superscript:
        run.font.superscript = True
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), font_name)


def set_paragraph_bottom_border(paragraph, color="888888", sz="6", space="4"):
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), sz)
    bottom.set(qn("w:space"), space)
    bottom.set(qn("w:color"), color)
    pBdr.append(bottom)
    pPr.append(pBdr)


def set_outline_level(paragraph, level: int):
    pPr = paragraph._p.get_or_add_pPr()
    lvl = pPr.find(qn("w:outlineLvl"))
    if lvl is None:
        lvl = OxmlElement("w:outlineLvl")
        pPr.append(lvl)
    lvl.set(qn("w:val"), str(level))


def add_page_number_field(paragraph, size_pt=10.5):
    run = paragraph.add_run()
    set_run_font(run, size_pt=size_pt, color=RGBColor(0x33, 0x33, 0x33))
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(fld_end)


def tokenize_inline(text: str):
    """Split text into code, bold_italic, bold, italic, and plain tokens."""
    pattern = re.compile(r"(`[^`]+`|\*\*\*[^*]+\*\*\*|\*\*[^*]+\*\*|\*[^*]+\*)")
    tokens = []
    last_end = 0
    for m in pattern.finditer(text):
        start, end = m.span()
        if start > last_end:
            tokens.append(("text", text[last_end:start]))
        matched = m.group(0)
        if matched.startswith("`") and matched.endswith("`"):
            tokens.append(("code", matched[1:-1]))
        elif matched.startswith("***") and matched.endswith("***"):
            tokens.append(("bold_italic", matched[3:-3]))
        elif matched.startswith("**") and matched.endswith("**"):
            tokens.append(("bold", matched[2:-2]))
        elif matched.startswith("*") and matched.endswith("*"):
            tokens.append(("italic", matched[1:-1]))
        last_end = end
    if last_end < len(text):
        tokens.append(("text", text[last_end:]))
    return tokens


def _add_plain_runs(paragraph, text, size_pt=12.0, is_bold=False, is_italic=False, color=None):
    # Unescape markdown escaped asterisks (\*) cleanly
    text = text.replace(r"\*", "*")
    for kind, val in tokenize_inline(text):
        if kind in ("bold", "italic", "bold_italic") and "`" in val:
            _add_plain_runs(
                paragraph,
                val,
                size_pt=size_pt,
                is_bold=is_bold or kind in ("bold", "bold_italic"),
                is_italic=is_italic or kind in ("italic", "bold_italic"),
                color=color,
            )
            continue
        r = paragraph.add_run(val)
        if kind == "code":
            set_run_font(
                r,
                font_name="Consolas",
                size_pt=max(size_pt - 1.5, 8.5),
                bold=is_bold,
                italic=is_italic,
                color=color,
            )
        else:
            set_run_font(
                r,
                font_name="Times New Roman",
                size_pt=size_pt,
                bold=is_bold or kind in ("bold", "bold_italic"),
                italic=is_italic or kind in ("italic", "bold_italic"),
                color=color,
            )


def _bold_omml_element(omml):
    """Apply bold formatting to math runs inside an OMML element."""
    m_ns = "http://schemas.openxmlformats.org/officeDocument/2006/math"
    w_ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    for mr in omml.findall(f".//{{{m_ns}}}r"):
        rPr_m = mr.find(f"{{{m_ns}}}rPr")
        if rPr_m is None:
            rPr_m = etree.Element(f"{{{m_ns}}}rPr")
            mr.insert(0, rPr_m)
        sty = rPr_m.find(f"{{{m_ns}}}sty")
        if sty is None:
            sty = etree.SubElement(rPr_m, f"{{{m_ns}}}sty")
        sty.set(f"{{{m_ns}}}val", "b")
        w_rPr = mr.find(f"{{{w_ns}}}rPr")
        if w_rPr is None:
            w_rPr = etree.SubElement(mr, f"{{{w_ns}}}rPr")
        if w_rPr.find(f"{{{w_ns}}}b") is None:
            etree.SubElement(w_rPr, f"{{{w_ns}}}b")


def add_formatted_runs(paragraph, text, size_pt=12.0, is_bold=False, is_italic=False, color=None):
    """Insert inline formatted text and Word OMML equations, supporting bold wrapping around math."""
    s_strip = text.strip()
    if s_strip.startswith("**") and s_strip.endswith("**") and s_strip.count("**") == 2 and len(s_strip) > 4:
        text = s_strip[2:-2]
        is_bold = True

    pos = 0
    for m in MATH_SPLIT.finditer(text):
        s = m.group(2) or m.group(3)
        if not s:
            continue
        lookup = normalize_display_math(s)[0] if m.group(2) else s
        if lookup not in _MATH_CACHE:
            continue
        if m.start() > pos:
            _add_plain_runs(paragraph, text[pos : m.start()], size_pt, is_bold, is_italic, color)
        omml = copy.deepcopy(_MATH_CACHE[lookup])
        if is_bold:
            _bold_omml_element(omml)
        paragraph._p.append(omml)
        pos = m.end()
    if pos < len(text):
        _add_plain_runs(paragraph, text[pos:], size_pt, is_bold, is_italic, color)


def add_display_equation(doc, raw_line: str):
    """Render a centered display OMML equation with flush-right equation number in a borderless 3-col layout."""
    clean_math, eq_num = normalize_display_math(raw_line.strip())
    tbl = doc.add_table(rows=1, cols=3)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False

    # Clear all borders
    tblPr = tbl._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "none")
        el.set(qn("w:sz"), "0")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "auto")
        borders.append(el)
    tblPr.append(borders)

    trPr = tbl.rows[0]._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))

    widths = [Cm(1.40), Cm(USABLE_WIDTH_CM - 2.80), Cm(1.40)]
    for idx, w in enumerate(widths):
        cell = tbl.cell(0, idx)
        cell.width = w
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        tcPr = cell._tc.get_or_add_tcPr()
        tcW = tcPr.find(qn("w:tcW"))
        if tcW is None:
            tcW = OxmlElement("w:tcW")
            tcPr.append(tcW)
        tcW.set(qn("w:w"), str(int(w.cm * 566.93)))
        tcW.set(qn("w:type"), "dxa")

    # Center cell: OMML equation
    p_mid = tbl.cell(0, 1).paragraphs[0]
    p_mid.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_mid.paragraph_format.space_before = Pt(4)
    p_mid.paragraph_format.space_after = Pt(4)
    p_mid.paragraph_format.line_spacing = 1.0
    if clean_math in _MATH_CACHE:
        p_mid._p.append(copy.deepcopy(_MATH_CACHE[clean_math]))
    else:
        r = p_mid.add_run(clean_math)
        set_run_font(r, size_pt=12.0)

    # Right cell: (1)
    p_right = tbl.cell(0, 2).paragraphs[0]
    p_right.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_right.paragraph_format.space_before = Pt(4)
    p_right.paragraph_format.space_after = Pt(4)
    p_right.paragraph_format.line_spacing = 1.0
    if eq_num:
        r_num = p_right.add_run(f"({eq_num})")
        set_run_font(r_num, size_pt=12.0)


# ---------------------------------------------------------------------------
# Academic 3-line (Booktabs) Tables
# ---------------------------------------------------------------------------
def parse_markdown_table(lines):
    rows = []
    for l in lines:
        s = l.strip()
        if not s.startswith("|") or not s.endswith("|"):
            continue
        cells = [c.strip() for c in s.split("|")[1:-1]]
        if all(re.match(r"^:?-+:?$", c) for c in cells):
            continue
        rows.append(cells)
    return rows


def set_cell_margins(cell, top=55, bottom=55, left=80, right=80):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_cell_shading(cell, fill_hex: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill_hex)
    tcPr.append(shd)


def set_cell_borders(cell, top=None, bottom=None):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = tcPr.find(qn("w:tcBorders"))
    if tcBorders is None:
        tcBorders = OxmlElement("w:tcBorders")
        tcPr.append(tcBorders)
    for edge in ("left", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "none")
        tcBorders.append(el)
    if top is not None:
        el = OxmlElement("w:top")
        el.set(qn("w:val"), top[0])
        el.set(qn("w:sz"), top[1])
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), top[2])
        tcBorders.append(el)
    if bottom is not None:
        el = OxmlElement("w:bottom")
        el.set(qn("w:val"), bottom[0])
        el.set(qn("w:sz"), bottom[1])
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), bottom[2])
        tcBorders.append(el)


def is_numeric_column(rows, col_idx):
    """Heuristic: return True if most body cells in col_idx are compact numbers/metrics."""
    body = [r[col_idx] for r in rows[1:] if col_idx < len(r)]
    if not body:
        return False
    num_pat = re.compile(r"^[\*\s`]*([+\-−±]?\d|—|\d+/\d+|\d+\.\d+|N/A)")
    hits = sum(1 for val in body if num_pat.match(val.strip()) and len(re.sub(r"[*`$]", "", val)) <= 24)
    return hits / len(body) >= 0.75


def compute_column_widths(rows, total_cm=USABLE_WIDTH_CM, font_pt=9.5):
    """Compute proportional column widths with longest-token floors to prevent awkward mid-word wraps."""
    ncols = len(rows[0])
    raw_weights = []
    min_floors = []
    # Approximate width per character in cm for Times New Roman at font_pt
    char_cm = 0.0185 * font_pt
    for c in range(ncols):
        lens = []
        max_tok = 4
        for r_idx, r in enumerate(rows):
            val = r[c] if c < len(r) else ""
            clean = re.sub(r"\$[^$]+\$", "0.000", val)
            clean = re.sub(r"[*`]", "", clean)
            lens.append(len(clean) * (1.05 if r_idx == 0 else 1.0))
            for tok in re.split(r"[\s/]+", clean):
                # Allow natural break at hyphens only for very long words (> 14 chars)
                t_len = len(tok)
                if t_len > 14 and "-" in tok:
                    t_len = max(len(part) + 1 for part in tok.split("-"))
                if t_len > max_tok:
                    max_tok = t_len
        mx = max(lens) if lens else 8
        avg = sum(lens) / len(lens) if lens else 8
        eff = 0.45 * mx + 0.55 * avg
        raw_weights.append(max(eff, 5.0) ** 0.72)
        min_floors.append(min(max_tok * char_cm + 0.36, total_cm / ncols * 1.45))

    # Start from floors if feasible, then distribute remaining width proportionally
    if sum(min_floors) < total_cm * 0.92:
        rem = total_cm - sum(min_floors)
        s = sum(raw_weights)
        widths = [fl + rem * (w / s) for fl, w in zip(min_floors, raw_weights)]
    else:
        s = sum(raw_weights)
        widths = [total_cm * w / s for w in raw_weights]
        scale = total_cm / sum(widths)
        widths = [w * scale for w in widths]
    return widths


def add_academic_table(doc, rows, tight_after=False):
    """Insert a 3-line publication-grade table (Booktabs style)."""
    ncols = len(rows[0])
    nrows = len(rows)
    tbl = doc.add_table(rows=nrows, cols=ncols)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False

    # Set table-level borders: top 1.5pt, bottom 1.5pt, light inner horizontal rule, no vertical rules
    tblPr = tbl._tbl.tblPr
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(int(USABLE_WIDTH_CM * 566.93)))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)

    tblLayout = OxmlElement("w:tblLayout")
    tblLayout.set(qn("w:type"), "fixed")
    tblPr.append(tblLayout)

    borders = OxmlElement("w:tblBorders")
    border_specs = {
        "top": ("single", "12", "111111"),
        "bottom": ("single", "12", "111111"),
        "left": ("none", "0", "auto"),
        "right": ("none", "0", "auto"),
        "insideV": ("none", "0", "auto"),
        "insideH": ("single", "4", "E0E4EA"),
    }
    for edge, (val, sz, color) in border_specs.items():
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), val)
        el.set(qn("w:sz"), sz)
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tblPr.append(borders)

    # Compact font size for wide 8+ column tables so numbers never wrap awkwardly
    font_pt = 8.5 if ncols >= 10 else (9.0 if ncols >= 7 else (9.5 if ncols >= 6 else 10.0))
    pad_lr = 40 if ncols >= 8 else 65
    col_widths = compute_column_widths(rows, USABLE_WIDTH_CM, font_pt=font_pt)
    numeric_cols = [is_numeric_column(rows, c) for c in range(ncols)]

    # Set tblGrid column widths explicitly
    tblGrid = tbl._tbl.tblGrid
    if tblGrid is not None:
        tblGrid.clear()
        for w in col_widths:
            gc = OxmlElement("w:gridCol")
            gc.set(qn("w:w"), str(int(w * 566.93)))
            tblGrid.append(gc)

    for r_idx, row_cells in enumerate(rows):
        row = tbl.rows[r_idx]
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        if r_idx == 0:
            trPr.append(OxmlElement("w:tblHeader"))

        for c_idx in range(ncols):
            cell_text = row_cells[c_idx] if c_idx < len(row_cells) else ""
            cell = row.cells[c_idx]
            w_cm = col_widths[c_idx]
            cell.width = Cm(w_cm)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

            tcPr = cell._tc.get_or_add_tcPr()
            tcW = tcPr.find(qn("w:tcW"))
            if tcW is None:
                tcW = OxmlElement("w:tcW")
                tcPr.append(tcW)
            tcW.set(qn("w:w"), str(int(w_cm * 566.93)))
            tcW.set(qn("w:type"), "dxa")

            set_cell_margins(cell, top=48, bottom=48, left=pad_lr, right=pad_lr)

            if r_idx == 0:
                set_cell_shading(cell, "F2F5F9")
                set_cell_borders(cell, top=("single", "12", "111111"), bottom=("single", "8", "111111"))
            elif r_idx == nrows - 1:
                set_cell_borders(cell, bottom=("single", "12", "111111"))

            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.12
            p.paragraph_format.first_line_indent = Pt(0)
            # Keep compact tables (<= 7 total rows) unbroken on a single page
            if nrows <= 7 and r_idx < nrows - 1:
                p.paragraph_format.keep_with_next = True
            if r_idx == 0:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if numeric_cols[c_idx] else WD_ALIGN_PARAGRAPH.LEFT
                add_formatted_runs(p, cell_text, size_pt=font_pt, is_bold=True)
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if numeric_cols[c_idx] else WD_ALIGN_PARAGRAPH.LEFT
                add_formatted_runs(p, cell_text, size_pt=font_pt, is_bold=False)

    p_spacer = doc.add_paragraph()
    p_spacer.paragraph_format.space_before = Pt(0)
    p_spacer.paragraph_format.space_after = Pt(2 if tight_after else 8)
    p_spacer.paragraph_format.line_spacing = 1.0
    p_spacer._p.get_or_add_pPr().append(OxmlElement("w:suppressLineNumbers"))


# ---------------------------------------------------------------------------
# Vector SVG Embedding (<asvg:svgBlip>)
# ---------------------------------------------------------------------------
def add_vector_figure(doc, img_filename: str, caption_md: str):
    img_path = FIGURES_DIR / os.path.basename(img_filename)
    if not img_path.exists():
        raise FileNotFoundError(f"Figure image not found: {img_path}")

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(8)
    p_img.paragraph_format.space_after = Pt(4)
    p_img.paragraph_format.line_spacing = 1.0
    p_img.paragraph_format.keep_with_next = True
    p_img._p.get_or_add_pPr().append(OxmlElement("w:suppressLineNumbers"))

    with Image.open(img_path) as im:
        w_px, h_px = im.size

    target_w = 16.4
    max_h = 20.4
    if target_w * h_px / w_px > max_h:
        inline_shape = p_img.add_run().add_picture(str(img_path), height=Cm(max_h))
    else:
        inline_shape = p_img.add_run().add_picture(str(img_path), width=Cm(target_w))

    svg_path = img_path.with_suffix(".svg")
    if svg_path.exists():
        svg_bytes = svg_path.read_bytes()
        existing_svgs = [
            str(part.partname)
            for part in doc.part.package.iter_parts()
            if str(part.partname).startswith("/word/media/paper_vec_")
        ]
        svg_partname = PackURI(f"/word/media/paper_vec_{len(existing_svgs) + 1}.svg")
        svg_part = Part(svg_partname, "image/svg+xml", svg_bytes, doc.part.package)
        rId_svg = doc.part.relate_to(
            svg_part,
            "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image",
        )
        a_ns = "http://schemas.openxmlformats.org/drawingml/2006/main"
        r_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
        asvg_ns = "http://schemas.microsoft.com/office/drawing/2016/SVG/main"
        blip = inline_shape._inline.find(f".//{{{a_ns}}}blip")
        if blip is not None:
            ext_lst = blip.find(f"{{{a_ns}}}extLst")
            if ext_lst is None:
                ext_lst = etree.SubElement(blip, f"{{{a_ns}}}extLst")
            ext = etree.SubElement(ext_lst, f"{{{a_ns}}}ext")
            ext.set("uri", "{96DAC541-7B7A-43D3-8B79-37D633B846F1}")
            svg_blip = etree.SubElement(ext, f"{{{asvg_ns}}}svgBlip", nsmap={"asvg": asvg_ns})
            svg_blip.set(f"{{{r_ns}}}embed", rId_svg)

    # Caption
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_cap.paragraph_format.space_before = Pt(2)
    p_cap.paragraph_format.space_after = Pt(10)
    p_cap.paragraph_format.line_spacing = 1.15
    # Convert *Figure X.* into bold "Figure X." + regular description
    m_cap = re.match(r"^\*(Figure\s+\d+\.)\*\s*(.*)$", caption_md.strip())
    if m_cap:
        r_lbl = p_cap.add_run(m_cap.group(1) + " ")
        set_run_font(r_lbl, size_pt=10.5, bold=True)
        add_formatted_runs(p_cap, m_cap.group(2), size_pt=10.5)
    else:
        add_formatted_runs(p_cap, caption_md.strip(), size_pt=10.5)


# ---------------------------------------------------------------------------
# Main Document Builder
# ---------------------------------------------------------------------------
def configure_document():
    doc = docx.Document()

    # Disable automatic image compression in settings.xml
    settings_el = doc.settings.element
    if settings_el.find(qn("w:doNotCompressPictures")) is None:
        settings_el.append(OxmlElement("w:doNotCompressPictures"))

    # A4 paper, 2.0 cm margins (standard academic journal review manuscript)
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(1.85)
    sec.bottom_margin = Cm(1.85)
    sec.left_margin = Cm(2.0)
    sec.right_margin = Cm(2.0)
    sec.header_distance = Cm(0.95)
    sec.footer_distance = Cm(0.95)
    sec.different_first_page_header_footer = True

    # Enable continuous left-margin line numbers for peer review (OOXML w:start is 0-based -> 0 displays as line 1)
    sectPr = sec._sectPr
    ln_num = sectPr.find(qn("w:lnNumType"))
    if ln_num is None:
        ln_num = OxmlElement("w:lnNumType")
        sectPr.append(ln_num)
    ln_num.set(qn("w:countBy"), "1")
    ln_num.set(qn("w:start"), "0")
    ln_num.set(qn("w:distance"), "360")  # ~0.63 cm from left text margin
    ln_num.set(qn("w:restart"), "continuous")

    # Default Normal style (strictly Times New Roman 12 pt)
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
    rPr = normal._element.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), "Times New Roman")
    normal.paragraph_format.line_spacing = 1.13
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(4.0)

    # Running header (pages 2+)
    hdr_p = sec.header.paragraphs[0]
    hdr_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hdr_p.paragraph_format.space_before = Pt(0)
    hdr_p.paragraph_format.space_after = Pt(2)
    hdr_p.paragraph_format.line_spacing = 1.0
    r_hdr = hdr_p.add_run("Neuro-Symbolic Corrective RAG and RAFT for Vietnamese Regulatory QA")
    set_run_font(r_hdr, size_pt=9.5, italic=True, color=RGBColor(0x55, 0x55, 0x55))
    set_paragraph_bottom_border(hdr_p, color="CCCCCC", sz="4", space="2")

    # Footers (Page 1 and Pages 2+)
    for ftr in (sec.first_page_footer, sec.footer):
        fp = ftr.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fp.paragraph_format.space_before = Pt(0)
        fp.paragraph_format.space_after = Pt(0)
        fp.paragraph_format.line_spacing = 1.0
        add_page_number_field(fp, size_pt=10.5)

    return doc


def add_author_block(doc, author_line: str, affil_line: str, corr_line: str):
    # Authors with proper superscripts
    p_auth = doc.add_paragraph()
    p_auth.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_auth.paragraph_format.space_before = Pt(4)
    p_auth.paragraph_format.space_after = Pt(4)
    p_auth.paragraph_format.line_spacing = 1.2

    clean_auth = author_line.replace("**", "").replace(r"\*", "*")
    parts = re.split(r"(¹\*|¹|\*)", clean_auth)
    for part in parts:
        if not part:
            continue
        if part in ("¹", "¹*", "*"):
            r = p_auth.add_run(part.replace("¹", "1"))
            set_run_font(r, size_pt=11.5, bold=True, superscript=True)
        else:
            r = p_auth.add_run(part)
            set_run_font(r, size_pt=12.0, bold=True)

    # Affiliation
    p_aff = doc.add_paragraph()
    p_aff.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_aff.paragraph_format.space_before = Pt(0)
    p_aff.paragraph_format.space_after = Pt(2)
    p_aff.paragraph_format.line_spacing = 1.2
    aff_text = affil_line.lstrip("¹ ").strip()
    r_sup = p_aff.add_run("1")
    set_run_font(r_sup, size_pt=10.5, italic=True, superscript=True)
    r_aff = p_aff.add_run(" " + aff_text)
    set_run_font(r_aff, size_pt=10.5, italic=True)

    # Corresponding author
    p_corr = doc.add_paragraph()
    p_corr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_corr.paragraph_format.space_before = Pt(0)
    p_corr.paragraph_format.space_after = Pt(10)
    p_corr.paragraph_format.line_spacing = 1.2
    corr_text = corr_line.replace(r"\*", "*").lstrip("* ").strip()
    r_csup = p_corr.add_run("*")
    set_run_font(r_csup, size_pt=10.5, italic=True, superscript=True)
    r_corr = p_corr.add_run(" " + corr_text)
    set_run_font(r_corr, size_pt=10.5, italic=True)
    set_paragraph_bottom_border(p_corr, color="888888", sz="6", space="6")


def build_paper_docx():
    print(f"[1/3] Reading manuscript: {MANUSCRIPT_MD}")
    md_text = MANUSCRIPT_MD.read_text(encoding="utf-8")
    prepare_math(md_text)

    doc = configure_document()
    lines = md_text.splitlines()
    n_lines = len(lines)

    # Parse front matter (Title, Authors, Affiliation, Corresponding author)
    title = ""
    authors = ""
    affil = ""
    corr = ""
    i = 0
    while i < n_lines:
        s = lines[i].strip()
        if s.startswith("# ") and not title:
            title = s[2:].strip()
        elif not authors and s.startswith("**"):
            authors = s
        elif not affil and s.startswith("¹"):
            affil = s
        elif not corr and (s.startswith(r"\*") or s.startswith("* Corresponding")):
            corr = s
        elif s == "---":
            i += 1
            break
        i += 1

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(8)
    p_title.paragraph_format.line_spacing = 1.18
    r_title = p_title.add_run(title)
    set_run_font(r_title, size_pt=15.5, bold=True)

    add_author_block(doc, authors, affil, corr)

    in_references = False
    in_abstract = False

    print("[2/3] Assembling structured sections, 3-line tables, OMML equations, and vector figures...")
    while i < n_lines:
        s = lines[i].strip()
        if not s:
            i += 1
            continue

        # Horizontal rules (subtle separator after Keywords only)
        if s == "---":
            if in_abstract:
                in_abstract = False
            i += 1
            continue

        # Level-2 heading (## ...)
        if s.startswith("## "):
            heading_txt = s[3:].strip()
            in_abstract = (heading_txt.lower() == "abstract")
            in_references = (heading_txt.lower() == "references")

            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(12 if not in_abstract else 6)
            p.paragraph_format.space_after = Pt(5)
            p.paragraph_format.line_spacing = 1.2
            p.paragraph_format.keep_with_next = True
            set_outline_level(p, 0)
            r = p.add_run(heading_txt)
            set_run_font(r, size_pt=13.0 if not in_abstract else 12.0, bold=True)
            i += 1
            continue

        # Level-3 heading (### ...)
        if s.startswith("### "):
            heading_txt = s[4:].strip()
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.2
            p.paragraph_format.keep_with_next = True
            set_outline_level(p, 1)
            r = p.add_run(heading_txt)
            set_run_font(r, size_pt=12.0, bold=True)
            i += 1
            continue

        # Keywords line
        if s.startswith("**Keywords:**"):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(10)
            p.paragraph_format.line_spacing = 1.35
            add_formatted_runs(p, s, size_pt=11.5)
            set_paragraph_bottom_border(p, color="CCCCCC", sz="4", space="6")
            i += 1
            continue

        # References entries ([1] ...)
        if in_references and re.match(r"^\[\d+\]\s+", s):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.left_indent = Cm(0.75)
            p.paragraph_format.first_line_indent = Cm(-0.75)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(1.8)
            p.paragraph_format.line_spacing = 1.08
            add_formatted_runs(p, s, size_pt=9.5)
            i += 1
            continue

        # Table caption (**Table X.** ...)
        m_tcap = re.match(r"^\*\*(Table\s+\d+\.)\*\*\s*(.*)$", s)
        if m_tcap:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.keep_with_next = True
            r_lbl = p.add_run(m_tcap.group(1) + " ")
            set_run_font(r_lbl, size_pt=10.5, bold=True)
            add_formatted_runs(p, m_tcap.group(2), size_pt=10.5)
            i += 1
            continue

        # Markdown table
        if s.startswith("|") and s.endswith("|"):
            tbl_lines = []
            while i < n_lines and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
                tbl_lines.append(lines[i])
                i += 1
            rows = parse_markdown_table(tbl_lines)
            # Check if another stacked sub-table immediately follows (e.g., Table 9 Panel (a) + Panel (b))
            k = i
            while k < n_lines and not lines[k].strip():
                k += 1
            next_is_table = (k < n_lines and lines[k].strip().startswith("|") and lines[k].strip().endswith("|"))
            if rows:
                add_academic_table(doc, rows, tight_after=next_is_table)
            continue

        # Table footnote (*Note on Table ...* or *Note:*)
        if s.startswith("*Note on Table ") or s.startswith("*Note:*"):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(7)
            p.paragraph_format.line_spacing = 1.12
            add_formatted_runs(p, s, size_pt=9.5)
            i += 1
            continue

        # Figure (![Figure X](filename.png)) + caption on next line
        m_img = re.match(r"^!\[(.*?)\]\((.*?)\)$", s)
        if m_img:
            img_file = m_img.group(2).strip()
            cap_md = m_img.group(1).strip()
            i += 1
            while i < n_lines and not lines[i].strip():
                i += 1
            if i < n_lines and lines[i].strip().startswith("*Figure "):
                cap_md = lines[i].strip()
                i += 1
            add_vector_figure(doc, img_file, cap_md)
            continue

        # Display equation ($$...$$)
        if s.startswith("$$") and s.endswith("$$"):
            add_display_equation(doc, s)
            i += 1
            continue

        # Numbered list item (1. ...)
        m_num = re.match(r"^(\d+\.)\s+(.*)$", s)
        if m_num:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.left_indent = Cm(0.70)
            p.paragraph_format.first_line_indent = Cm(-0.55)
            p.paragraph_format.tab_stops.add_tab_stop(Cm(0.70))
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.15
            r_idx = p.add_run(m_num.group(1) + "\t")
            set_run_font(r_idx, size_pt=12.0)
            add_formatted_runs(p, m_num.group(2), size_pt=12.0)
            i += 1
            continue

        # Bullet list item (- ...)
        if s.startswith("- "):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.left_indent = Cm(0.65)
            p.paragraph_format.first_line_indent = Cm(-0.45)
            p.paragraph_format.tab_stops.add_tab_stop(Cm(0.65))
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.15
            r_bul = p.add_run("•\t")
            set_run_font(r_bul, size_pt=12.0)
            add_formatted_runs(p, s[2:].strip(), size_pt=12.0)
            i += 1
            continue

        # Standard body paragraph
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4.0)
        p.paragraph_format.line_spacing = 1.13
        add_formatted_runs(p, s, size_pt=12.0)
        i += 1

    OUTPUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUTPUT_DOCX))
    print(f"Saved Word manuscript: {OUTPUT_DOCX}")


def export_pdf_via_word():
    print("[3/3] Updating fields and exporting print-quality PDF via Microsoft Word COM...")
    ps_script = f"""
$ErrorActionPreference = 'Stop'
$docxPath = "{OUTPUT_DOCX}"
$pdfPath = "{OUTPUT_PDF}"

Stop-Process -Name WINWORD -Force -ErrorAction SilentlyContinue
Start-Sleep -Milliseconds 600

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0

try {{
    $doc = $word.Documents.Open($docxPath, $false, $false)
    $doc.Fields.Update() | Out-Null
    $doc.Save()
    # 17 = wdExportFormatPDF, 0 = wdExportOptimizeForPrint, 1 = CreateHeadingBookmarks
    $doc.ExportAsFixedFormat($pdfPath, 17, $false, 0, 0, 1, 1, 0, $true, $true, 1, $true, $true, $false)
    Write-Host "PDF exported successfully: $pdfPath"
}}
finally {{
    if ($doc) {{ $doc.Close([ref]$false) }}
    $word.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
    [System.GC]::Collect()
    [System.GC]::WaitForPendingFinalizers()
}}
"""
    with tempfile.NamedTemporaryFile("w", suffix=".ps1", delete=False, encoding="utf-8") as f:
        f.write(ps_script)
        temp_ps1 = f.name

    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", temp_ps1],
            capture_output=True,
            text=True,
            check=True,
        )
        print(res.stdout.strip())
    finally:
        if os.path.exists(temp_ps1):
            os.remove(temp_ps1)


def main():
    build_paper_docx()
    export_pdf_via_word()
    print("DONE!")


if __name__ == "__main__":
    main()
