#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""
Script tạo file Word luận văn từ các file Markdown theo mẫu định dạng của Đại học Tôn Đức Thắng (TDTU).
- Không dùng Pandoc, sử dụng python-docx và Microsoft Word COM automation.
- Giữ nguyên cấu trúc bìa, logo, font, lề, header/footer từ template gốc.
- Tự động cập nhật Mục lục (TOC), Danh mục hình vẽ (TOC \c "Hình"), Danh mục bảng biểu (TOC \c "Bảng") và xuất PDF.
"""

import os
import sys
import re
import subprocess
import tempfile
import docx
from docx.shared import Pt, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

# Đường dẫn thư mục
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(SCRIPT_DIR)
BASE_DIR = os.path.dirname(os.path.dirname(REPO_DIR))

DOCS_DIR = os.path.join(REPO_DIR, "docs")
LUAN_VAN_DIR = os.path.join(DOCS_DIR, "luan_van")
TEMPLATE_PATH = os.path.join(DOCS_DIR, "ĐỒ ÁN TỐT NGHIỆP FILE CHÍNH.docx")
# Tên file kèm số phiên bản tự tăng và ngày dựng, ví dụ Luan_van_v3_2026-11-16.docx
import datetime as _dt, re as _re
def _next_version():
    nums = [int(m.group(1)) for f in os.listdir(os.path.join(BASE_DIR, "word"))
            if (m := _re.match(r"Luan_van_v(\d+)_.*\.docx$", f))]
    return max(nums, default=0) + 1
VERSION_NAME = f"Luan_van_v{_next_version()}_{_dt.date.today().isoformat()}"
OUTPUT_DOCX = os.path.join(BASE_DIR, "word", VERSION_NAME + ".docx")
OUTPUT_PDF = os.path.join(BASE_DIR, "word", VERSION_NAME + ".pdf")

FIGURE_DIRS = [
    os.path.join(LUAN_VAN_DIR, "figures"),
    os.path.join(DOCS_DIR, "figures"),
    LUAN_VAN_DIR,
    DOCS_DIR
]


def find_image_file(rel_path):
    """Tìm đường dẫn tuyệt đối của ảnh trong các thư mục hình ảnh."""
    filename = os.path.basename(rel_path)
    for d in FIGURE_DIRS:
        p = os.path.join(d, filename)
        if os.path.exists(p):
            return p
        p_sub = os.path.join(d, rel_path)
        if os.path.exists(p_sub):
            return p_sub
    return None


def tokenize_inline(text):
    """Phân tích các định dạng inline markdown: code, bold, italic, bold_italic."""
    pattern = re.compile(r'(`[^`]+`|\*\*\*[^*]+\*\*\*|\*\*[^*]+\*\*|\*[^*]+\*)')
    tokens = []
    last_end = 0
    for m in pattern.finditer(text):
        start, end = m.span()
        if start > last_end:
            tokens.append(('text', text[last_end:start]))
        matched = m.group(0)
        if matched.startswith('`') and matched.endswith('`'):
            tokens.append(('code', matched[1:-1]))
        elif matched.startswith('***') and matched.endswith('***'):
            tokens.append(('bold_italic', matched[3:-3]))
        elif matched.startswith('**') and matched.endswith('**'):
            tokens.append(('bold', matched[2:-2]))
        elif matched.startswith('*') and matched.endswith('*'):
            tokens.append(('italic', matched[1:-1]))
        last_end = end
        
    if last_end < len(text):
        tokens.append(('text', text[last_end:]))
    return tokens


# ---------------------------------------------------------------------------
# Công thức LaTeX ($...$, $$...$$) -> phương trình Word (OMML).
# Pandoc chỉ dùng để dịch công thức, file Word vẫn do script này dựng.
# ---------------------------------------------------------------------------
PANDOC_EXE = os.path.join(BASE_DIR, "tools", "pandoc.exe")
# code trong `...` được giữ nguyên (nhóm 1); $$...$$ (nhóm 2); $...$ (nhóm 3)
MATH_SPLIT = re.compile(r'(`[^`]+`)|(\$\$.+?\$\$)|(?<![\\$])(\$[^$\n]+?\$)')
_MATH_CACHE = {}


def strip_html_comments(text):
    """Bỏ ghi chú ẩn <!-- ... --> (việc còn phải làm, mục chờ demo) khỏi bản Word."""
    text = re.sub(r"[ \t]*<!--.*?-->", "", text, flags=re.S)
    return re.sub(r"[ \t]+\n", "\n", text)


def prepare_math(md_texts):
    """Dịch một lượt mọi công thức trong các file md sang OMML, lưu vào _MATH_CACHE."""
    import copy, zipfile
    snippets = []
    for t in md_texts:
        for m in MATH_SPLIT.finditer(t):
            s = m.group(2) or m.group(3)
            if s and s not in snippets:
                snippets.append(s)
    if not snippets:
        return
    if not os.path.exists(PANDOC_EXE):
        print(f"[CẢNH BÁO] Không thấy {PANDOC_EXE}; công thức sẽ giữ dạng LaTeX.")
        return
    with tempfile.TemporaryDirectory() as tmp:
        md_path = os.path.join(tmp, "math.md")
        out_path = os.path.join(tmp, "math.docx")
        with open(md_path, "w", encoding="utf-8") as f:
            f.write("\n\n".join(snippets) + "\n")
        subprocess.run([PANDOC_EXE, md_path, "-f", "markdown", "-t", "docx", "-o", out_path], check=True)
        from lxml import etree
        root = etree.fromstring(zipfile.ZipFile(out_path).read("word/document.xml"))
    paras = root.find(qn("w:body")).findall(qn("w:p"))
    if len(paras) != len(snippets):
        print(f"[CẢNH BÁO] Pandoc trả {len(paras)} đoạn cho {len(snippets)} công thức; bỏ qua phần công thức.")
        return
    m_ns = "http://schemas.openxmlformats.org/officeDocument/2006/math"
    for s, p in zip(snippets, paras):
        el = p.find(f"{{{m_ns}}}oMathPara")
        if el is None:
            el = p.find(f"{{{m_ns}}}oMath")
        if el is not None:
            _MATH_CACHE[s] = el
    print(f"Đã dịch {len(_MATH_CACHE)}/{len(snippets)} công thức sang phương trình Word.")


def add_formatted_runs(paragraph, text, base_font_size=None, is_bold=False):
    """Như _add_formatted_runs_plain, nhưng chèn công thức LaTeX dưới dạng phương trình Word."""
    import copy
    pos = 0
    for m in MATH_SPLIT.finditer(text):
        s = m.group(2) or m.group(3)
        if not s or s not in _MATH_CACHE:
            continue
        if m.start() > pos:
            _add_formatted_runs_plain(paragraph, text[pos:m.start()], base_font_size, is_bold)
        paragraph._p.append(copy.deepcopy(_MATH_CACHE[s]))
        if m.group(2):
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            paragraph.paragraph_format.first_line_indent = Pt(0)
        pos = m.end()
    if pos < len(text):
        _add_formatted_runs_plain(paragraph, text[pos:], base_font_size, is_bold)


def _add_formatted_runs_plain(paragraph, text, base_font_size=None, is_bold=False, is_italic=False):
    """Thêm runs vào paragraph với định dạng font, bold, italic, code Consolas (hỗ trợ `code` lồng trong bold/italic)."""
    tokens = tokenize_inline(text)
    for kind, val in tokens:
        # Cho phép `code` lồng bên trong **bold** / *italic* (ví dụ **Sinh câu trả lời (`qwen2.5-tdtu`)**)
        if kind in ('bold', 'italic', 'bold_italic') and '`' in val:
            _add_formatted_runs_plain(
                paragraph,
                val,
                base_font_size=base_font_size,
                is_bold=is_bold or kind in ('bold', 'bold_italic'),
                is_italic=is_italic or kind in ('italic', 'bold_italic'),
            )
            continue

        r = paragraph.add_run(val)
        if base_font_size:
            r.font.size = base_font_size
        if is_bold or kind in ('bold', 'bold_italic'):
            r.bold = True
        if is_italic or kind in ('italic', 'bold_italic'):
            r.italic = True

        if kind == 'code':
            r.font.name = 'Consolas'
            rPr = r._r.get_or_add_rPr()
            rFonts = rPr.get_or_add_rFonts()
            rFonts.set(qn('w:ascii'), 'Consolas')
            rFonts.set(qn('w:hAnsi'), 'Consolas')
            r.font.size = Pt(11)


def disable_numbering(paragraph, ilvl=0):
    """Tắt đánh số heading (numId=0) để mục vẫn hiển thị trong TOC nhưng không có tiền tố số."""
    pPr = paragraph._p.get_or_add_pPr()
    numPr = pPr.find(qn('w:numPr'))
    if numPr is None:
        numPr = OxmlElement('w:numPr')
        pPr.append(numPr)
    else:
        numPr.clear()
    
    ilvl_el = OxmlElement('w:ilvl')
    ilvl_el.set(qn('w:val'), str(ilvl))
    numPr.append(ilvl_el)
    
    numId_el = OxmlElement('w:numId')
    numId_el.set(qn('w:val'), '0')
    numPr.append(numId_el)


def set_list_numbering(paragraph, num_id=34, ilvl=0):
    """Gán định dạng danh sách (bullet hoặc numbered) qua numPr."""
    pPr = paragraph._p.get_or_add_pPr()
    numPr = pPr.find(qn('w:numPr'))
    if numPr is None:
        numPr = OxmlElement('w:numPr')
        pPr.append(numPr)
    else:
        numPr.clear()
        
    ilvl_el = OxmlElement('w:ilvl')
    ilvl_el.set(qn('w:val'), str(ilvl))
    numPr.append(ilvl_el)
    
    numId_el = OxmlElement('w:numId')
    numId_el.set(qn('w:val'), str(num_id))
    numPr.append(numId_el)


def create_numbered_list_instance(doc, abstract_num_id=20):
    """Tạo instance numbering mới để mỗi danh sách có số thứ tự tự động bắt đầu lại từ 1."""
    numbering_part = doc.part.numbering_part
    root = numbering_part._element
    ns = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    max_id = 0
    for num in root.findall(f'{{{ns}}}num'):
        nid = int(num.attrib.get(f'{{{ns}}}numId', 0))
        if nid > max_id:
            max_id = nid
    new_id = max_id + 1
    new_num = OxmlElement('w:num')
    new_num.set(qn('w:numId'), str(new_id))
    abs_ref = OxmlElement('w:abstractNumId')
    abs_ref.set(qn('w:val'), str(abstract_num_id))
    new_num.append(abs_ref)
    # Cùng abstractNum thì Word đánh số nối tiếp; startOverride buộc danh sách mới bắt đầu lại từ 1
    for lvl in range(2):
        ov = OxmlElement('w:lvlOverride')
        ov.set(qn('w:ilvl'), str(lvl))
        so = OxmlElement('w:startOverride')
        so.set(qn('w:val'), '1')
        ov.append(so)
        new_num.append(ov)
    root.append(new_num)
    return new_id


def add_caption_seq(paragraph, prefix, text, default_ch="1", default_num="1"):
    r"""Tạo chú thích hình hoặc bảng chứa field STYLEREF 1 \s và SEQ để tự động đánh số và lập danh mục."""
    paragraph.style = 'Caption'
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    paragraph.add_run(prefix + " ")
    
    fld1 = OxmlElement('w:fldSimple')
    fld1.set(qn('w:instr'), ' STYLEREF 1 \\s ')
    r_fld1 = OxmlElement('w:r')
    rPr1 = OxmlElement('w:rPr')
    rPr1.append(OxmlElement('w:noProof'))
    r_fld1.append(rPr1)
    t_fld1 = OxmlElement('w:t')
    t_fld1.text = str(default_ch)
    r_fld1.append(t_fld1)
    fld1.append(r_fld1)
    paragraph._p.append(fld1)
    
    paragraph.add_run(".")
    
    fld2 = OxmlElement('w:fldSimple')
    fld2.set(qn('w:instr'), f' SEQ {prefix} \\* ARABIC \\s 1 ')
    r_fld2 = OxmlElement('w:r')
    rPr2 = OxmlElement('w:rPr')
    rPr2.append(OxmlElement('w:noProof'))
    r_fld2.append(rPr2)
    t_fld2 = OxmlElement('w:t')
    t_fld2.text = str(default_num)
    r_fld2.append(t_fld2)
    fld2.append(r_fld2)
    paragraph._p.append(fld2)
    
    paragraph.add_run(": ")
    add_formatted_runs(paragraph, text)


def parse_markdown_table(lines):
    """Phân tích các dòng markdown table thành danh sách các hàng dữ liệu."""
    rows = []
    for l in lines:
        line = l.strip()
        if not line.startswith('|') or not line.endswith('|'):
            continue
        cells = [c.strip() for c in line.split('|')[1:-1]]
        if all(re.match(r'^:?-+:?$', c) for c in cells):
            continue
        rows.append(cells)
    return rows


def build_thesis_docx():
    """Xây dựng tài liệu Word hoàn chỉnh từ file template và các file Markdown."""
    print(f"[1/3] Đang nạp template: {TEMPLATE_PATH}")
    if not os.path.exists(TEMPLATE_PATH):
        raise FileNotFoundError(f"Không tìm thấy template: {TEMPLATE_PATH}")

    doc = docx.Document(TEMPLATE_PATH)

    # Tắt nén ảnh tự động trong Word (settings.xml) để giữ nguyên độ phân giải cao (600 DPI) của biểu đồ và sơ đồ
    settings_el = doc.settings.element
    if settings_el.find(qn('w:doNotCompressPictures')) is None:
        settings_el.append(OxmlElement('w:doNotCompressPictures'))
    
    # Thiết lập dot leader và khoảng dòng gọn (1.15x) cho style 'table of figures'
    # để Danh mục hình vẽ (11 hình) nằm gọn 1 trang, không tràn dòng trống sang trang trắng kế tiếp.
    tof_style = doc.styles['table of figures']
    pPr = tof_style._element.get_or_add_pPr()
    tabs = pPr.find(qn('w:tabs'))
    if tabs is None:
        tabs = OxmlElement('w:tabs')
        pPr.append(tabs)
    else:
        tabs.clear()
    tab = OxmlElement('w:tab')
    tab.set(qn('w:val'), 'right')
    tab.set(qn('w:leader'), 'dot')
    tab.set(qn('w:pos'), '9111')
    tabs.append(tab)
    tof_sp = pPr.find(qn('w:spacing'))
    if tof_sp is None:
        tof_sp = OxmlElement('w:spacing')
        pPr.append(tof_sp)
    tof_sp.set(qn('w:before'), '0')
    tof_sp.set(qn('w:after'), '40')
    tof_sp.set(qn('w:line'), '276')
    tof_sp.set(qn('w:lineRule'), 'auto')
    
    body = doc._body._body
    body_elements = list(body)
    
    p93 = body_elements[93]
    p140 = body_elements[140]
    p157 = body_elements[157]
    p158 = body_elements[158]
    p174 = body_elements[174]
    p177 = body_elements[177]
    
    # 1. Xóa nội dung thân cũ (phần tử 178 đến 595), giữ lại sectPr cuối body
    print("Xóa nội dung thân cũ...")
    for el in body_elements[178:596]:
        body.remove(el)
        
    # 2. Thiết lập DANH MỤC HÌNH VẼ và DANH MỤC BẢNG BIỂU
    # - body_elements[139] chứa thẻ đóng field TOC (<w:fldChar w:fldCharType="end"/>) KÈM ngắt trang:
    #   PHẢI giữ lại đoạn này (để Word cập nhật Mục lục), chỉ gỡ run <w:br w:type="page"/> và thu gọn chiều cao
    #   để không tràn sang trang trắng.
    # - body_elements[157] chỉ là đoạn ngắt trang rời: xóa hẳn.
    # - Gắn <w:pageBreakBefore/> trực tiếp lên tiêu đề p140 (DANH MỤC HÌNH VẼ) và p158 (DANH MỤC BẢNG BIỂU).
    print("Thiết lập danh mục hình và bảng...")
    p139 = body_elements[139]
    for r_el in list(p139.findall(qn('w:r'))):
        if any(br.get(qn('w:type')) == 'page' for br in r_el.findall(qn('w:br'))):
            p139.remove(r_el)
    p139_pPr = p139.find(qn('w:pPr'))
    if p139_pPr is None:
        p139_pPr = OxmlElement('w:pPr')
        p139.insert(0, p139_pPr)
    p139_sp = p139_pPr.find(qn('w:spacing'))
    if p139_sp is None:
        p139_sp = OxmlElement('w:spacing')
        p139_pPr.append(p139_sp)
    p139_sp.set(qn('w:before'), '0')
    p139_sp.set(qn('w:after'), '0')
    p139_sp.set(qn('w:line'), '20')
    p139_sp.set(qn('w:lineRule'), 'exact')

    if p157.getparent() is body:
        body.remove(p157)

    for heading_el in (p140, p158, p174):
        h_pPr = heading_el.find(qn('w:pPr'))
        if h_pPr is None:
            h_pPr = OxmlElement('w:pPr')
            heading_el.insert(0, h_pPr)
        if h_pPr.find(qn('w:pageBreakBefore')) is None:
            h_pPr.append(OxmlElement('w:pageBreakBefore'))
        if h_pPr.find(qn('w:keepNext')) is None:
            h_pPr.append(OxmlElement('w:keepNext'))

    for el in body_elements[141:157]:
        body.remove(el)
        
    p_tof_hinh = OxmlElement('w:p')
    pPr_h = OxmlElement('w:pPr')
    pStyle_h = OxmlElement('w:pStyle')
    pStyle_h.set(qn('w:val'), 'TableofFigures')
    pPr_h.append(pStyle_h)
    p_tof_hinh.append(pPr_h)
    
    r1 = OxmlElement('w:r')
    f1 = OxmlElement('w:fldChar')
    f1.set(qn('w:fldCharType'), 'begin')
    r1.append(f1)
    p_tof_hinh.append(r1)
    
    r2 = OxmlElement('w:r')
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = ' TOC \\h \\z \\c "Hình" '
    r2.append(instr)
    p_tof_hinh.append(r2)
    
    r3 = OxmlElement('w:r')
    f2 = OxmlElement('w:fldChar')
    f2.set(qn('w:fldCharType'), 'separate')
    r3.append(f2)
    p_tof_hinh.append(r3)
    
    r4 = OxmlElement('w:r')
    f3 = OxmlElement('w:fldChar')
    f3.set(qn('w:fldCharType'), 'end')
    r4.append(f3)
    p_tof_hinh.append(r4)
    
    p140.addnext(p_tof_hinh)
    
    # Xóa nội dung danh mục bảng cũ (159..173) và bảng chữ viết tắt cũ (175..176);
    # giữ nguyên tiêu đề p174 (DANH MỤC CÁC CHỮ VIẾT TẮT) và ngắt section p177.
    for el in body_elements[159:174]:
        body.remove(el)
    for el in body_elements[175:177]:
        body.remove(el)
        
    p_tof_bang = OxmlElement('w:p')
    pPr_b = OxmlElement('w:pPr')
    pStyle_b = OxmlElement('w:pStyle')
    pStyle_b.set(qn('w:val'), 'TableofFigures')
    pPr_b.append(pStyle_b)
    p_tof_bang.append(pPr_b)
    
    r1 = OxmlElement('w:r')
    f1 = OxmlElement('w:fldChar')
    f1.set(qn('w:fldCharType'), 'begin')
    r1.append(f1)
    p_tof_bang.append(r1)
    
    r2 = OxmlElement('w:r')
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = ' TOC \\h \\z \\c "Bảng" '
    r2.append(instr)
    p_tof_bang.append(r2)
    
    r3 = OxmlElement('w:r')
    f2 = OxmlElement('w:fldChar')
    f2.set(qn('w:fldCharType'), 'separate')
    r3.append(f2)
    p_tof_bang.append(r3)
    
    r4 = OxmlElement('w:r')
    f3 = OxmlElement('w:fldChar')
    f3.set(qn('w:fldCharType'), 'end')
    r4.append(f3)
    p_tof_bang.append(r4)
    
    p158.addnext(p_tof_bang)

    # 2b. Nạp DANH MỤC CÁC CHỮ VIẾT TẮT từ docs/luan_van/tu_viet_tat.md theo đúng style mẫu Khoa CNTT
    tvt_path = os.path.join(LUAN_VAN_DIR, "tu_viet_tat.md")
    if os.path.exists(tvt_path):
        print("Nạp nội dung tu_viet_tat.md...")
        with open(tvt_path, 'r', encoding='utf-8') as f:
            tvt_lines = [l for l in strip_html_comments(f.read()).splitlines() if l.strip().startswith('|') and l.strip().endswith('|')]
        tvt_rows = parse_markdown_table(tvt_lines)
        if tvt_rows:
            tbl = doc.add_table(rows=len(tvt_rows), cols=2)
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            tbl.autofit = False
            # Viền ngang gọn (giống bảng mẫu gốc), không viền dọc
            tblPr = tbl._tbl.tblPr
            borders = OxmlElement('w:tblBorders')
            for bname, val, sz, col in (
                ('top', 'single', '6', '808080'),
                ('bottom', 'single', '6', '808080'),
                ('insideH', 'single', '4', 'D3D3D3'),
                ('left', 'none', '0', 'auto'),
                ('right', 'none', '0', 'auto'),
                ('insideV', 'none', '0', 'auto'),
            ):
                b = OxmlElement(f'w:{bname}')
                b.set(qn('w:val'), val)
                b.set(qn('w:sz'), sz)
                b.set(qn('w:space'), '0')
                b.set(qn('w:color'), col)
                borders.append(b)
            tblPr.append(borders)
            col_widths = (Cm(3.6), Cm(11.9))
            for r_idx, row_cells in enumerate(tvt_rows):
                trPr = tbl.rows[r_idx]._tr.get_or_add_trPr()
                trPr.append(OxmlElement('w:cantSplit'))
                if r_idx == 0:
                    trPr.append(OxmlElement('w:tblHeader'))
                for c_idx in range(2):
                    cell = tbl.cell(r_idx, c_idx)
                    cell.width = col_widths[c_idx]
                    tcPr = cell._tc.get_or_add_tcPr()
                    if r_idx == 0:
                        shd = OxmlElement('w:shd')
                        shd.set(qn('w:val'), 'clear')
                        shd.set(qn('w:color'), 'auto')
                        shd.set(qn('w:fill'), 'EBF1F5')
                        tcPr.append(shd)
                    p = cell.paragraphs[0]
                    p.style = 'Normal'
                    p.paragraph_format.space_before = Pt(2)
                    p.paragraph_format.space_after = Pt(2)
                    p.paragraph_format.line_spacing = 1.15
                    add_formatted_runs(p, row_cells[c_idx], base_font_size=Pt(11.5), is_bold=(r_idx == 0 or c_idx == 0))
            tbl_el = tbl._tbl
            body.remove(tbl_el)
            p174.addnext(tbl_el)
    # Thu gọn đoạn ngắt section p177 để không tạo thêm trang trống sau bảng chữ viết tắt
    p177_pPr = p177.find(qn('w:pPr'))
    if p177_pPr is not None:
        p177_sp = p177_pPr.find(qn('w:spacing'))
        if p177_sp is None:
            p177_sp = OxmlElement('w:spacing')
            p177_pPr.insert(0, p177_sp)
        p177_sp.set(qn('w:before'), '0')
        p177_sp.set(qn('w:after'), '0')
        p177_sp.set(qn('w:line'), '20')
        p177_sp.set(qn('w:lineRule'), 'exact')
    
    # Dịch trước mọi công thức LaTeX sang phương trình Word
    import glob
    prepare_math([strip_html_comments(open(f, encoding='utf-8').read()) for f in glob.glob(os.path.join(LUAN_VAN_DIR, "*.md"))])

    # 3. Thay tóm tắt cũ (71..92) bằng tom_tat.md theo đúng thứ tự
    print("Nạp nội dung tom_tat.md...")
    for el in body_elements[71:93]:
        body.remove(el)
        
    tom_tat_path = os.path.join(LUAN_VAN_DIR, "tom_tat.md")
    with open(tom_tat_path, 'r', encoding='utf-8') as f:
        tt_content = strip_html_comments(f.read())
        
    tt_parts = tt_content.split('---')
    
    def create_p_elem(doc, style_name, text="", is_bullet=False, num_id=34):
        p = doc.add_paragraph(style=style_name)
        if text:
            add_formatted_runs(p, text)
        if is_bullet:
            set_list_numbering(p, num_id=num_id, ilvl=0)
        p_el = p._p
        body.remove(p_el)
        return p_el

    def create_page_break_elem(doc):
        p = doc.add_paragraph()
        r = p.add_run()
        r.add_break(docx.enum.text.WD_BREAK.PAGE)
        p_el = p._p
        body.remove(p_el)
        return p_el

    tt_elements_to_insert = []
    
    # Phần 1: TÓM TẮT
    p_title1 = create_p_elem(doc, 'Tiêu đề các trang mở đầu', 'TÓM TẮT')
    # Đặt pageBreakBefore lên TÓM TẮT để tránh trang trắng thừa khi Lời cam đoan vừa khít trang ii
    pPr_tt = p_title1.find(qn('w:pPr'))
    if pPr_tt is None:
        pPr_tt = OxmlElement('w:pPr')
        p_title1.insert(0, pPr_tt)
    pPr_tt.append(OxmlElement('w:pageBreakBefore'))
    tt_elements_to_insert.append(p_title1)
    
    for line in tt_parts[0].splitlines():
        line_s = line.strip()
        if not line_s or line_s.startswith('#'):
            continue
        if line_s.startswith('- '):
            p_b = create_p_elem(doc, 'Nội dung văn bản', line_s[2:], is_bullet=True, num_id=34)
            tt_elements_to_insert.append(p_b)
        else:
            p_t = create_p_elem(doc, 'Nội dung văn bản', line_s)
            tt_elements_to_insert.append(p_t)
            
    # Ngắt trang giữa TÓM TẮT và ABSTRACT
    tt_elements_to_insert.append(create_page_break_elem(doc))
    
    # Phần 2: ABSTRACT
    if len(tt_parts) > 1:
        p_title2 = create_p_elem(doc, 'Tiêu đề các trang mở đầu', 'ABSTRACT')
        tt_elements_to_insert.append(p_title2)
        for line in tt_parts[1].splitlines():
            line_s = line.strip()
            if not line_s or line_s.startswith('#'):
                continue
            if line_s.startswith('- '):
                p_b = create_p_elem(doc, 'Nội dung văn bản', line_s[2:], is_bullet=True, num_id=34)
                tt_elements_to_insert.append(p_b)
            else:
                p_t = create_p_elem(doc, 'Nội dung văn bản', line_s)
                tt_elements_to_insert.append(p_t)
                
    for elem in tt_elements_to_insert:
        p93.addprevious(elem)

    # 3a. Bổ sung tên ngành (KHOA HỌC MÁY TÍNH) vào Trang bìa chính (Mẫu 1) và Trang phụ bìa (Mẫu 2)
    def _set_cover_major(doc, title_p, target_p, size_pt, spacer_to_remove=None):
        for p_fix in (title_p, target_p):
            p_fix.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_fix.paragraph_format.left_indent = Pt(0)
            p_fix.paragraph_format.right_indent = Pt(0)
            p_fix.paragraph_format.first_line_indent = Pt(0)
        target_p.style = 'Normal'
        target_p.text = ""
        target_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        target_p.paragraph_format.left_indent = Pt(0)
        target_p.paragraph_format.right_indent = Pt(0)
        target_p.paragraph_format.first_line_indent = Pt(0)
        target_p.paragraph_format.space_before = Pt(6)
        target_p.paragraph_format.space_after = Pt(6)
        r_m = target_p.add_run("KHOA HỌC MÁY TÍNH")
        r_m.font.name = "Times New Roman"
        r_m.font.size = Pt(size_pt)
        r_m.bold = True
        if spacer_to_remove is not None and spacer_to_remove._p.getparent() is body:
            body.remove(spacer_to_remove._p)

    all_p_init = list(doc.paragraphs)
    for idx_c, p_c in enumerate(all_p_init[:50]):
        if p_c.text.strip() == "ĐỒ ÁN TỐT NGHIỆP" and idx_c + 1 < len(all_p_init):
            if idx_c < 23:  # Bìa chính (P16 -> P17, xóa 1 dòng trống P18)
                _set_cover_major(doc, p_c, all_p_init[idx_c + 1], 20, all_p_init[idx_c + 2] if idx_c + 2 < len(all_p_init) and not all_p_init[idx_c + 2].text.strip() else None)
            else:  # Phụ bìa (P40 -> P41, xóa 1 dòng trống P44 sau tên GVHD)
                sp_rm = all_p_init[idx_c + 4] if idx_c + 4 < len(all_p_init) and not all_p_init[idx_c + 4].text.strip() else None
                _set_cover_major(doc, p_c, all_p_init[idx_c + 1], 18, sp_rm)

    # 3b. Chuẩn hóa ngày nộp (tháng 12/2026) và khối ký tên 2 cột rộng rãi ở Lời cảm ơn (i) & Lời cam đoan (iii),
    # đồng thời chèn trang Mẫu 4-1 (Xác nhận của GVHD, Chủ tịch Hội đồng và Trưởng khoa) vào giữa (trang ii).
    def make_mau_4_1_elements(doc):
        elems = []

        def _mk_p(text="", bold=False, italic=False, size=13, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
                  sb=0, sa=6, ls=1.5, page_break=False):
            p = doc.add_paragraph()
            p.alignment = align
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.space_before = Pt(sb)
            p.paragraph_format.space_after = Pt(sa)
            p.paragraph_format.line_spacing = ls
            if page_break:
                p.paragraph_format.page_break_before = True
            if text:
                r = p.add_run(text)
                r.font.name = "Times New Roman"
                r.font.size = Pt(size)
                r.bold = bold
                r.italic = italic
            el = p._p
            body.remove(el)
            return el

        elems.append(_mk_p(
            "Công trình được hoàn thành tại Trường Đại học Tôn Đức Thắng",
            bold=True, size=13, align=WD_ALIGN_PARAGRAPH.LEFT, sb=12, sa=18, page_break=True
        ))

        p_adv = doc.add_paragraph()
        p_adv.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p_adv.paragraph_format.first_line_indent = Pt(0)
        p_adv.paragraph_format.space_before = Pt(6)
        p_adv.paragraph_format.space_after = Pt(4)
        p_adv.paragraph_format.line_spacing = 1.5
        r_a1 = p_adv.add_run("Cán bộ hướng dẫn khoa học: ")
        r_a1.font.name = "Times New Roman"
        r_a1.font.size = Pt(13)
        r_a2 = p_adv.add_run("TS. Trần Thanh Phước")
        r_a2.font.name = "Times New Roman"
        r_a2.font.size = Pt(13)
        r_a2.bold = True
        el_adv = p_adv._p
        body.remove(el_adv)
        elems.append(el_adv)

        elems.append(_mk_p(
            "(Ghi rõ học hàm, học vị, họ tên và chữ ký)",
            italic=True, size=12, align=WD_ALIGN_PARAGRAPH.CENTER, sb=0, sa=78, ls=1.15
        ))

        elems.append(_mk_p(
            "Đồ án tốt nghiệp được bảo vệ tại Hội đồng đánh giá Đồ án tốt nghiệp của Trường Đại học Tôn Đức Thắng vào ngày …… / …… / 20…….",
            size=13, align=WD_ALIGN_PARAGRAPH.JUSTIFY, sb=12, sa=14, ls=1.5
        ))
        elems.append(_mk_p(
            "Xác nhận của Chủ tịch Hội đồng đánh giá Đồ án tốt nghiệp và Trưởng khoa quản lý chuyên ngành sau khi nhận Đồ án tốt nghiệp đã được sửa chữa (nếu có).",
            size=13, align=WD_ALIGN_PARAGRAPH.JUSTIFY, sb=0, sa=24, ls=1.5
        ))

        tbl = doc.add_table(rows=1, cols=2)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        tblPr = tbl._tbl.tblPr
        borders = OxmlElement('w:tblBorders')
        for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
            el_b = OxmlElement(f'w:{edge}')
            el_b.set(qn('w:val'), 'none')
            el_b.set(qn('w:sz'), '0')
            el_b.set(qn('w:space'), '0')
            el_b.set(qn('w:color'), 'auto')
            borders.append(el_b)
        tblPr.append(borders)
        for idx_c, title_txt in enumerate(("CHỦ TỊCH HỘI ĐỒNG", "TRƯỞNG KHOA")):
            cell = tbl.cell(0, idx_c)
            cell.width = Cm(7.75)
            pc1 = cell.paragraphs[0]
            pc1.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pc1.paragraph_format.first_line_indent = Pt(0)
            pc1.paragraph_format.space_before = Pt(4)
            pc1.paragraph_format.space_after = Pt(2)
            pc1.paragraph_format.line_spacing = 1.15
            rc1 = pc1.add_run(title_txt)
            rc1.font.name = "Times New Roman"
            rc1.font.size = Pt(13)
            rc1.bold = True

            pc2 = cell.add_paragraph()
            pc2.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pc2.paragraph_format.first_line_indent = Pt(0)
            pc2.paragraph_format.space_before = Pt(0)
            pc2.paragraph_format.space_after = Pt(64)
            pc2.paragraph_format.line_spacing = 1.15
            rc2 = pc2.add_run("(Ký và ghi rõ họ tên)")
            rc2.font.name = "Times New Roman"
            rc2.font.size = Pt(12)
            rc2.italic = True

            pc3 = cell.add_paragraph()
            pc3.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pc3.paragraph_format.first_line_indent = Pt(0)
            pc3.paragraph_format.space_before = Pt(0)
            pc3.paragraph_format.space_after = Pt(0)
            pc3.paragraph_format.line_spacing = 1.15
            rc3 = pc3.add_run("………………………………")
            rc3.font.name = "Times New Roman"
            rc3.font.size = Pt(13)

        tbl_el = tbl._tbl
        body.remove(tbl_el)
        elems.append(tbl_el)
        return elems

    def make_signature_table(doc):
        tbl = doc.add_table(rows=1, cols=2)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        tblPr = tbl._tbl.tblPr
        borders = OxmlElement('w:tblBorders')
        for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
            el_b = OxmlElement(f'w:{edge}')
            el_b.set(qn('w:val'), 'none')
            el_b.set(qn('w:sz'), '0')
            el_b.set(qn('w:space'), '0')
            el_b.set(qn('w:color'), 'auto')
            borders.append(el_b)
        tblPr.append(borders)
        authors = [
            ("Tác giả", "(Ký tên và ghi rõ họ tên)", "Trần Nhựt Đông Khởi"),
            ("Tác giả", "(Ký tên và ghi rõ họ tên)", "Nguyễn Quốc Bảo"),
        ]
        for idx_c, (role_txt, hint_txt, name_txt) in enumerate(authors):
            cell = tbl.cell(0, idx_c)
            cell.width = Cm(7.75)
            p1 = cell.paragraphs[0]
            p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p1.paragraph_format.first_line_indent = Pt(0)
            p1.paragraph_format.space_before = Pt(4)
            p1.paragraph_format.space_after = Pt(2)
            p1.paragraph_format.line_spacing = 1.15
            r1 = p1.add_run(role_txt)
            r1.font.name = 'Times New Roman'
            r1.font.size = Pt(13)
            r1.bold = True

            p2 = cell.add_paragraph()
            p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p2.paragraph_format.first_line_indent = Pt(0)
            p2.paragraph_format.space_before = Pt(0)
            p2.paragraph_format.space_after = Pt(64)  # chừa ~2,3 cm ký tay
            p2.paragraph_format.line_spacing = 1.15
            r2 = p2.add_run(hint_txt)
            r2.font.name = 'Times New Roman'
            r2.font.size = Pt(12)
            r2.italic = True

            p3 = cell.add_paragraph()
            p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p3.paragraph_format.first_line_indent = Pt(0)
            p3.paragraph_format.space_before = Pt(0)
            p3.paragraph_format.space_after = Pt(0)
            p3.paragraph_format.line_spacing = 1.15
            r3 = p3.add_run(name_txt)
            r3.font.name = 'Times New Roman'
            r3.font.size = Pt(13)
            r3.bold = True

        tbl_el = tbl._tbl
        body.remove(tbl_el)
        return tbl_el

    sig_targets = []
    paras_now = list(doc.paragraphs)
    for idx_p, p_cur in enumerate(paras_now):
        if "TP. Hồ Chí Minh, ngày" in p_cur.text and idx_p + 2 < len(paras_now):
            if paras_now[idx_p + 1].text.strip() == "Tác giả" and "Đông Khởi" in paras_now[idx_p + 2].text:
                sig_targets.append((p_cur, paras_now[idx_p + 1], paras_now[idx_p + 2]))

    for p_date, p_role, p_names in sig_targets:
        p_date.text = ""
        p_date.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p_date.paragraph_format.space_before = Pt(12)
        p_date.paragraph_format.space_after = Pt(6)
        r_dt = p_date.add_run("TP. Hồ Chí Minh, ngày 23 tháng 12 năm 2026")
        r_dt.font.name = 'Times New Roman'
        r_dt.font.size = Pt(13)
        r_dt.italic = True
        sig_tbl_el = make_signature_table(doc)
        p_date._p.addnext(sig_tbl_el)
        body.remove(p_role._p)
        body.remove(p_names._p)
        # Xóa các đoạn trống / ngắt trang cứng thừa sau khối ký tên, và đặt pageBreakBefore lên mục kế tiếp
        sib = sig_tbl_el.getnext()
        while sib is not None and sib is not p_title1:
            txt_sib = ''.join(sib.itertext()).strip()
            if txt_sib == '' and sib.tag.endswith('}p'):
                nxt_sib = sib.getnext()
                body.remove(sib)
                sib = nxt_sib
            else:
                if sib.tag.endswith('}p'):
                    pPr_s = sib.find(qn('w:pPr'))
                    if pPr_s is None:
                        pPr_s = OxmlElement('w:pPr')
                        sib.insert(0, pPr_s)
                    if pPr_s.find(qn('w:pageBreakBefore')) is None:
                        pPr_s.append(OxmlElement('w:pageBreakBefore'))
                break

    # Chèn trang Mẫu 4-1 ngay trước trang Mẫu 4-2 ("CÔNG TRÌNH ĐƯỢC HOÀN THÀNH")
    for p_cur in list(doc.paragraphs):
        if "CÔNG TRÌNH ĐƯỢC HOÀN THÀNH" in p_cur.text:
            for m_el in make_mau_4_1_elements(doc):
                p_cur._p.addprevious(m_el)
            pPr_m42 = p_cur._p.find(qn('w:pPr'))
            if pPr_m42 is None:
                pPr_m42 = OxmlElement('w:pPr')
                p_cur._p.insert(0, pPr_m42)
            if pPr_m42.find(qn('w:pageBreakBefore')) is None:
                pPr_m42.append(OxmlElement('w:pageBreakBefore'))
            break
        
    # 4. Đọc và chèn các chương và tài liệu tham khảo (kết thúc ở Tài liệu tham khảo theo mẫu Khoa CNTT)
    chapter_files = [
        'chuong_1_gioi_thieu.md',
        'chuong_2_co_so.md',
        'chuong_3_du_lieu.md',
        'chuong_4_phuong_phap.md',
        'chuong_5_thuc_nghiem.md',
        'chuong_6_ung_dung.md',
        'chuong_7_ket_luan.md',
        'tai_lieu_tham_khao.md',
    ]
    
    table_caption_pattern = re.compile(r'^\*{0,2}Bảng\s+(\d+)\.(\d+)[\.:\s*]+(.*?)\*{0,2}$')
    appendix_table_caption_pattern = re.compile(r'^\*{0,2}(Bảng\s+[A-Z]\.\d+\.?)\*{0,2}\s*(.*)$')
    
    # Trích dẫn IEEE: .md giữ dạng tác giả–năm, bản Word đổi sang [số] theo thứ tự xuất hiện
    sys.path.insert(0, SCRIPT_DIR)
    from ieee_citations import IEEECitations
    citations = IEEECitations(os.path.join(LUAN_VAN_DIR, "tai_lieu_ieee.json"))

    print("[2/3] Đang phân tích và chèn các chương Markdown...")
    for ch_idx, fname in enumerate(chapter_files):
        fpath = os.path.join(LUAN_VAN_DIR, fname)
        print(f"  -> Xử lý: {fname}")
        with open(fpath, 'r', encoding='utf-8') as f:
            md_text = strip_html_comments(f.read())

        is_references = (fname == 'tai_lieu_tham_khao.md')
        is_appendix = fname.startswith('phu_luc_')
        if is_references:
            # Danh mục sinh từ tai_lieu_ieee.json, chỉ gồm tài liệu đã được trích, xếp theo số IEEE
            md_text = citations.references_markdown()
            if citations.unmatched:
                print(f"  [Cảnh báo] Trích dẫn không khớp danh mục: {citations.unmatched}")
            if citations.uncited():
                print(f"  [Cảnh báo] Tài liệu chưa được trích: {citations.uncited()}")
        else:
            md_text = citations.convert(md_text)
        lines = md_text.splitlines(keepends=True)
        
        # Ngắt trang bằng page_break_before trên Heading 1 (tránh trang trắng thừa khi trang trước vừa chạm lề dưới)
        need_chapter_page_break = (ch_idx > 0)
            
        in_draft_quote = False
        current_list_num_id = None
        
        i = 0
        n_lines = len(lines)
        while i < n_lines:
            raw_line = lines[i]
            line_s = raw_line.strip()
            
            # Bỏ qua dòng trống
            if not line_s:
                current_list_num_id = None
                i += 1
                continue
                
            # Bỏ qua khối ghi chú đầu chương '> Bản nháp...'
            if line_s.startswith('> Bản nháp') or line_s.startswith('>Bản nháp'):
                in_draft_quote = True
                i += 1
                continue
            if in_draft_quote:
                if line_s.startswith('>'):
                    i += 1
                    continue
                else:
                    in_draft_quote = False
                    
            # Kiểm tra tiêu đề bảng đặt trước bảng
            m_tbl_cap = table_caption_pattern.match(line_s)
            m_app_cap = appendix_table_caption_pattern.match(line_s) if is_appendix else None
            if m_tbl_cap or m_app_cap:
                next_is_tbl = False
                for check_i in range(i+1, min(n_lines, i+4)):
                    check_l = lines[check_i].strip()
                    if check_l.startswith('|') and check_l.endswith('|'):
                        next_is_tbl = True
                        break
                    elif check_l:
                        break
                if next_is_tbl:
                    if m_tbl_cap:
                        ch_num = m_tbl_cap.group(1)
                        seq_num = m_tbl_cap.group(2)
                        cap_title = m_tbl_cap.group(3).strip()
                        p_cap = doc.add_paragraph()
                        add_caption_seq(p_cap, "Bảng", cap_title, default_ch=ch_num, default_num=seq_num)
                    else:
                        p_cap = doc.add_paragraph(style='Normal')
                        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        p_cap.paragraph_format.space_before = Pt(6)
                        p_cap.paragraph_format.space_after = Pt(4)
                        r_lbl = p_cap.add_run(m_app_cap.group(1).strip() + " ")
                        r_lbl.bold = True
                        r_lbl.font.size = Pt(12)
                        r_ttl = p_cap.add_run(m_app_cap.group(2).strip())
                        r_ttl.font.size = Pt(12)
                    p_cap.paragraph_format.keep_with_next = True  # chú thích không bị tách khỏi bảng
                    current_list_num_id = None
                    i += 1
                    continue
                    
            # Bảng Markdown
            if line_s.startswith('|') and line_s.endswith('|'):
                tbl_lines = []
                while i < n_lines and lines[i].strip().startswith('|') and lines[i].strip().endswith('|'):
                    tbl_lines.append(lines[i])
                    i += 1
                rows = parse_markdown_table(tbl_lines)
                if rows:
                    tbl = doc.add_table(rows=len(rows), cols=len(rows[0]))
                    tbl.style = 'Table Grid'
                    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
                    tbl.autofit = True
                    for r_idx, row_cells in enumerate(rows):
                        trPr = tbl.rows[r_idx]._tr.get_or_add_trPr()
                        trPr.append(OxmlElement('w:cantSplit'))
                        if r_idx == 0:
                            trPr.append(OxmlElement('w:tblHeader'))
                        for c_idx, cell_text in enumerate(row_cells):
                            cell = tbl.cell(r_idx, c_idx)
                            p = cell.paragraphs[0]
                            p.style = 'Normal'
                            if r_idx == 0:
                                add_formatted_runs(p, cell_text, base_font_size=Pt(11), is_bold=True)
                            else:
                                add_formatted_runs(p, cell_text, base_font_size=Pt(11), is_bold=False)
                    p_after = doc.add_paragraph()
                    p_after.paragraph_format.space_before = Pt(0)
                    p_after.paragraph_format.space_after = Pt(6)
                current_list_num_id = None
                continue
                
            # Ảnh Markdown
            m_img = re.match(r'^!\[(.*?)\]\((.*?)\)$', line_s)
            if m_img:
                alt_text = m_img.group(1).strip()
                img_rel = m_img.group(2).strip()
                full_img_path = find_image_file(img_rel)
                if full_img_path and os.path.exists(full_img_path):
                    p_img = doc.add_paragraph()
                    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    # Ảnh dọc cao quá thì giới hạn chiều cao để ảnh và chú thích nằm cùng một trang
                    from PIL import Image as _PILImage
                    with _PILImage.open(full_img_path) as _im:
                        _w, _h = _im.size
                    if 15 * _h / _w > 19.5:
                        inline_shape = p_img.add_run().add_picture(full_img_path, height=Cm(19.5))
                    else:
                        inline_shape = p_img.add_run().add_picture(full_img_path, width=Cm(15))
                    # Nếu có file vector .svg đi kèm cùng tên, nhúng thêm <asvg:svgBlip> (chuẩn Office 2019+/365)
                    # để Word xuất PDF dưới dạng vector sắc nét tuyệt đối thay vì nén ảnh PNG xuống 200 DPI.
                    svg_path = os.path.splitext(full_img_path)[0] + ".svg"
                    if os.path.exists(svg_path):
                        from docx.opc.part import Part
                        from docx.opc.packuri import PackURI
                        from lxml import etree as _etree
                        svg_bytes = open(svg_path, "rb").read()
                        existing_svgs = [
                            str(p.partname) for p in doc.part.package.iter_parts()
                            if str(p.partname).startswith("/word/media/image_vec_")
                        ]
                        svg_partname = PackURI(f"/word/media/image_vec_{len(existing_svgs) + 1}.svg")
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
                                ext_lst = _etree.SubElement(blip, f"{{{a_ns}}}extLst")
                            ext = _etree.SubElement(ext_lst, f"{{{a_ns}}}ext")
                            ext.set("uri", "{96DAC541-7B7A-43D3-8B79-37D633B846F1}")
                            svg_blip = _etree.SubElement(ext, f"{{{asvg_ns}}}svgBlip", nsmap={"asvg": asvg_ns})
                            svg_blip.set(f"{{{r_ns}}}embed", rId_svg)
                    p_img.paragraph_format.keep_with_next = True  # ảnh không bị tách khỏi chú thích
                    
                    # Kiểm tra xem dòng kế tiếp có phải là chú thích ảnh riêng biệt không
                    cap_text = alt_text
                    look_idx = i + 1
                    while look_idx < n_lines and not lines[look_idx].strip():
                        look_idx += 1
                    if look_idx < n_lines:
                        next_line = lines[look_idx].strip()
                        m_next_cap = re.match(r'^\*?(?:Hình|H\u00ecnh)\s+\d+\.\d+[\.:\s*]+(.*)$', next_line)
                        if m_next_cap:
                            cap_text = next_line.strip('*').strip()
                            i = look_idx
                            
                    m_fig = re.match(r'^(?:Hình|H\u00ecnh)\s+(\d+)\.(\d+)[\.:\s]+(.*)$', cap_text)
                    if m_fig:
                        ch_num = m_fig.group(1)
                        seq_num = m_fig.group(2)
                        fig_title = m_fig.group(3).strip()
                    else:
                        m_fig_simple = re.match(r'^(?:Hình|H\u00ecnh)[\.:\s]+(.*)$', cap_text)
                        ch_num = str(ch_idx + 1)
                        seq_num = "1"
                        fig_title = m_fig_simple.group(1).strip() if m_fig_simple else cap_text
                        
                    p_cap = doc.add_paragraph()
                    add_caption_seq(p_cap, "Hình", fig_title, default_ch=ch_num, default_num=seq_num)
                else:
                    print(f"  [Cảnh báo] Không tìm thấy ảnh: {img_rel}")
                current_list_num_id = None
                i += 1
                continue
                
            # Tiêu đề Heading
            if line_s.startswith('#'):
                current_list_num_id = None
                if is_references or is_appendix:
                    if line_s.startswith('# '):
                        title = line_s[2:].strip()
                        p = doc.add_paragraph(style='Heading 1')
                        disable_numbering(p, ilvl=0)
                        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        p.paragraph_format.keep_with_next = True
                        if need_chapter_page_break:
                            p.paragraph_format.page_break_before = True
                            need_chapter_page_break = False
                        p.add_run(title)
                    elif line_s.startswith('## '):
                        title = line_s[3:].strip()
                        p = doc.add_paragraph(style='Heading 2')
                        disable_numbering(p, ilvl=1)
                        p.add_run(title)
                    elif line_s.startswith('### '):
                        title = line_s[4:].strip()
                        p = doc.add_paragraph(style='Heading 3')
                        disable_numbering(p, ilvl=2)
                        p.add_run(title)
                else:
                    m1 = re.match(r'^#\s+CHƯƠNG\s+\d+[\.:\s]+(.*)$', line_s, re.IGNORECASE)
                    m2 = re.match(r'^##\s+\d+\.\d+[\.:\s]+(.*)$', line_s)
                    m3 = re.match(r'^###\s+\d+\.\d+\.\d+[\.:\s]+(.*)$', line_s)
                    m4 = re.match(r'^####\s+\d+\.\d+\.\d+\.\d+[\.:\s]+(.*)$', line_s)
                    
                    if m1:
                        title = m1.group(1).strip()
                        p = doc.add_paragraph(style='Heading 1')
                        p.paragraph_format.keep_with_next = True
                        if need_chapter_page_break:
                            p.paragraph_format.page_break_before = True
                            need_chapter_page_break = False
                        p.add_run(title)
                    elif m2:
                        title = m2.group(1).strip()
                        p = doc.add_paragraph(style='Heading 2')
                        p.paragraph_format.keep_with_next = True
                        p.add_run(title)
                    elif m3:
                        title = m3.group(1).strip()
                        p = doc.add_paragraph(style='Heading 3')
                        p.paragraph_format.keep_with_next = True
                        p.add_run(title)
                    elif m4:
                        title = m4.group(1).strip()
                        p = doc.add_paragraph(style='Heading 4')
                        p.paragraph_format.keep_with_next = True
                        p.add_run(title)
                    elif line_s.startswith('# '):
                        title = line_s[2:].strip()
                        p = doc.add_paragraph(style='Heading 1')
                        p.paragraph_format.keep_with_next = True
                        if need_chapter_page_break:
                            p.paragraph_format.page_break_before = True
                            need_chapter_page_break = False
                        p.add_run(title)
                    elif line_s.startswith('## '):
                        title = line_s[3:].strip()
                        p = doc.add_paragraph(style='Heading 2')
                        p.paragraph_format.keep_with_next = True
                        p.add_run(title)
                    elif line_s.startswith('### '):
                        title = line_s[4:].strip()
                        p = doc.add_paragraph(style='Heading 3')
                        p.paragraph_format.keep_with_next = True
                        p.add_run(title)
                i += 1
                continue
                
            # Danh sách có dấu chấm tròn (bullet)
            m_bullet = re.match(r'^(\s*)[-*]\s+(.*)$', raw_line)
            if m_bullet:
                indent_str, text = m_bullet.groups()
                ilvl = 1 if len(indent_str) >= 2 else 0
                p = doc.add_paragraph(style='Nội dung văn bản')
                set_list_numbering(p, num_id=34, ilvl=ilvl)
                add_formatted_runs(p, text.strip())
                # Chỉ ngắt danh sách đánh số khi gặp bullet cấp ngoài (ilvl == 0);
                # bullet lồng (ilvl >= 1) nằm trong một mục đánh số nên giữ nguyên bộ đếm cha.
                if ilvl == 0:
                    current_list_num_id = None
                i += 1
                continue
                
            # Mục tài liệu tham khảo IEEE: "[n] ..." với thụt dòng treo
            if is_references and re.match(r'^\[\d+\]\s', line_s):
                p = doc.add_paragraph(style='Nội dung văn bản')
                p.paragraph_format.left_indent = Pt(30)
                p.paragraph_format.first_line_indent = Pt(-30)
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                add_formatted_runs(p, line_s)
                i += 1
                continue

            # Danh sách đánh số (numbered list)
            m_num = re.match(r'^(\s*)(\d+)\.\s+(.*)$', raw_line)
            if m_num:
                indent_str, num_str, text = m_num.groups()
                ilvl = 1 if len(indent_str) >= 2 else 0
                if is_references:
                    # Danh mục tài liệu tham khảo: thụt dòng treo (hanging indent)
                    p = doc.add_paragraph(style='Nội dung văn bản')
                    p.paragraph_format.left_indent = Pt(24)
                    p.paragraph_format.first_line_indent = Pt(-18)
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    add_formatted_runs(p, line_s)
                else:
                    if current_list_num_id is None:
                        current_list_num_id = create_numbered_list_instance(doc, abstract_num_id=20)
                    p = doc.add_paragraph(style='Nội dung văn bản')
                    set_list_numbering(p, num_id=current_list_num_id, ilvl=ilvl)
                    add_formatted_runs(p, text.strip())
                i += 1
                continue
                
            # Đoạn trích dẫn trong thân (blockquote)
            if line_s.startswith('>'):
                current_list_num_id = None
                p = doc.add_paragraph(style='Nội dung văn bản')
                p.paragraph_format.left_indent = Pt(36)
                p.paragraph_format.first_line_indent = Pt(0)
                add_formatted_runs(p, line_s[1:].strip())
                i += 1
                continue
                
            # Đoạn văn bản bình thường (style 'Nội dung văn bản')
            current_list_num_id = None
            p = doc.add_paragraph(style='Nội dung văn bản')
            add_formatted_runs(p, line_s)
            # Câu viết tiếp sau công thức ("và ...", "trong đó ...") là phần của cùng đoạn: không thụt đầu dòng
            prev_s = ""
            k = i - 1
            while k >= 0 and not lines[k].strip():
                k -= 1
            if k >= 0:
                prev_s = lines[k].strip()
            if prev_s.startswith('$$') and line_s[:1].islower():
                p.paragraph_format.first_line_indent = Pt(0)
            i += 1

    print(f"Lưu file Word tại: {OUTPUT_DOCX}")
    os.makedirs(os.path.dirname(OUTPUT_DOCX), exist_ok=True)
    doc.save(OUTPUT_DOCX)
    print("Xây dựng file Word thành công!")


def update_word_and_export_pdf():
    """Gọi Word COM qua PowerShell để cập nhật toàn bộ mục lục, danh mục và xuất PDF."""
    print("[3/3] Đang cập nhật Mục lục, Danh mục hình/bảng và xuất PDF qua Word COM...")
    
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
    Write-Host "Updating fields..."
    $doc.Fields.Update()

    Write-Host "Updating Tables of Contents..."
    foreach ($toc in $doc.TablesOfContents) {{
        $toc.Update()
    }}

    Write-Host "Updating Tables of Figures..."
    foreach ($tof in $doc.TablesOfFigures) {{
        $tof.Update()
    }}

    Write-Host "Saving Word document..."
    $doc.Save()

    Write-Host "Exporting PDF..."
    # 17 = wdExportFormatPDF, $false = OpenAfterExport, 0 = wdExportOptimizeForPrint (giữ chất lượng ảnh in tối đa)
    $doc.ExportAsFixedFormat($pdfPath, 17, $false, 0, 0, 1, 1, 0, $true, $true, 1, $true, $true, $false)
    Write-Host "Export PDF completed: $pdfPath"
}}
finally {{
    if ($doc) {{
        $doc.Close([ref]$false)
    }}
    $word.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
    [System.GC]::Collect()
    [System.GC]::WaitForPendingFinalizers()
}}
"""
    with tempfile.NamedTemporaryFile('w', suffix='.ps1', delete=False, encoding='utf-8') as f:
        f.write(ps_script)
        temp_ps1 = f.name

    try:
        cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", temp_ps1]
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(res.stdout)
    except subprocess.CalledProcessError as e:
        print(f"Lỗi khi chạy PowerShell Word COM:\n{e.stderr}\n{e.stdout}", file=sys.stderr)
        raise
    finally:
        if os.path.exists(temp_ps1):
            os.remove(temp_ps1)


def main():
    build_thesis_docx()
    update_word_and_export_pdf()
    print("HOÀN TẤT TOÀN BỘ QUY TRÌNH!")


if __name__ == '__main__':
    main()
