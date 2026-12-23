#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Build a journal-ready English paper draft (.docx + .pdf) at Times New Roman 12 pt.

Outputs:
  D:/source/HK7/DATN/word/Paper_TDTU_RAG_RAFT_2026.docx
  D:/source/HK7/DATN/word/Paper_TDTU_RAG_RAFT_2026.pdf
"""

import os
import re
import subprocess
import docx
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(SCRIPT_DIR)
PAPER_MD = os.path.join(REPO_DIR, "docs", "paper", "paper_en.md")
OUT_DIR = r"D:\source\HK7\DATN\word"
OUT_DOCX = os.path.join(OUT_DIR, "Paper_TDTU_RAG_RAFT_2026.docx")
OUT_PDF = os.path.join(OUT_DIR, "Paper_TDTU_RAG_RAFT_2026.pdf")


def set_run_font(run, name="Times New Roman", size=12, bold=False, italic=False, color=None):
    run.font.name = name
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), name)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = RGBColor(*color)


def add_inline(p, text, size=12):
    # Support **bold**, *italic*, `code`
    pattern = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)")
    pos = 0
    for m in pattern.finditer(text):
        if m.start() > pos:
            r = p.add_run(text[pos:m.start()])
            set_run_font(r, size=size)
        tok = m.group(0)
        if tok.startswith("**"):
            r = p.add_run(tok[2:-2])
            set_run_font(r, size=size, bold=True)
        elif tok.startswith("*"):
            r = p.add_run(tok[1:-1])
            set_run_font(r, size=size, italic=True)
        elif tok.startswith("`"):
            r = p.add_run(tok[1:-1])
            set_run_font(r, name="Consolas", size=size - 1.5, color=(40, 40, 40))
        pos = m.end()
    if pos < len(text):
        r = p.add_run(text[pos:])
        set_run_font(r, size=size)


def set_cell_shading(cell, fill="EBF1F5"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def set_table_borders(tbl):
    tblPr = tbl._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "bottom", "insideH"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "6" if edge in ("top", "bottom") else "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "333333" if edge in ("top", "bottom") else "CCCCCC")
        borders.append(el)
    for edge in ("left", "right", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "none")
        borders.append(el)
    tblPr.append(borders)


def embed_svg(doc, inline_shape, svg_path):
    if not os.path.exists(svg_path):
        return
    from docx.opc.part import Part
    from docx.opc.packuri import PackURI
    from lxml import etree as _etree

    svg_bytes = open(svg_path, "rb").read()
    existing = [
        str(p.partname) for p in doc.part.package.iter_parts()
        if str(p.partname).startswith("/word/media/paper_vec_")
    ]
    svg_partname = PackURI(f"/word/media/paper_vec_{len(existing) + 1}.svg")
    svg_part = Part(svg_partname, "image/svg+xml", svg_bytes, doc.part.package)
    rId = doc.part.relate_to(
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
            ext_lst = _etree.SubElement(blip, f"{{{a_ns}}}extLst")
        ext = _etree.SubElement(ext_lst, f"{{{a_ns}}}ext")
        ext.set("uri", "{96DAC541-7B7A-43D3-8B79-37D633B846F1}")
        svg_blip = _etree.SubElement(ext, f"{{{asvg_ns}}}svgBlip", nsmap={"asvg": asvg_ns})
        svg_blip.set(f"{{{r_ns}}}embed", rId)


def add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    set_run_font(r, size=10.5, color=(90, 90, 90))
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    r._r.extend([fld_begin, instr, fld_sep, fld_end])


def build():
    os.makedirs(OUT_DIR, exist_ok=True)
    doc = docx.Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.5)
    sec.bottom_margin = Cm(2.5)
    sec.left_margin = Cm(2.5)
    sec.right_margin = Cm(2.5)
    add_page_number_footer(sec)

    lines = open(PAPER_MD, encoding="utf-8").read().splitlines()
    i = 0
    n = len(lines)
    in_refs = False
    first_title_done = False

    while i < n:
        raw = lines[i]
        s = raw.strip()
        if not s or s == "---":
            i += 1
            continue

        # Display formula (simple centered italic)
        if s.startswith("$$") and s.endswith("$$"):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            r = p.add_run("RRF(d) = w_dense / (k + rank_dense(d)) + w_sparse / (k + rank_sparse(d))")
            set_run_font(r, size=12, italic=True)
            i += 1
            continue

        # Title
        if s.startswith("# ") and not first_title_done:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(12)
            p.paragraph_format.line_spacing = 1.2
            r = p.add_run(s[2:].strip())
            set_run_font(r, size=17, bold=True)
            first_title_done = True
            i += 1
            continue

        # Section headings
        if s.startswith("## "):
            title = s[3:].strip()
            in_refs = title.lower() == "references"
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(title)
            set_run_font(r, size=13.5, bold=True, color=(20, 40, 70))
            i += 1
            continue

        if s.startswith("### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(s[4:].strip())
            set_run_font(r, size=12, bold=True, italic=True)
            i += 1
            continue

        # Image
        m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", s)
        if m_img:
            rel = m_img.group(2)
            full_path = os.path.normpath(os.path.join(os.path.dirname(PAPER_MD), rel))
            if os.path.exists(full_path):
                p_img = doc.add_paragraph()
                p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_img.paragraph_format.space_before = Pt(8)
                p_img.paragraph_format.space_after = Pt(3)
                p_img.paragraph_format.keep_with_next = True
                from PIL import Image as _PILImage
                with _PILImage.open(full_path) as im:
                    w, h = im.size
                if 15.2 * h / w > 18.5:
                    shape = p_img.add_run().add_picture(full_path, height=Cm(18.5))
                else:
                    shape = p_img.add_run().add_picture(full_path, width=Cm(15.2))
                embed_svg(doc, shape, os.path.splitext(full_path)[0] + ".svg")
            i += 1
            continue

        # Table
        if s.startswith("|") and s.endswith("|"):
            tbl_lines = []
            while i < n and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
                tbl_lines.append(lines[i].strip())
                i += 1
            if len(tbl_lines) >= 2:
                rows = []
                for idx_r, tl in enumerate(tbl_lines):
                    if idx_r == 1 and re.match(r"^\|[\s:\-|]+\|$", tl):
                        continue
                    cells = [c.strip() for c in tl.strip("|").split("|")]
                    rows.append(cells)
                if rows:
                    ncols = len(rows[0])
                    tbl = doc.add_table(rows=len(rows), cols=ncols)
                    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
                    set_table_borders(tbl)
                    for ri, rdata in enumerate(rows):
                        for ci, ctext in enumerate(rdata):
                            cell = tbl.cell(ri, ci)
                            p = cell.paragraphs[0]
                            p.paragraph_format.space_before = Pt(3)
                            p.paragraph_format.space_after = Pt(3)
                            p.paragraph_format.line_spacing = 1.15
                            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if ci <= 1 else WD_ALIGN_PARAGRAPH.CENTER
                            if ri == 0:
                                set_cell_shading(cell, "EBF1F5")
                                r = p.add_run(ctext.replace("**", "").replace("`", ""))
                                set_run_font(r, size=10.5, bold=True)
                            else:
                                add_inline(p, ctext, size=10.5)
                    sp = doc.add_paragraph()
                    sp.paragraph_format.space_after = Pt(4)
            continue

        # Bullets / numbered items
        m_b = re.match(r"^([-*]|\d+\.)\s+(.*)$", s)
        if m_b and not in_refs:
            marker, body = m_b.groups()
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.left_indent = Cm(0.8)
            p.paragraph_format.first_line_indent = Cm(-0.45)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.35
            rm = p.add_run(("• " if marker in ("-", "*") else f"{marker} "))
            set_run_font(rm, size=12)
            add_inline(p, body, size=12)
            i += 1
            continue

        # References
        if in_refs and re.match(r"^\[\d+\]\s", s):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.left_indent = Cm(1.0)
            p.paragraph_format.first_line_indent = Cm(-1.0)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.25
            add_inline(p, s, size=11)
            i += 1
            continue

        # Figure / Table caption
        if re.match(r"^(\*Figure\s+\d+|\*\*Table\s+\d+)", s):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if s.startswith("*Figure") else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(2 if s.startswith("*Figure") else 8)
            p.paragraph_format.space_after = Pt(6 if s.startswith("*Figure") else 3)
            if s.startswith("**Table"):
                p.paragraph_format.keep_with_next = True
            p.paragraph_format.line_spacing = 1.2
            add_inline(p, s, size=11)
            i += 1
            continue

        # Header metadata (authors / affiliation)
        if not in_refs and i < 12:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.25
            add_inline(p, s, size=11.5)
            i += 1
            continue

        # Regular body paragraph (Times New Roman 12 pt, 1.5 line spacing)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.45
        add_inline(p, s, size=12)
        i += 1

    doc.save(OUT_DOCX)
    print("Saved DOCX:", OUT_DOCX)

    # Export PDF via Word COM
    ps = f"""
$ErrorActionPreference = 'Stop'
$w = New-Object -ComObject Word.Application
$w.Visible = $false
$w.DisplayAlerts = 0
try {{
    $d = $w.Documents.Open('{OUT_DOCX}')
    $d.ExportAsFixedFormat('{OUT_PDF}', 17, $false, 0)
    $d.Close($false)
}} finally {{
    $w.Quit()
}}
Write-Host 'PDF_EXPORT_OK'
"""
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
    print("Saved PDF:", OUT_PDF)


if __name__ == "__main__":
    build()
