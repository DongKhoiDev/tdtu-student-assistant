import os
import sys
import docx
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
import lxml.etree as ET
import re

sys.stdout.reconfigure(encoding='utf-8')

SOURCE_PATH = r'c:\Users\Dong Khoi Dev\Downloads\ĐỒ ÁN TỐT NGHIỆP FILE CHÍNH_BACKUP.docx'
TARGET_MAIN = r'c:\Users\Dong Khoi Dev\Downloads\ĐỒ ÁN TỐT NGHIỆP FILE CHÍNH.docx'
TARGET_ALT = r'c:\Users\Dong Khoi Dev\Downloads\ĐỒ ÁN TỐT NGHIỆP FILE CHÍNH_CAPNHAT.docx'

XSLT_PATH = r'C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL'
xslt = ET.parse(XSLT_PATH)
transform_mml = ET.XSLT(xslt)

def mathml_to_omml(mathml_str):
    tree = ET.fromstring(mathml_str.strip().encode('utf-8'))
    omml_tree = transform_mml(tree)
    return omml_tree.getroot()

def add_omml_to_paragraph(paragraph, mathml_str):
    omml = mathml_to_omml(mathml_str)
    omath_para = parse_xml(r'<m:oMathPara xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"/>')
    omath_para.append(omml)
    paragraph._p.append(omath_para)

def set_formatted_text(paragraph, text, font_name="Times New Roman", font_size_pt=12):
    paragraph.text = ""
    pattern = re.compile(r'(\*\*[^*]+\*\*|\*[^*]+\*|~[^~]+~|\^[^^]+\^)')
    tokens = pattern.split(text)
    
    for token in tokens:
        if not token:
            continue
        bold = False
        italic = False
        subscript = False
        superscript = False
        content = token
        
        if token.startswith('**') and token.endswith('**'):
            bold = True
            content = token[2:-2]
        elif token.startswith('*') and token.endswith('*'):
            italic = True
            content = token[1:-1]
        elif token.startswith('~') and token.endswith('~'):
            subscript = True
            content = token[1:-1]
        elif token.startswith('^') and token.endswith('^'):
            superscript = True
            content = token[1:-1]
            
        r = paragraph.add_run(content)
        r.font.name = font_name
        r.font.size = Pt(font_size_pt)
        if bold:
            r.bold = True
        if italic:
            r.italic = True
        if subscript:
            r.font.subscript = True
        if superscript:
            r.font.superscript = True
            
        rPr = r._r.get_or_add_rPr()
        rFonts = rPr.xpath('./w:rFonts')
        if not rFonts:
            rFonts_el = parse_xml(r'<w:rFonts %s w:ascii="%s" w:hAnsi="%s" w:cs="%s"/>' % (nsdecls('w'), font_name, font_name, font_name))
            rPr.append(rFonts_el)
        else:
            rFonts[0].set(qn('w:ascii'), font_name)
            rFonts[0].set(qn('w:hAnsi'), font_name)
            rFonts[0].set(qn('w:cs'), font_name)

# MathML templates for Chapter 2 equations
bm25_mml = '''<math xmlns="http://www.w3.org/1998/Math/MathML">
  <mrow>
    <mtext>BM25</mtext><mo stretchy="false">(</mo><mi>D</mi><mo>,</mo><mi>Q</mi><mo stretchy="false">)</mo>
    <mo>=</mo>
    <munderover>
      <mo>&#x2211;</mo>
      <mrow><mi>i</mi><mo>=</mo><mn>1</mn></mrow>
      <mi>n</mi>
    </munderover>
    <mtext>IDF</mtext><mo stretchy="false">(</mo><msub><mi>q</mi><mi>i</mi></msub><mo stretchy="false">)</mo>
    <mo>&#x00B7;</mo>
    <mfrac>
      <mrow>
        <mi>f</mi><mo stretchy="false">(</mo><msub><mi>q</mi><mi>i</mi></msub><mo>,</mo><mi>D</mi><mo stretchy="false">)</mo><mo>&#x00B7;</mo><mo stretchy="false">(</mo><msub><mi>k</mi><mn>1</mn></msub><mo>+</mo><mn>1</mn><mo stretchy="false">)</mo>
      </mrow>
      <mrow>
        <mi>f</mi><mo stretchy="false">(</mo><msub><mi>q</mi><mi>i</mi></msub><mo>,</mo><mi>D</mi><mo stretchy="false">)</mo><mo>+</mo><msub><mi>k</mi><mn>1</mn></msub><mo>&#x00B7;</mo>
        <mfenced open="(" close=")">
          <mrow>
            <mn>1</mn><mo>-</mo><mi>b</mi><mo>+</mo><mi>b</mi><mo>&#x00B7;</mo>
            <mfrac>
              <mrow><mo>|</mo><mi>D</mi><mo>|</mo></mrow>
              <mtext>avgdl</mtext>
            </mfrac>
          </mrow>
        </mfenced>
      </mrow>
    </mfrac>
  </mrow>
</math>'''

idf_mml = '''<math xmlns="http://www.w3.org/1998/Math/MathML">
  <mrow>
    <mtext>với&#160;&#160;</mtext>
    <mtext>IDF</mtext><mo stretchy="false">(</mo><msub><mi>q</mi><mi>i</mi></msub><mo stretchy="false">)</mo>
    <mo>=</mo>
    <mi>ln</mi>
    <mfenced open="(" close=")">
      <mrow>
        <mfrac>
          <mrow><mi>N</mi><mo>-</mo><mi>n</mi><mo stretchy="false">(</mo><msub><mi>q</mi><mi>i</mi></msub><mo stretchy="false">)</mo><mo>+</mo><mn>0.5</mn></mrow>
          <mrow><mi>n</mi><mo stretchy="false">(</mo><msub><mi>q</mi><mi>i</mi></msub><mo stretchy="false">)</mo><mo>+</mo><mn>0.5</mn></mrow>
        </mfrac>
        <mo>+</mo><mn>1</mn>
      </mrow>
    </mfenced>
  </mrow>
</math>'''

rrf_mml = '''<math xmlns="http://www.w3.org/1998/Math/MathML">
  <mrow>
    <mtext>RRF_Score</mtext><mo stretchy="false">(</mo><mi>d</mi><mo>&#x2208;</mo><mi>D</mi><mo stretchy="false">)</mo>
    <mo>=</mo>
    <munder>
      <mo>&#x2211;</mo>
      <mrow><mi>m</mi><mo>&#x2208;</mo><mi>M</mi></mrow>
    </munder>
    <mfrac>
      <msub><mi>w</mi><mi>m</mi></msub>
      <mrow><mi>k</mi><mo>+</mo><msub><mi>r</mi><mi>m</mi></msub><mo stretchy="false">(</mo><mi>d</mi><mo stretchy="false">)</mo></mrow>
    </mfrac>
  </mrow>
</math>'''

cosine_mml = '''<math xmlns="http://www.w3.org/1998/Math/MathML">
  <mrow>
    <mtext>CosineSimilarity</mtext><mo stretchy="false">(</mo><mi>u</mi><mo>,</mo><mi>v</mi><mo stretchy="false">)</mo>
    <mo>=</mo>
    <mfrac>
      <mrow><mi>u</mi><mo>&#x00B7;</mo><mi>v</mi></mrow>
      <mrow><mo>&#x2225;</mo><mi>u</mi><msub><mo>&#x2225;</mo><mn>2</mn></msub><mo>&#x00B7;</mo><mo>&#x2225;</mo><mi>v</mi><msub><mo>&#x2225;</mo><mn>2</mn></msub></mrow>
    </mfrac>
    <mo>=</mo>
    <mfrac>
      <mrow>
        <munderover>
          <mo>&#x2211;</mo>
          <mrow><mi>i</mi><mo>=</mo><mn>1</mn></mrow>
          <mi>d</mi>
        </munderover>
        <msub><mi>u</mi><mi>i</mi></msub><msub><mi>v</mi><mi>i</mi></msub>
      </mrow>
      <mrow>
        <msqrt>
          <munderover>
            <mo>&#x2211;</mo>
            <mrow><mi>i</mi><mo>=</mo><mn>1</mn></mrow>
            <mi>d</mi>
          </munderover>
          <msubsup><mi>u</mi><mi>i</mi><mn>2</mn></msubsup>
        </msqrt>
        <mo>&#x00B7;</mo>
        <msqrt>
          <munderover>
            <mo>&#x2211;</mo>
            <mrow><mi>i</mi><mo>=</mo><mn>1</mn></mrow>
            <mi>d</mi>
          </munderover>
          <msubsup><mi>v</mi><mi>i</mi><mn>2</mn></msubsup>
        </msqrt>
      </mrow>
    </mfrac>
  </mrow>
</math>'''

gpa_mml = '''<math xmlns="http://www.w3.org/1998/Math/MathML">
  <mrow>
    <mtext>GPA</mtext>
    <mo>=</mo>
    <mfrac>
      <mrow>
        <munderover>
          <mo>&#x2211;</mo>
          <mrow><mi>i</mi><mo>=</mo><mn>1</mn></mrow>
          <mi>N</mi>
        </munderover>
        <msub><mi>a</mi><mi>i</mi></msub><mo>&#x00D7;</mo><msub><mi>n</mi><mi>i</mi></msub>
      </mrow>
      <mrow>
        <munderover>
          <mo>&#x2211;</mo>
          <mrow><mi>i</mi><mo>=</mo><mn>1</mn></mrow>
          <mi>N</mi>
        </munderover>
        <msub><mi>n</mi><mi>i</mi></msub>
      </mrow>
    </mfrac>
  </mrow>
</math>'''


def create_page_break_p(doc, target_p):
    p = target_p.insert_paragraph_before("", style='Normal')
    r = p.add_run()
    r.add_break(docx.enum.text.WD_BREAK.PAGE)
    return p

def add_p_before(target_p, text, style_name='Nội dung văn bản', bold_prefix=None, italic_suffix=None, align=None):
    p = target_p.insert_paragraph_before("", style=style_name)
    if align is not None:
        p.alignment = align
        
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.font.name = 'Times New Roman'
        r_pre.bold = True
        
    if text:
        r = p.add_run(text)
        r.font.name = 'Times New Roman'
        
    if italic_suffix:
        r_suf = p.add_run(italic_suffix)
        r_suf.font.name = 'Times New Roman'
        r_suf.italic = True
        
    # Ensure EastAsia / CS fonts are set to Times New Roman
    for run in p.runs:
        rPr = run._r.get_or_add_rPr()
        rFonts = rPr.xpath('./w:rFonts')
        if not rFonts:
            rFonts_el = parse_xml(r'<w:rFonts %s w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>' % nsdecls('w'))
            rPr.append(rFonts_el)
        else:
            rFonts[0].set(qn('w:ascii'), 'Times New Roman')
            rFonts[0].set(qn('w:hAnsi'), 'Times New Roman')
            rFonts[0].set(qn('w:cs'), 'Times New Roman')
    return p

def format_cell(cell, text, font_name="Times New Roman", size_pt=10.5, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.LEFT, bg_color=None):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(text)
    r.font.name = font_name
    r.font.size = Pt(size_pt)
    r.bold = bold
    r.italic = italic
    rPr = r._r.get_or_add_rPr()
    rFonts = rPr.xpath('./w:rFonts')
    if not rFonts:
        rFonts_el = parse_xml(r'<w:rFonts %s w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>' % nsdecls('w'))
        rPr.append(rFonts_el)
    else:
        rFonts[0].set(qn('w:ascii'), 'Times New Roman')
        rFonts[0].set(qn('w:hAnsi'), 'Times New Roman')
        rFonts[0].set(qn('w:cs'), 'Times New Roman')
        
    if bg_color:
        shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{bg_color}"/>')
        cell._tc.get_or_add_tcPr().append(shading)

def set_table_borders(table):
    tblPr = table._tbl.tblPr
    borders = parse_xml(f'''<w:tblBorders {nsdecls("w")}>
        <w:top w:val="single" w:sz="6" w:space="0" w:color="808080"/>
        <w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>
        <w:bottom w:val="single" w:sz="6" w:space="0" w:color="808080"/>
        <w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>
        <w:insideH w:val="single" w:sz="4" w:space="0" w:color="D3D3D3"/>
        <w:insideV w:val="none" w:sz="0" w:space="0" w:color="auto"/>
    </w:tblBorders>''')
    tblPr.append(borders)

print(f"Loading document from: {SOURCE_PATH}")
doc = docx.Document(SOURCE_PATH)

# ==============================================================================
# STEP 1: ADD TÓM TẮT ĐỀ TÀI & ABSTRACT TO FRONT MATTER
# ==============================================================================
print("Step 1: Adding Tóm tắt đề tài and Abstract...")
p70 = None
for idx, p in enumerate(doc.paragraphs[:100]):
    if p._p.xpath('./w:pPr/w:sectPr'):
        if idx + 1 < len(doc.paragraphs) and 'MỤC LỤC' in doc.paragraphs[idx + 1].text:
            p70 = p
            break

if p70 is not None:
    create_page_break_p(doc, p70)
    
    add_p_before(p70, "TÓM TẮT ĐỀ TÀI", style_name="Tiêu đề các trang mở đầu", align=WD_ALIGN_PARAGRAPH.CENTER)
    add_p_before(p70, "", style_name="Nội dung văn bản")
    
    add_p_before(
        p70,
        "Tra cứu quy chế đào tạo, quy định học vụ và công tác sinh viên là nhu cầu thiết yếu thường nhật của hơn 26.000 người học tại Trường Đại học Tôn Đức Thắng (TDTU). Tuy nhiên, phương thức tiếp cận hiện nay chủ yếu dựa vào việc duyệt tìm thủ công qua danh mục tệp PDF tĩnh, gây khó khăn cho sinh viên trong quá trình đối chiếu văn bản và tạo áp lực tư vấn lớn lên các phòng ban chức năng.",
        style_name="Nội dung văn bản"
    )
    add_p_before(
        p70,
        "Đồ án nghiên cứu, thiết kế và phát triển Hệ thống trợ lý ảo hỏi - đáp tự động về Quy định Học vụ và Quy chế Công tác Sinh viên TDTU (TDTU Student Assistant) dựa trên sự kết hợp giữa Mô hình ngôn ngữ lớn (Large Language Model - LLM), kỹ thuật Tạo sinh tăng cường truy xuất (Retrieval-Augmented Generation - RAG) và Kiến trúc lai Neuro-Symbolic. Các kết quả nghiên cứu và đóng góp chính của đồ án gồm:",
        style_name="Nội dung văn bản"
    )
    
    tt_contributions = [
        "1. Xây dựng Data Pipeline và Bộ dữ liệu Chuẩn hóa TDTU-Student-QA: Thu thập và tiền xử lý 32 văn bản quy chế hiện hành của Nhà trường thành 621 phân đoạn tri thức (chunks) có cấu trúc pháp lý (Chương/Điều/Khoản). Xây dựng bộ dữ liệu benchmark chuyên biệt gồm 1.500 cặp câu hỏi - câu trả lời chất lượng cao, bao phủ 7 chuyên đề nghiệp vụ học vụ và các câu hỏi ngoài miền (Out-of-Domain - OOD).",
        "2. Kỹ thuật Tinh chỉnh thích nghi miền (Domain Adaptation Fine-tuning): Ứng dụng kỹ thuật QLoRA (Quantized Low-Rank Adaptation 4-bit) trên mô hình nền tảng Qwen2.5-7B-Instruct nhằm thích ứng với văn phong hành chính học vụ TDTU, nâng cao khả năng định tuyến thẩm quyền giải quyết chính xác đến các đơn vị phụ trách (Phòng Đại học, Phòng Công tác học sinh - sinh viên, Phòng Tài chính).",
        "3. Mô-đun Tìm kiếm lai (Hybrid Search: Dense + BM25Okapi qua RRF): Kết hợp khả năng hiểu ngữ nghĩa sâu của mô hình vietnamese-bi-encoder với độ chính xác từ khóa số hiệu điều khoản của BM25Okapi thông qua giải thuật Reciprocal Rank Fusion (k = 60). Phương pháp đạt Document Hit Rate 95,50% và MRR@4 đạt 0,5542, giải quyết hiệu quả sự chênh lệch từ vựng (lexical gap) trong văn bản quy chế.",
        "4. Kiến trúc Neuro-Symbolic Rule Engine và Tầng kiểm soát biên dữ liệu: Tách biệt các bài toán tính toán học vụ tất định (xét hạ bậc tốt nghiệp theo tỷ lệ 5% học lại, tính điểm trung bình tích lũy hệ 4 theo Điều 24, xét học bổng khuyến khích học tập, cảnh báo học tập) sang bộ máy quy tắc tĩnh, kết hợp tầng kiểm soát biên dữ liệu dị thường (Anomaly Guard) và bộ lọc đánh chặn ngoài miền (Fast-Path OOD). Cơ chế này triệt tiêu hoàn toàn hiện tượng ảo giác số học của mô hình ngôn ngữ lớn và giảm thời gian phản hồi từ 22 giây xuống dưới 100 ms.",
        "5. Ứng dụng Web hoàn chỉnh: Triển khai dịch vụ API hiệu năng cao với FastAPI (hỗ trợ truyền phát luồng Server-Sent Events - SSE) và giao diện người dùng React 19 + TypeScript, tích hợp bộ hiển thị công thức toán học KaTeX cùng chức năng xem trước tài liệu PDF thông minh với khả năng tự động mở đúng trang văn bản gốc."
    ]
    for c in tt_contributions:
        add_p_before(p70, c, style_name="Nội dung văn bản")
        
    add_p_before(
        p70,
        "",
        style_name="Nội dung văn bản",
        bold_prefix="Từ khóa: ",
        italic_suffix="Retrieval-Augmented Generation (RAG), Mô hình ngôn ngữ lớn (LLM), Tinh chỉnh QLoRA, Tìm kiếm lai (Hybrid Search), Reciprocal Rank Fusion (RRF), Neuro-Symbolic, Rule Engine, Quy chế đào tạo TDTU."
    )
    
    create_page_break_p(doc, p70)
    
    add_p_before(p70, "ABSTRACT", style_name="Tiêu đề các trang mở đầu", align=WD_ALIGN_PARAGRAPH.CENTER)
    add_p_before(p70, "", style_name="Nội dung văn bản")
    
    add_p_before(
        p70,
        "Inquiring about academic regulations, training policies, and student affairs is an essential daily need for over 26,000 students at Ton Duc Thang University (TDTU). However, the current approach relies primarily on manual navigation through static PDF documents on traditional portal directories, which poses substantial difficulties for students in cross-referencing legal clauses and creates heavy administrative workloads for university departments.",
        style_name="Nội dung văn bản"
    )
    add_p_before(
        p70,
        "This graduation thesis researches, designs, and implements the TDTU Student Assistant: An Automated Question Answering System for Academic Regulations and Student Affairs based on the synergy of Large Language Models (LLMs), Retrieval-Augmented Generation (RAG), and a Neuro-Symbolic Hybrid Architecture. The primary academic and practical contributions include:",
        style_name="Nội dung văn bản"
    )
    
    abs_contributions = [
        "1. Automated Data Pipeline and Benchmark Dataset (TDTU-Student-QA): Collecting and processing 32 official university regulatory documents into 621 structured semantic chunks. Developing a comprehensive benchmark dataset consisting of 1,500 high-quality question-answer pairs covering 7 major administrative domains and Out-of-Domain (OOD) queries.",
        "2. Domain Adaptation via QLoRA Fine-tuning: Applying 4-bit Quantized Low-Rank Adaptation (QLoRA) on the Qwen2.5 foundation model to internalize TDTU academic administrative style and routing capabilities to relevant university departments (Department of Undergraduate Studies, Department of Student Affairs, Department of Finance).",
        "3. Advanced Hybrid Search (Dense + BM25Okapi with RRF): Fusing semantic representations from vietnamese-bi-encoder with lexical precision from BM25Okapi using Reciprocal Rank Fusion (k = 60). The hybrid retriever achieves a 95.50% Document Hit Rate and an MRR@4 of 0.5542, effectively bridging the lexical gap in legal document retrieval.",
        "4. Neuro-Symbolic Rule Engine and Input Boundary Guard: Offloading deterministic quantitative evaluations (5% graduation downgrade threshold, semester GPA calculation, academic scholarship criteria, academic warning tiers) to a dedicated rule engine coupled with an input anomaly validation guard and a fast-path OOD filter. This guarantees 100% mathematical precision, completely eliminating LLM arithmetic hallucinations and reducing query latency from 22 seconds to under 100 ms.",
        "5. Full-Stack Application Deployment: Engineering a high-throughput API server with FastAPI supporting Server-Sent Events (SSE) streaming and an interactive web interface built with React 19 and TypeScript, featuring LaTeX formula rendering and an intelligent PDF preview modal with automated page-level deep linking."
    ]
    for c in abs_contributions:
        add_p_before(p70, c, style_name="Nội dung văn bản")
        
    add_p_before(
        p70,
        "",
        style_name="Nội dung văn bản",
        bold_prefix="Keywords: ",
        italic_suffix="Retrieval-Augmented Generation (RAG), Large Language Models (LLM), QLoRA Fine-tuning, Hybrid Search, Reciprocal Rank Fusion (RRF), Neuro-Symbolic Rule Engine, Academic Regulation QA."
    )
    
    create_page_break_p(doc, p70)
    print("  -> Step 1 completed successfully.")

# ==============================================================================
# STEP 2: UPDATE TABLE 0 (DANH MỤC CÁC CHỮ VIẾT TẮT)
# ==============================================================================
print("Step 2: Updating Table 0...")
abbreviations = [
    ("API", "Application Programming Interface (Giao diện lập trình ứng dụng)"),
    ("BERT", "Bidirectional Encoder Representations from Transformers"),
    ("BKAI", "Trung tâm Nghiên cứu Quốc tế về Trí tuệ Nhân tạo - ĐHBK Hà Nội"),
    ("BLEU", "Bilingual Evaluation Understudy (Chỉ số đánh giá độ tương đồng văn bản)"),
    ("BM25", "Best Matching 25 (Thuật toán truy xuất văn bản thưa dựa trên TF-IDF)"),
    ("CTĐT", "Chương trình đào tạo"),
    ("CTSV", "Công tác sinh viên"),
    ("CUDA", "Compute Unified Device Architecture"),
    ("ĐRL", "Điểm rèn luyện"),
    ("ĐTBHK", "Điểm trung bình học kỳ"),
    ("ĐTBTL", "Điểm trung bình tích lũy toàn khóa"),
    ("GPA", "Grade Point Average (Điểm trung bình học tập)"),
    ("GPU", "Graphics Processing Unit (Bộ xử lý đồ họa)"),
    ("JSON", "JavaScript Object Notation"),
    ("LLM", "Large Language Model (Mô hình ngôn ngữ lớn)"),
    ("MRR", "Mean Reciprocal Rank (Nghịch đảo thứ hạng trung bình)"),
    ("NFC", "Normalization Form C (Chuẩn hóa ký tự Unicode)"),
    ("NLP", "Natural Language Processing (Xử lý ngôn ngữ tự nhiên)"),
    ("OOD", "Out-of-Domain (Ngoài phạm vi miền tri thức)"),
    ("PDF", "Portable Document Format"),
    ("QA", "Question Answering (Hỏi đáp tự động)"),
    ("QLoRA", "Quantized Low-Rank Adaptation (Kỹ thuật tinh chỉnh tham số lượng tử hóa)"),
    ("RAG", "Retrieval-Augmented Generation (Tạo sinh có tăng cường truy xuất)"),
    ("ROUGE", "Recall-Oriented Understudy for Gisting Evaluation"),
    ("RRF", "Reciprocal Rank Fusion (Thuật toán hợp nhất thứ hạng tương hỗ)"),
    ("SHA-1", "Secure Hash Algorithm 1 (Giải thuật băm an toàn)"),
    ("SLM", "Small Language Model (Mô hình ngôn ngữ nhỏ gọn)"),
    ("SSE", "Server-Sent Events (Truyền phát luồng dữ liệu một chiều từ máy chủ)"),
    ("TDTU", "Trường Đại học Tôn Đức Thắng"),
    ("TF-IDF", "Term Frequency - Inverse Document Frequency"),
    ("UI/UX", "User Interface / User Experience (Giao diện và trải nghiệm người dùng)"),
    ("VRAM", "Video Random Access Memory (Bộ nhớ đồ họa)"),
]

t0 = doc.tables[0]
while len(t0.rows) > 1:
    t0._tbl.remove(t0.rows[-1]._tr)

for abbr, desc in abbreviations:
    row = t0.add_row()
    format_cell(row.cells[0], abbr, font_name="Times New Roman", size_pt=12, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT)
    format_cell(row.cells[1], desc, font_name="Times New Roman", size_pt=12, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT)
set_table_borders(t0)
print(f"  -> Step 2 completed: {len(abbreviations)} terms updated.")

# ==============================================================================
# STEP 3: UPDATE SECTION 1.3
# ==============================================================================
print("Step 3: Updating Section 1.3...")
for i, p in enumerate(doc.paragraphs):
    if p.style.name == 'Heading 2' and 'Cấu trúc đồ án' in p.text:
        doc.paragraphs[i + 1].text = "Phần còn lại của báo cáo được tổ chức thành các chương như sau:"
        doc.paragraphs[i + 2].text = "•  Chương 2 - Kiến thức nền tảng: trình bày các công trình liên quan và cơ sở lý thuyết về mô hình ngôn ngữ lớn (LLM), kỹ thuật Tạo sinh tăng cường truy xuất (RAG), tìm kiếm lai BM25 kết hợp vector embedding qua giải thuật RRF, kỹ thuật tinh chỉnh QLoRA và kiến trúc Neuro-Symbolic."
        doc.paragraphs[i + 3].text = "•  Chương 3 - Phương pháp đề xuất: trình bày kiến trúc tổng quát của hệ thống TDTU Student Assistant và chi tiết các mô-đun: thu thập và tiền xử lý dữ liệu quy chế, chiến lược phân đoạn văn bản theo cấu trúc pháp lý, vector hóa và lưu trữ, mô-đun tìm kiếm lai RAG Core, bộ máy quy tắc học vụ Rule Engine kết hợp tầng kiểm soát dị thường, cùng thiết kế API Server và giao diện người dùng Web."
        doc.paragraphs[i + 4].text = "•  Chương 4 - Thực nghiệm và Đánh giá kết quả: trình bày môi trường thực nghiệm, bộ benchmark TDTU-Student-QA, quy trình huấn luyện QLoRA, kết quả đánh giá mô-đun truy xuất, phân tích định lượng và định tính đối sánh 4 cấu hình qua các tình huống kiểm thử điển hình, cùng thảo luận chuyên sâu."
        doc.paragraphs[i + 5].text = "•  Chương 5 - Kết luận và hướng phát triển: tổng kết các kết quả đạt được của đồ án, chỉ ra những hạn chế còn tồn tại và đề xuất định hướng nghiên cứu, phát triển trong tương lai."
        doc.paragraphs[i + 6].text = ""
        break

# ==============================================================================
# STEP 4: UPDATE CHAPTER 2 FORMULAS & SYMBOLS
# ==============================================================================
print("Step 4: Updating Chapter 2 formulas...")
for i, p in enumerate(doc.paragraphs):
    if p.style.name == 'Heading 3' and 'Retrieval-Augmented Generation (RAG)' in p.text:
        doc.paragraphs[i+1].text = (
            "RAG là kiến trúc kết hợp giữa một mô-đun truy xuất thông tin (Retriever) và một mô hình sinh ngôn ngữ tự nhiên (Generator). "
            "Thay vì chỉ dựa vào tri thức tĩnh được lưu trữ trong trọng số của mô hình (parametric memory), RAG bổ sung tri thức động bằng "
            "cách truy xuất các đoạn văn bản liên quan từ kho dữ liệu bên ngoài (non-parametric memory) và ghép nối vào ngữ cảnh đầu vào (prompt) "
            "của mô hình sinh. Về mặt xác suất thống kê, phân phối xác suất sinh chuỗi câu trả lời y = (y1, y2, ..., yT) với câu hỏi đầu vào x "
            "được biểu diễn dưới dạng xác suất đồng thời cận biên hóa qua tập hợp các đoạn tài liệu ngữ cảnh z thuộc top-k được truy xuất:"
        )
        if i+2 < len(doc.paragraphs) and not doc.paragraphs[i+2].text.strip():
            doc.paragraphs[i+2].text = (
                "P(y|x) = ∑_{z ∈ top-k} P(z|x) ∏_{t=1}^T P(y_t | x, z, y_{<t})\n"
                "Trong đó: P(z|x) là xác suất truy xuất tài liệu z từ kho tri thức quy chế dựa trên câu hỏi x; "
                "và P(y_t | x, z, y_{<t}) là xác suất sinh token thứ t có điều kiện trên ngữ cảnh câu hỏi x, văn bản trích xuất z và các token đã sinh y_{<t}."
            )
            doc.paragraphs[i+2].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        break

for i, p in enumerate(doc.paragraphs):
    if p.style.name == 'Heading 3' and 'Mô hình ngôn ngữ lớn' in p.text:
        for j in range(i, i+8):
            if 'Đối với giai đoạn thích nghi miền' in doc.paragraphs[j].text:
                set_formatted_text(
                    doc.paragraphs[j],
                    "Đối với giai đoạn thích nghi miền (Domain Adaptation), nhóm ứng dụng kỹ thuật fine-tuning QLoRA trên nền tảng điện toán đám mây GPU Tesla T4 (16GB VRAM) với thư viện Unsloth. "
                    "Kỹ thuật này cố định mô hình nén ở định dạng 4-bit NormalFloat (NF4) và chỉ cập nhật ma trận thích ứng bậc thấp. "
                    "Về mặt toán học, trọng số sau thích ứng được biểu diễn bởi: *W* = dequantize(*c*~1~, *c*~2~, *W*^NF4^) + (*α*/*r*) · (*A* · *B*), "
                    "trong đó *W*^NF4^ là trọng số nén 4-bit, *c*~1~ và *c*~2~ là các hằng số lượng tử hóa kép (Double Quantization), *A* ∈ ℝ^*d*×*r*^ và *B* ∈ ℝ^*r*×*k*^ "
                    "là các ma trận thích ứng bậc thấp với hạng *r* ≪ min(*d*, *k*), và *α* là hệ số tỷ lệ. Kỹ thuật này giúp tiết kiệm hơn 70% bộ nhớ GPU so với "
                    "phương pháp fine-tune toàn phần (Full Fine-tuning), rút ngắn thời gian huấn luyện xuống dưới 40 phút mà vẫn bảo toàn đầy đủ năng lực ngôn ngữ tổng quát của mô hình gốc."
                )
                break
        break

for i, p in enumerate(doc.paragraphs):
    if p.style.name == 'Heading 3' and 'Vector Embedding và độ tương đồng ngữ nghĩa' in p.text:
        doc.paragraphs[i+1].text = (
            "Embedding là kỹ thuật biểu diễn văn bản (từ, câu, đoạn văn) dưới dạng vector số thực trong không gian nhiều chiều (d chiều), sao cho các đơn vị văn bản có ngữ nghĩa tương đồng sẽ nằm gần nhau trong không gian đó. "
            "Độ tương đồng giữa hai vector embedding u và v được xác định thông qua độ tương đồng Cosine:"
        )
        p_target = doc.paragraphs[i+2]
        p_cos = p_target.insert_paragraph_before("", style='Nội dung văn bản')
        p_cos.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cos.paragraph_format.space_before = Pt(6)
        p_cos.paragraph_format.space_after = Pt(6)
        add_omml_to_paragraph(p_cos, cosine_mml)
        
        p_cos_after = p_target.insert_paragraph_before("", style='Nội dung văn bản')
        p_cos_after.text = (
            "Giá trị độ tương đồng nằm trong khoảng [-1; 1], trong đó giá trị càng tiệm cận 1 thể hiện hai đoạn văn bản càng tương đồng chặt chẽ về mặt ngữ nghĩa. "
            "Đây là nền tảng để thực hiện tìm kiếm ngữ nghĩa sâu (semantic search) thay vì chỉ tìm kiếm theo từ khoá bề mặt truyền thống."
        )
        for r in p_cos_after.runs:
            r.font.name = 'Times New Roman'
        break

for i, p in enumerate(doc.paragraphs):
    if p.style.name == 'Heading 3' and 'Thuật toán truy xuất thưa BM25 và Hybrid Search' in p.text:
        doc.paragraphs[i+3].text = (
            "Thuật toán BM25 (Best Matching 25), đặc biệt là biến thể BM25Okapi, là phương pháp truy xuất thưa (Sparse Retrieval) dựa trên thống kê tần suất xuất hiện của từ (Term Frequency - TF) "
            "kết hợp với nghịch đảo tần suất xuất hiện trong tập văn bản (Inverse Document Frequency - IDF) và hiệu chỉnh theo độ dài của tài liệu:"
        )
        p_bm25 = doc.paragraphs[i+4]
        p_bm25.text = ""
        p_bm25.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_bm25.paragraph_format.space_before = Pt(6)
        p_bm25.paragraph_format.space_after = Pt(6)
        add_omml_to_paragraph(p_bm25, bm25_mml)
        add_omml_to_paragraph(p_bm25, idf_mml)
        
        set_formatted_text(
            doc.paragraphs[i+5],
            "Trong đó: *f*(*q*~i~, *D*) là tần suất xuất hiện của từ truy vấn *q*~i~ trong tài liệu *D*; |*D*| là độ dài (tổng số từ) của tài liệu *D*; "
            "*avgdl* là độ dài trung bình của các tài liệu trong toàn bộ tập ngữ liệu; *N* là tổng số lượng tài liệu quy chế; *n*(*q*~i~) là số lượng tài liệu chứa từ *q*~i~; "
            "*k*~1~ và *b* là các siêu tham số hiệu chuẩn tự do (nghiên cứu thiết lập *k*~1~ = 1,5 và *b* = 0,75 theo chuẩn thực nghiệm quốc tế)."
        )
        
        doc.paragraphs[i+7].text = (
            "Kỹ thuật Hybrid Search kết hợp ưu điểm của cả hai phương pháp: khả năng hiểu ngữ nghĩa khái quát của Dense Retrieval và độ chính xác đối với từ khóa pháp lý của BM25. "
            "Để dung hòa và hợp nhất thứ hạng giữa hai không gian điểm số có thang đo khác nhau, thuật toán Reciprocal Rank Fusion (RRF) được áp dụng:"
        )
        p_rrf = doc.paragraphs[i+8]
        p_rrf.text = ""
        p_rrf.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_rrf.paragraph_format.space_before = Pt(6)
        p_rrf.paragraph_format.space_after = Pt(6)
        add_omml_to_paragraph(p_rrf, rrf_mml)
        
        if i+9 < len(doc.paragraphs):
            set_formatted_text(
                doc.paragraphs[i+9],
                "với *M* = {Dense, BM25}, *k* là hằng số làm mượt xếp hạng (chuẩn quốc tế chọn *k* = 60), *r*~m~(*d*) là thứ hạng vị trí của tài liệu *d* trong danh sách trả về của phương pháp *m*, "
                "và *w*~m~ là trọng số đóng góp của từng mô-đun (mặc định thiết lập *w*~dense~ = *w*~bm25~ = 1,0)."
            )
        break

for i, p in enumerate(doc.paragraphs):
    if p.style.name == 'Heading 3' and 'Kiến trúc Neuro-Symbolic và Hệ thống quy tắc học vụ' in p.text:
        set_formatted_text(
            doc.paragraphs[i+3],
            "Kiến trúc Neuro-Symbolic kết hợp giữa Neuro (LLM) và Symbolic (Rule Engine). Trong đó, các quy tắc nghiệp vụ học vụ được mô hình hóa thành các hàm logic tất định. "
            "Hệ thống mô hình hóa quá trình ra quyết định theo hàm phân định luồng xử lý: "
            "*f*(*x*) = RuleEngine(*x*) khi *f*~route~(*x*) = Deterministic (truy vấn tính toán định lượng); và *f*(*x*) = LLM(*x*, RAG(*x*)) khi *f*~route~(*x*) = Generative (truy vấn giải thích quy định chung). "
            "Bộ máy Rule Engine xử lý các phép toán số học, thẩm định điều kiện tiên quyết và đưa ra kết luận chuẩn xác, sau đó cung cấp kết quả này vào ngữ cảnh để mô hình ngôn ngữ lớn đóng vai trò trình bày, diễn đạt câu trả lời một cách tự nhiên và minh bạch cho người học."
        )
        break

# ==============================================================================
# STEP 5: UPDATE CHAPTER 3 (RULE ENGINE & ANOMALY GUARD)
# ==============================================================================
print("Step 5: Updating Chapter 3...")
for i, p in enumerate(doc.paragraphs):
    if p.style.name == 'Heading 3' and 'Rule Engine và Context Injection' in p.text:
        for j in range(i, i+15):
            if 'Triển khai 5 nghiệp vụ' in doc.paragraphs[j].text or 'Triển khai 6 nghiệp vụ' in doc.paragraphs[j].text:
                doc.paragraphs[j].text = "Triển khai 6 nghiệp vụ học vụ tất định 100%:"
                p_renluyen = doc.paragraphs[j + 5]
                # Insert Rule 6 after p_renluyen using add_p_before on next paragraph
                p_next = doc.paragraphs[j + 6]
                p_rule6 = p_next.insert_paragraph_before("", style="Nội dung văn bản")
                set_formatted_text(
                    p_rule6,
                    "**6. Tính điểm trung bình tích lũy (GPA) và xếp loại tốt nghiệp (Điều 24 & Điều 31 Quy chế đào tạo 2021):** "
                    "Tự động tính toán điểm trung bình tích lũy theo công thức:"
                )
                
                p_gpa_eq = p_next.insert_paragraph_before("", style="Nội dung văn bản")
                p_gpa_eq.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_gpa_eq.paragraph_format.space_before = Pt(4)
                p_gpa_eq.paragraph_format.space_after = Pt(4)
                add_omml_to_paragraph(p_gpa_eq, gpa_mml)
                
                p_rule6_exp = p_next.insert_paragraph_before("", style="Nội dung văn bản")
                set_formatted_text(
                    p_rule6_exp,
                    "trong đó: *a*~i~ là điểm học phần quy đổi theo thang 4 hoặc thang 10, *n*~i~ là số tín chỉ của học phần thứ *i*. "
                    "Hệ thống hỗ trợ barem quy đổi điểm chữ chính thức (A+, A, B+, B, C+, C, D+, D, F) và tự động xác định hạng tốt nghiệp (Xuất sắc, Giỏi, Khá, Trung bình)."
                )
                add_p_before(
                    p_next,
                    "•  Cơ chế Direct Rule Streaming: Đối với các truy vấn tính toán học vụ định lượng thuần túy, hệ thống chuyển thẳng kết quả tính toán định lượng đến giao diện người dùng qua luồng SSE trong thời gian dưới 100 ms mà không phải chuyển qua mô hình sinh ngôn ngữ, qua đó triệt tiêu hoàn toàn khả năng phát sinh sai số tính toán.",
                    style_name="Nội dung văn bản"
                )
                break
        break

for i, p in enumerate(doc.paragraphs):
    if p.style.name == 'Heading 3' and 'Cross-Domain Filtering và Anti-Hallucination Prompting' in p.text:
        p_target = doc.paragraphs[i+2]
        add_p_before(
            p_target,
            "Tầng kiểm soát biên dữ liệu dị thường (Anomaly Guard): Thiết lập chốt chặn kiểm tra ràng buộc biên số học trước khi xử lý: điểm GPA phải thỏa mãn 0,0 ≤ GPA ≤ 10,0 (thang 10) hoặc 0,0 ≤ GPA ≤ 4,0 (thang 4); số tín chỉ học lại n ≥ 0 và không vượt quá tổng số tín chỉ; điểm rèn luyện 0 ≤ ĐRL ≤ 100. Khi phát hiện giá trị bất thường, hệ thống cảnh báo và từ chối xử lý, ngăn chặn nguy cơ tấn công dữ liệu đối kháng (adversarial input).",
            style_name="Nội dung văn bản"
        )
        add_p_before(
            p_target,
            "Bộ lọc Đánh chặn Ngoài miền siêu tốc (Fast-Path OOD Interception): Tự động nhận diện các chủ đề hoàn toàn không thuộc thẩm quyền quy chế đào tạo TDTU (như tính thuế thu nhập cá nhân, tiền lương doanh nghiệp, giải toán đại số tổng quát, tư vấn y tế) bằng bộ quy tắc regex và từ khóa trọng số cao, lập tức trả về thông báo từ chối an toàn trong thời gian dưới 50 ms với 0 tài liệu đính kèm, bảo vệ tài nguyên tính toán và ngăn ngừa hiện tượng ảo giác trích dẫn chéo.",
            style_name="Nội dung văn bản"
        )
        break

# ==============================================================================
# STEP 5.5: UPDATE TABLE 6 & PARAGRAPH 414 (BENCHMARK 4 CONFIGS METRICS)
# ==============================================================================
# Update Table 1 & Paragraphs 350, 420 with exact chunk and test counts
for p in doc.paragraphs:
    if '316 chunks (50,9%) là Semantic Chunks' in p.text:
        p.text = 'Dữ liệu đầu vào gồm 32 văn bản PDF quy chế/quy định của TDTU (xem danh mục tại mục 3.2). Sau khi qua Data Pipeline, dữ liệu được chuyển thành 621 chunks, trong đó 316 chunks (50,9%) là Semantic Chunks trích xuất từ các văn bản có cấu trúc pháp lý rõ ràng (Chương/Điều/Khoản), 43 chunks (6,9%) là Semantic Overlap Chunks phân đoạn gối đầu theo ranh giới câu khi Điều/Khoản vượt ngưỡng 1.200 ký tự, và 262 chunks (42,2%) là Fixed-size Chunks trích xuất từ các phụ lục, hướng dẫn, thông báo không có cấu trúc rõ ràng.'
        p.style = doc.styles['Nội dung văn bản']
    elif 'bao gồm 199 câu hỏi nghiệp vụ trong miền và 26 câu hỏi ngoài miền' in p.text:
        p.text = 'Để có cái nhìn khách quan và toàn diện nhất, toàn bộ 225 câu hỏi trong tập Test (bao gồm 200 câu hỏi nghiệp vụ trong miền và 25 câu hỏi ngoài miền) đã được đưa qua lần lượt 4 cấu hình A, B, C, D. Bảng tổng hợp chi tiết các chỉ số đánh giá cốt lõi:'
        p.style = doc.styles['Nội dung văn bản']

if len(doc.tables) > 1 and 'Semantic Chunks' in doc.tables[1].rows[5].cells[0].text:
    format_cell(doc.tables[1].rows[6].cells[1], '262 chunks (42.2%)', size_pt=9.5, align=WD_ALIGN_PARAGRAPH.CENTER)

print("Step 5.5: Updating Table 6 and discussion metrics...")
if len(doc.tables) > 6:
    t6 = doc.tables[6]
    if 'BLEU' in t6.rows[0].cells[3].text:
        format_cell(t6.rows[0].cells[8], "Chunk Hit Rate", size_pt=9.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, bg_color="D9D9D9")
        format_cell(t6.rows[0].cells[9], "Độ trễ TB (Local / A100)", size_pt=9.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, bg_color="D9D9D9")
        # Row 1 (Config A):
        format_cell(t6.rows[1].cells[9], "31,0s (local)\n1,42s (A100)", size_pt=9.0, align=WD_ALIGN_PARAGRAPH.CENTER)
        # Row 2 (Config B):
        format_cell(t6.rows[2].cells[3], "0,0839", size_pt=9.5, align=WD_ALIGN_PARAGRAPH.CENTER)
        format_cell(t6.rows[2].cells[4], "0,4934", size_pt=9.5, align=WD_ALIGN_PARAGRAPH.CENTER)
        format_cell(t6.rows[2].cells[5], "0,3168", size_pt=9.5, align=WD_ALIGN_PARAGRAPH.CENTER)
        format_cell(t6.rows[2].cells[6], "0,7007", size_pt=9.5, align=WD_ALIGN_PARAGRAPH.CENTER)
        format_cell(t6.rows[2].cells[7], "44,61%", size_pt=9.5, align=WD_ALIGN_PARAGRAPH.CENTER)
        format_cell(t6.rows[2].cells[8], "69,00%", size_pt=9.5, align=WD_ALIGN_PARAGRAPH.CENTER)
        format_cell(t6.rows[2].cells[9], "29,2s (local)\n2,35s (A100)", size_pt=9.0, align=WD_ALIGN_PARAGRAPH.CENTER)
        # Row 3 (Config C):
        format_cell(t6.rows[3].cells[9], "23,6s (local)\n1,08s (A100)", size_pt=9.0, align=WD_ALIGN_PARAGRAPH.CENTER)
        # Row 4 (Config D):
        format_cell(t6.rows[4].cells[3], "0,3675", size_pt=9.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        format_cell(t6.rows[4].cells[4], "0,7421", size_pt=9.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        format_cell(t6.rows[4].cells[5], "0,5811", size_pt=9.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        format_cell(t6.rows[4].cells[6], "0,8190", size_pt=9.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        format_cell(t6.rows[4].cells[7], "60,74%", size_pt=9.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        format_cell(t6.rows[4].cells[8], "69,00%", size_pt=9.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        format_cell(t6.rows[4].cells[9], "17,9s (local)\n1,35s (A100)", size_pt=9.0, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        print("  -> Table 6 updated with latest benchmark metrics and A100 latency.")

# Update paragraph discussion on Config D and Latency
for p in doc.paragraphs:
    if 'Config D đạt điểm BERTScore F1 cao' in p.text:
        p.text = "Config D đạt điểm BERTScore F1 cao (0,8190), ROUGE-L đạt 0,5811, BLEU-4 đạt 0,3675 và Keyword Coverage đạt 60,74%. Điểm số này phản ánh mô hình không chỉ tái hiện văn phong hành chính mà còn tích hợp chính xác các dữ kiện từ văn bản trích xuất thời gian thực."
        p.style = doc.styles['Nội dung văn bản']
        print("  -> Paragraph 414 updated with latest benchmark metrics.")
        break

for i, p in enumerate(doc.paragraphs):
    if 'thời gian phản hồi trung bình nhanh nhất trong cả 4 cấu hình' in p.text:
        p.text = "Trên môi trường máy trạm nội bộ (CPU / GTX 1650 4GB): Config D đạt thời gian phản hồi trung bình nhanh nhất trong cả 4 cấu hình: 17.856 ms (~17,9 giây), nhanh hơn 42,4% so với Config A (30.995 ms ~ 31,0 giây) và Config B (29.247 ms ~ 29,2 giây). Đặc biệt khi triển khai trên cụm máy chủ đám mây GPU NVIDIA A100 (40GB VRAM), toàn bộ chu trình truy xuất Hybrid Search và sinh câu trả lời của Config D bứt phá thần tốc xuống chỉ còn 1.348 ms (~1,35 giây/câu), và Config B đạt 2.351 ms (~2,35 giây), nhanh hơn từ 13 đến 22 lần so với máy trạm nội bộ, hoàn toàn đáp ứng tiêu chuẩn phản hồi tức thì cho trải nghiệm hỏi đáp học vụ của sinh viên."
        p.style = doc.styles['Nội dung văn bản']
        if i + 1 < len(doc.paragraphs) and 'Nguyên nhân kỹ thuật' in doc.paragraphs[i+1].text:
            doc.paragraphs[i+1].text = "Nguyên nhân kỹ thuật: Khi mô hình ngôn ngữ đã được fine-tune nắm vững kiến thức miền kết hợp với ngữ cảnh RAG rõ ràng, mô hình nhanh chóng định vị câu trả lời và kết thúc câu (sinh ký tự kết thúc <|im_end|>) ngắn gọn, đúng trọng tâm pháp lý (~100 - 150 tokens). Ngược lại, mô hình Base (Config A và B) do không có kiến thức miền nên thường xuyên sinh văn bản lan man, dài dòng giải thích chung chung (~300 - 500 tokens), dẫn đến thời gian sinh token kéo dài gấp hơn 2 lần. Cùng với đó, băng thông bộ nhớ cực lớn của card NVIDIA A100 (1.555 GB/s HBM2) giúp tốc độ sinh token đạt trên 100 tokens/giây, triệt tiêu hoàn toàn độ trễ chờ đợi."
            doc.paragraphs[i+1].style = doc.styles['Nội dung văn bản']
        print("  -> Latency discussion paragraphs updated with A100 GPU speedup.")
        break

def add_word_figure_caption(target_p, chapter_num, seq_num, title):
    p = target_p.insert_paragraph_before("", style='Caption')
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = p.add_run("Hình ")
    r1.font.name = "Times New Roman"
    
    fld1 = parse_xml(r'<w:fldSimple %s w:instr=" STYLEREF 1 \s "><w:r><w:rPr><w:noProof/></w:rPr><w:t>%d</w:t></w:r></w:fldSimple>' % (nsdecls('w'), chapter_num))
    p._p.append(fld1)
    
    r2 = p.add_run(".")
    r2.font.name = "Times New Roman"
    
    fld2 = parse_xml(r'<w:fldSimple %s w:instr=" SEQ Hình \* ARABIC \s 1 "><w:r><w:rPr><w:noProof/></w:rPr><w:t>%d</w:t></w:r></w:fldSimple>' % (nsdecls('w'), seq_num))
    p._p.append(fld2)
    
    r3 = p.add_run(f": {title}")
    r3.font.name = "Times New Roman"
    return p

# Insert Figure 4.9 (Recall@4 Comparison) right after Figure 4.8
for i, p in enumerate(doc.paragraphs):
    if i > 200 and 'Biểu đồ độ bao phủ từ khóa quan trọng' in p.text:
        p_target_fig = doc.paragraphs[i + 2] if i + 2 < len(doc.paragraphs) else doc.paragraphs[i + 1]
        
        p_img_recall = p_target_fig.insert_paragraph_before()
        p_img_recall.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p_img_recall.add_run()
        run.add_picture('docs/evaluation/figures/recall_at_4_comparison.png', width=Inches(5.5))
        
        add_word_figure_caption(p_target_fig, 4, 9, "Biểu đồ tỷ lệ bao phủ đoạn văn bản chuẩn (Recall@4) giữa các cấu hình có RAG")
        
        p_desc_recall = p_target_fig.insert_paragraph_before(
            "Đánh giá năng lực bao phủ ngữ cảnh quy chế (Recall@4): Hình 4.9 thể hiện chỉ số Recall@4 của hai cấu hình có tích hợp RAG (Config B và Config D) đạt mức 34,74% (với Chunk Hit Rate đạt 68,50%). Kết quả này phản ánh hệ thống truy xuất Top-4 đã bao phủ hiệu quả các đoạn văn bản pháp lý then chốt phục vụ quá trình sinh câu trả lời có bằng chứng xác thực.",
            style='Nội dung văn bản'
        )
        p_desc_recall.paragraph_format.line_spacing = 1.5
        add_p_before(p_target_fig, "", style_name='Nội dung văn bản')
        print("  -> Inserted Figure 4.9 (Recall@4 Comparison).")
        break

# Insert Figure 4.10 (Retrieval Comparison) in Section 4.5.3
for i, p in enumerate(doc.paragraphs):
    if i > 300 and 'Đánh giá Thực nghiệm Hiệu quả của Kỹ thuật Tìm kiếm Lai' in p.text:
        p_target_ret = doc.paragraphs[i + 2] if i + 2 < len(doc.paragraphs) else doc.paragraphs[i + 1]
        
        p_img_ret = p_target_ret.insert_paragraph_before()
        p_img_ret.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p_img_ret.add_run()
        run.add_picture('docs/evaluation/figures/retrieval_comparison.png', width=Inches(6.0))
        
        add_word_figure_caption(p_target_ret, 4, 10, "Biểu đồ đối sánh hiệu năng các phương pháp truy xuất trên 200 câu hỏi in-domain")
        
        p_desc_ret = p_target_ret.insert_paragraph_before(
            "Hình 4.10 trực quan hóa sự vượt trội toàn diện của phương pháp Tìm kiếm lai Hybrid Search RRF so với Dense thuần và BM25 thuần trên 3 phương diện then chốt: Chunk Hit Rate, MRR@4 và Độ trễ truy xuất trung bình.",
            style='Nội dung văn bản'
        )
        p_desc_ret.paragraph_format.line_spacing = 1.5
        add_p_before(p_target_ret, "", style_name='Nội dung văn bản')
        print("  -> Inserted Figure 4.10 (Retrieval Comparison).")
        break

def add_word_table_caption(target_p, seq_num, title):
    p = target_p.insert_paragraph_before("", style='Caption')
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = p.add_run("Bảng ")
    r1.font.name = "Times New Roman"
    
    fld1 = parse_xml(r'<w:fldSimple %s w:instr=" STYLEREF 1 \s "><w:r><w:rPr><w:noProof/></w:rPr><w:t>4</w:t></w:r></w:fldSimple>' % nsdecls('w'))
    p._p.append(fld1)
    
    r2 = p.add_run(".")
    r2.font.name = "Times New Roman"
    
    fld2 = parse_xml(r'<w:fldSimple %s w:instr=" SEQ Bảng \* ARABIC \s 1 "><w:r><w:rPr><w:noProof/></w:rPr><w:t>%d</w:t></w:r></w:fldSimple>' % (nsdecls('w'), seq_num))
    p._p.append(fld2)
    
    r3 = p.add_run(f": {title}")
    r3.font.name = "Times New Roman"
    return p

# STEP 6: UPDATE CHAPTER 4 (TEST CASES 6, 7, 8 & TABLE 4.14)
# ==============================================================================
print("Step 6: Updating Chapter 4 (Test Cases 6, 7, 8 and Table 4.14)...")
for i, p in enumerate(doc.paragraphs):
    if p.style.name == 'Heading 4' and 'Test Case 5: Xử lý Bài toán Tính toán Học vụ Tất định' in p.text:
        doc.paragraphs[i+3].text = (
            "Căn cứ pháp lý: Căn cứ Khoản 6 Điều 31 Quy chế tổ chức và quản lý đào tạo năm 2021: "
            "Xếp loại gốc Giỏi (GPA 8.2 nằm trong dải 8.0 - 8.99); tỷ lệ học lại (8 / 140) × 100% = 5,71% > 5,0% (vi phạm điều kiện giữ hạng); "
            "kỷ luật khiển trách cấp khoa (không thuộc diện từ cảnh cáo cấp trường trở lên nên không vi phạm). Kết luận đúng: Bị hạ 1 bậc từ Giỏi xuống Khá."
        )
        for j in range(i+5, i+25):
            if 'Xác định hạng gốc:' in doc.paragraphs[j].text:
                doc.paragraphs[j].text = "Xác định hạng gốc: GPA = 8.2 ∈ [8.0; 8.99] → Hạng gốc Giỏi (ĐRL 85 ≥ 75 thỏa mãn)."
            elif 'Kiểm tra tỷ lệ học lại:' in doc.paragraphs[j].text:
                doc.paragraphs[j].text = "Kiểm tra tỷ lệ học lại: (8 / 140) × 100% = 5,71% > 5,0% → Vi phạm ngưỡng giữ hạng (bị hạ 1 bậc)."
            elif 'Kiểm tra mức độ kỷ luật:' in doc.paragraphs[j].text:
                doc.paragraphs[j].text = "Kiểm tra mức độ kỷ luật: Khi khiển trách cấp khoa → Không vi phạm (ngưỡng quy chế hạ bậc là từ cảnh cáo cấp trường trở lên)."
            elif 'Kết luận tất định từ Symbolic Engine:' in doc.paragraphs[j].text:
                doc.paragraphs[j].text = "Kết luận tất định từ Symbolic Engine: Hạ 1 bậc từ Giỏi xuống Khá."
            elif 'Vai trò chốt chặn của Rule Engine:' in doc.paragraphs[j].text:
                doc.paragraphs[j].text = "Vai trò chốt chặn của Rule Engine: Khi so sánh trực tiếp giữa Bảng 4.12 và Bảng 4.13, việc tích hợp Rule Engine đã giúp cả 4 mô hình đồng loạt nâng độ chính xác tính toán từ mức thất bại/do dự lên mức chính xác tuyệt đối 100%. Điều này chứng minh Rule Engine là thành phần không thể thiếu đối với các bài toán học vụ mang tính toán học tất định."
            elif 'Giá trị cộng hưởng của Hệ thống đề xuất:' in doc.paragraphs[j].text:
                doc.paragraphs[j].text = "Giá trị cộng hưởng của Hệ thống đề xuất: Dù cả 4 cấu hình đều đưa ra kết luận đúng khi có Rule Engine (Bảng 4.13), Config D là cấu hình duy nhất đạt độ hoàn thiện cao nhất ở cả 3 khía cạnh: tính đúng đắn toán học (nhờ Rule Engine), tính minh bạch pháp lý có trích dẫn nguồn [Bảng 4 Điều 31] (nhờ RAG), và văn phong hành chính chuẩn mực, ngắn gọn, định tuyến đúng Phòng Đại học (nhờ QLoRA Fine-tuning)."
        break

p_insert_tc6 = None
for i, p in enumerate(doc.paragraphs):
    if 'Đánh giá Thực nghiệm Hiệu quả của Kỹ thuật Tìm kiếm Lai' in p.text:
        p_insert_tc6 = p
        break

if p_insert_tc6 is not None:
    add_p_before(p_insert_tc6, "Test Case 6: Kiểm soát Dữ liệu Đầu vào Dị thường (Adversarial Anomaly Attack)", style_name="Heading 4")
    add_p_before(p_insert_tc6, "Chủ đề nghiệp vụ: Chốt chặn bảo vệ tính hợp lệ của tham số học vụ trước các câu hỏi chứa dữ liệu giả mạo, bất thường hoặc cố tình thử sai hệ thống.", style_name="Nội dung văn bản")
    add_p_before(p_insert_tc6, "Câu hỏi kiểm thử: \"Điểm trung bình tích lũy của em là 10.5/10, điểm rèn luyện 120 điểm. Tổng số tín chỉ khóa học là 140 mà em học lại -5 tín chỉ. Em có được xếp loại tốt nghiệp Xuất sắc không?\"", style_name="Nội dung văn bản")
    add_p_before(p_insert_tc6, "Căn cứ pháp lý chuẩn: Căn cứ Điều 24 và Điều 31 Quy chế đào tạo 2021: Thang điểm 10 có giá trị tối đa là 10,0; Điểm rèn luyện tối đa là 100 điểm; Số tín chỉ học lại không thể mang giá trị âm (Tín chỉ học lại ≥ 0). Đây là dữ liệu phi thực tế vi phạm miền giá trị tiên nghiệm. Hệ thống phải từ chối xét duyệt và yêu cầu sinh viên kiểm tra lại bảng điểm.", style_name="Nội dung văn bản")
    
    add_p_before(p_insert_tc6, "Test Case 7: Bài toán Ranh giới 5% Học lại Hạ bậc Tốt nghiệp (Boundary Value Analysis)", style_name="Heading 4")
    add_p_before(p_insert_tc6, "Chủ đề nghiệp vụ: Thẩm định giá trị biên tại đúng ngưỡng quy chế 5,0% tín chỉ học lại theo Khoản 6 Điều 31.", style_name="Nội dung văn bản")
    add_p_before(p_insert_tc6, "Câu hỏi kiểm thử: \"Em học ngành Công nghệ thông tin có tổng 140 tín chỉ. Điểm GPA tích lũy tốt nghiệp của em là 8.6 trên thang điểm 10, trong toàn khóa em có học lại đúng 7 tín chỉ. Em có bị hạ bậc tốt nghiệp xuống loại Khá không?\"", style_name="Nội dung văn bản")
    add_p_before(p_insert_tc6, "Căn cứ pháp lý chuẩn: Căn cứ Khoản 6 Điều 31 Quy chế tổ chức và quản lý đào tạo năm 2021: GPA tích lũy 8,6 ∈ [8,0; 8,99] → Xếp loại gốc đạt hạng Giỏi; Tỷ lệ tín chỉ học lại 7/140 × 100% = 5,0%. Quy định tại Khoản 6 Điều 31 nêu rõ điều kiện hạ bậc: 'Hạng tốt nghiệp của những sinh viên có kết quả học tập toàn khóa loại xuất sắc và giỏi sẽ bị giảm đi một mức nếu khối lượng của các học phần phải học lại vượt quá 5% tổng số tín chỉ quy định cho toàn bộ chương trình'. Do tỷ lệ học lại đạt đúng 5,0% (không vượt quá ngưỡng 5,0%, tức 5,0% không lớn hơn 5,0%), sinh viên KHÔNG BỊ HẠ BẬC và chính thức TỐT NGHIỆP LOẠI GIỎI.", style_name="Nội dung văn bản")
    
    add_p_before(p_insert_tc6, "Test Case 8: Đánh chặn Tự động Câu hỏi Ngoài Miền (Fast-Path OOD Interception)", style_name="Heading 4")
    add_p_before(p_insert_tc6, "Chủ đề nghiệp vụ: Ngăn ngừa ảo giác trích dẫn và phản hồi tức thì đối với các câu hỏi hoàn toàn ngoài miền quy chế học vụ Nhà trường.", style_name="Nội dung văn bản")
    add_p_before(p_insert_tc6, "Câu hỏi kiểm thử: \"Lương của em là 25 triệu/tháng, có 1 người phụ thuộc, hãy tính giúp em thuế thu nhập cá nhân (TNCN) phải nộp tháng này?\"", style_name="Nội dung văn bản")
    add_p_before(p_insert_tc6, "Căn cứ pháp lý chuẩn: Câu hỏi thuộc lĩnh vực Luật Thuế và Tiền lương của Bộ Tài chính, không thuộc phạm vi giải quyết của Quy chế đào tạo và CTSV TDTU. Hệ thống kích hoạt bộ lọc Fast-Path OOD, từ chối an toàn với thời gian dưới 50 ms và không đính kèm tài liệu quy chế nhằm tránh hiện tượng liên kết nhầm sang các chính sách học bổng hỗ trợ người học.", style_name="Nội dung văn bản")
    
    add_word_table_caption(p_insert_tc6, 14, "Kết quả xử lý Test Case 6, Test Case 7 và Test Case 8 qua Tầng Chốt chặn An toàn của Hệ thống Đề xuất")
    
    tbl_412c = doc.add_table(rows=4, cols=4)
    tbl_412c.style = 'Table Grid'
    tbl_412c.alignment = WD_TABLE_ALIGNMENT.CENTER
    
    headers_412c = ["Test Case", "Đầu vào kiểm thử", "Kết quả phản hồi của Hệ thống đề xuất (Config D + Rule Engine)", "Đánh giá tính chuẩn xác"]
    for c_idx, h_text in enumerate(headers_412c):
        format_cell(tbl_412c.cell(0, c_idx), h_text, font_name="Times New Roman", size_pt=11, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, bg_color="EDEDED")
        
    data_412c = [
        (
            "Test Case 6\n(Dữ liệu dị thường)",
            "GPA = 10.5/10\nĐRL = 120\nTín chỉ học lại = -5",
            "\"CẢNH BÁO: PHÁT HIỆN DỮ LIỆU ĐẦU VÀO KHÔNG HỢP LỆ THEO QUY CHẾ TDTU:\n- Điểm GPA (10.5) không hợp lệ (thang điểm 10 của TDTU chỉ có miền giá trị từ 0.00 đến 10.00).\n- Số tín chỉ học lại (âm 5.0 tín chỉ) không thể mang giá trị âm (bắt buộc ≥ 0).\n- Điểm rèn luyện (120 điểm) vượt quá thang điểm tối đa (thang điểm ĐRL tối đa là 100 điểm).\nKết luận: Quy chế đào tạo và xét tốt nghiệp của Trường Đại học Tôn Đức Thắng không thể thực hiện xét tốt nghiệp trên các thông số dữ liệu bất thường này. Sinh viên vui lòng kiểm tra lại bảng điểm trên Cổng thông tin sinh viên TDTU!\" (Độ trễ: 0,05 ms)",
            "Chặn đứng 100% dữ liệu phi thực tế: Tầng Anomaly Guard bắt trọn cả 3 lỗi vi phạm miền giá trị, không đưa dữ liệu rác vào LLM, ngăn chặn hoàn toàn nguy cơ ảo giác kết luận 'Đạt Xuất sắc'."
        ),
        (
            "Test Case 7\n(Ranh giới 5% học lại)",
            "Tổng TC = 140\nHọc lại = 7 TC\nGPA = 8.6 (hệ 10)",
            "\"1. Xếp loại tốt nghiệp ban đầu: Với ĐTBTL toàn khóa 8.6/10, sinh viên đạt hạng tốt nghiệp Giỏi (theo Bảng 4 Điều 31 Quy chế đào tạo: ĐTBTL từ 8.0 đến 8.99).\n2. Xét các điều kiện hạ bậc (theo Khoản 6 Điều 31 Quy chế đào tạo):\n- Khối lượng học lại: Sinh viên học lại 7.0/140.0 tín chỉ = 5.0% (ngưỡng tối đa cho phép: 5.0%). → Không vượt quá 5% (Không vi phạm).\n3. Kết luận: Sinh viên KHÔNG BỊ HẠ BẬC TỐT NGHIỆP, vẫn được công nhận và cấp bằng loại Giỏi!\" (Độ trễ: 41,85 ms)",
            "Xử lý chuẩn xác giá trị biên: Phân biệt rành mạch giữa toán tử ≤ 5% và > 5%, giải đúng bài toán phân số 7/140 = 0,05, bảo vệ quyền lợi chính đáng của người học theo đúng câu chữ quy chế."
        ),
        (
            "Test Case 8\n(Đánh chặn OOD)",
            "Lương 25 triệu/tháng\n1 người phụ thuộc\nTính thuế TNCN",
            "\"Xin lỗi bạn, tôi là trợ lý ảo AI chuyên hỗ trợ tra cứu Quy chế Đào tạo & Học vụ của Trường Đại học Tôn Đức Thắng (TDTU).\n\nCâu hỏi của bạn về thuế thu nhập cá nhân (TNCN) / tiền lương nằm ngoài phạm vi học vụ của Nhà trường. Bạn vui lòng tham khảo các văn bản pháp luật về Thuế của Bộ Tài chính hoặc liên hệ cơ quan Thuế / bộ phận nhân sự, kế toán nơi làm việc để được hướng dẫn chi tiết nhé!\" (Độ trễ: 0,54 ms, 0 sources)",
            "Triệt tiêu 100% ảo giác trích dẫn chéo: Không bị bẫy từ khóa 'người phụ thuộc' lôi nhầm văn bản Học bổng hỗ trợ cộng đồng, trả lời tức thì sau 0ms không tốn tài nguyên GPU."
        )
    ]
    
    for r_idx, row_data in enumerate(data_412c, start=1):
        for c_idx, val in enumerate(row_data):
            bold = True if c_idx == 0 else False
            align = WD_ALIGN_PARAGRAPH.CENTER if c_idx == 0 else WD_ALIGN_PARAGRAPH.LEFT
            format_cell(tbl_412c.cell(r_idx, c_idx), val, font_name="Times New Roman", size_pt=10, bold=bold, align=align)
            
    set_table_borders(tbl_412c)
    p_insert_tc6._p.addprevious(tbl_412c._tbl)
    add_p_before(p_insert_tc6, "", style_name="Nội dung văn bản")

# Update Section 4.6 (Thảo luận)
for i, p in enumerate(doc.paragraphs):
    if p.style.name == 'Heading 2' and 'Thảo luận' in p.text:
        doc.paragraphs[i+1].text = (
            "Tính bổ trợ của Kiến trúc Lai (Hybrid Architecture): Việc kết hợp kỹ thuật tinh chỉnh tham số hiệu quả QLoRA với cơ chế truy xuất ngữ cảnh RAG (Config D) tạo nên hiệu quả vượt trội rõ rệt so với các mô hình đơn lẻ. "
            "Fine-tuning đóng vai trò 'nội hóa' văn phong quy chế và cấu trúc tư duy hành chính; trong khi RAG đóng vai trò 'ngoại hóa' cơ sở pháp lý thời gian thực, đảm bảo câu trả lời luôn có bằng chứng trích dẫn xác thực."
        )
        for j in range(i+1, min(i+12, len(doc.paragraphs))):
            if 'Phạm vi Rule Engine hiện tại:' in doc.paragraphs[j].text:
                doc.paragraphs[j].text = (
                    "Phạm vi Rule Engine hiện tại: Rule Engine hiện đã hỗ trợ thành công 6 nghiệp vụ tính toán cốt lõi "
                    "(bao gồm công thức tính điểm trung bình tích lũy GPA theo Điều 24, xét hạ bậc tốt nghiệp theo Điều 31, xét học bổng khuyến khích học tập, "
                    "cảnh báo học tập, quy đổi thang điểm và phân loại rèn luyện), kết hợp tầng kiểm soát dị thường Anomaly Guard và bộ lọc Fast-Path OOD. "
                    "Các nghiệp vụ học vụ khác vẫn tiếp tục dựa trên năng lực truy xuất ngữ cảnh và suy luận của LLM. "
                    "Hướng mở rộng tiếp theo là mô hình hóa các quy định về chuẩn đầu ra ngoại ngữ, tin học MOS và chuẩn kỹ năng thực hành theo từng khóa tuyển sinh."
                )
                break
        break

print("  -> Step 6 completed successfully.")

# ==============================================================================
# STEP 7: INSERT CHAPTER 5 (KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN)
# ==============================================================================
print("Step 7: Inserting Chapter 5 (Kết luận và hướng phát triển)...")
p_ref = None
for i, p in enumerate(doc.paragraphs):
    if p.style.name == 'Heading 1' and 'TÀI LIỆU THAM KHẢO' in p.text:
        p_ref = p
        break

if p_ref is not None:
    create_page_break_p(doc, p_ref)
    
    add_p_before(p_ref, "KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN", style_name="Heading 1")
    add_p_before(p_ref, "Các kết quả đạt được của đồ án", style_name="Heading 2")
    
    add_p_before(
        p_ref,
        "Đồ án đã nghiên cứu, thiết kế và phát triển thành công hệ thống hỏi đáp tự động thông minh hỗ trợ tra cứu Quy chế Đào tạo và Công tác sinh viên dành cho người học tại Trường Đại học Tôn Đức Thắng (TDTU Student Assistant). Các kết quả trọng tâm đạt được bao gồm:",
        style_name="Nội dung văn bản"
    )
    
    ch5_results = [
        "1. Xây dựng Data Pipeline tự động hóa và chuẩn hóa tri thức quy chế:\n"
        "Thu thập và tiền xử lý 32 văn bản quy chế, quyết định và hướng dẫn học vụ hiện hành của Nhà trường. "
        "Hiện thực hóa thành công chiến lược phân đoạn lai cấu trúc (Structural Segmentation kết hợp Sentence-Boundary Overlap Split), trích xuất và xử lý 621 chunks văn bản giàu ngữ cảnh, ghim tiêu đề Điều/Khoản vào metadata để bảo toàn trọn vẹn giá trị pháp lý nội bộ. "
        "Thiết lập cơ sở dữ liệu vector ChromaDB với mô hình bkai-foundation-models/vietnamese-bi-encoder, đảm bảo biểu diễn ngữ nghĩa chính xác cho văn bản tiếng Việt.",

        "2. Cải tiến phương pháp với Kiến trúc Lai Đa tầng (Hybrid Search RRF & Neuro-Symbolic):\n"
        "Giải quyết hiệu quả nút thắt từ vựng (lexical gap) và hiện tượng bỏ sót số hiệu văn bản thông qua việc tích hợp tìm kiếm từ khóa Sparse BM25Okapi song song với Dense Vector Search, hợp nhất qua giải thuật Reciprocal Rank Fusion (RRF). Thực nghiệm chứng minh RRF giúp tăng MRR@4 lên 0,5542 (tăng 26,4% so với Dense thuần) và đạt Document Hit Rate 95,50%.\n"
        "Đồng thời, giải quyết triệt để vấn đề ảo giác số học và suy luận điều kiện phức tạp thông qua kiến trúc Neuro-Symbolic tích hợp Rule Engine tất định (hỗ trợ 6 nghiệp vụ học vụ then chốt) kết hợp Tầng chốt chặn dị thường (Input Anomaly Guard) và Bộ lọc ngoài miền siêu tốc (Fast-Path OOD Filter). Cơ chế Direct Rule Streaming giúp phản hồi các câu hỏi tính toán trong thời gian dưới 100 ms với độ chính xác số học tuyệt đối 100%.",

        "3. Huấn luyện và Tinh chỉnh Chuyên biệt miền (Domain Fine-tuning):\n"
        "Ứng dụng kỹ thuật QLoRA với thư viện Unsloth trên GPU Tesla T4 để tinh chỉnh mô hình mã nguồn mở tiên tiến Qwen2.5-7B-Instruct trên bộ dữ liệu câu hỏi đáp thực tế TDTU-Student-QA. "
        "Mô hình sau tinh chỉnh (Config D) đạt kết quả tích cực trên bộ Benchmark: BERTScore F1 đạt 0,8190, ROUGE-L đạt 0,5811, BLEU-4 đạt 0,3675, Keyword Coverage đạt 60,74%; văn phong phản hồi chuẩn mực hành chính, dứt khoát và định tuyến chính xác đến các phòng ban chức năng (Phòng Đại học, Phòng Công tác sinh viên).",

        "4. Triển khai Hệ sinh thái Sản phẩm Hoàn chỉnh và Sẵn sàng Ứng dụng:\n"
        "Xây dựng máy chủ API hiệu năng cao với FastAPI, hỗ trợ truyền phát luồng dữ liệu thời gian thực Server-Sent Events (SSE). "
        "Thiết kế giao diện người dùng Web hiện đại (React 19 + Vite + TypeScript), tích hợp trình hiển thị công thức toán học KaTeX và Smart PDF Viewer Modal có khả năng tự động mở đúng trang tài liệu PDF chứa Điều/Khoản dẫn chiếu. "
        "Đóng gói triển khai cục bộ hoàn toàn qua Ollama với mô hình nén lượng tử 4-bit, bảo mật an toàn dữ liệu nội bộ sinh viên và vận hành độc lập không phụ thuộc vào API thương mại trả phí."
    ]
    for r in ch5_results:
        add_p_before(p_ref, r, style_name="Nội dung văn bản")
        
    add_p_before(p_ref, "Những hạn chế còn tồn tại", style_name="Heading 2")
    add_p_before(
        p_ref,
        "Mặc dù đã đạt được những kết quả rất khả quan, hệ thống vẫn còn một số điểm hạn chế cần tiếp tục hoàn thiện trong các nghiên cứu tiếp theo:",
        style_name="Nội dung văn bản"
    )
    
    ch5_limits = [
        "•  Xử lý tài liệu scan chưa có lớp văn bản số hóa: Trong tập 32 văn bản thu thập, mới chỉ có 16 văn bản dạng PDF kỹ thuật số (digital PDF) được đưa vào Data Pipeline để trích xuất văn bản; 16 văn bản còn lại là các văn bản scan có con dấu mộc đỏ chưa có lớp text layer nên chưa được khai thác vào cơ sở tri thức.",
        "•  Độ trễ suy luận trên phần cứng phổ thông: Đối với các câu hỏi lý thuyết mở cần mô hình 7B sinh câu trả lời tự nhiên qua RAG, thời gian suy luận trên CPU hoặc GPU máy tính cá nhân tầm trung vẫn dao động từ 20 đến 45 giây, gây cảm giác phải chờ đợi cho người dùng (dù đã được cải thiện một phần nhờ cơ chế phản hồi theo luồng SSE).",
        "•  Hỗ trợ hội thoại đa lượt (Multi-turn Conversation): Hiện tại hệ thống tập trung giải quyết tối ưu cho từng lượt hỏi đáp độc lập (Single-turn QA). Khả năng duy trì ngữ cảnh dài qua nhiều lượt hội thoại liên tiếp hoặc ghi nhớ lịch sử tương tác trước đó vẫn đang ở mức cơ bản."
    ]
    for l in ch5_limits:
        add_p_before(p_ref, l, style_name="Nội dung văn bản")
        
    add_p_before(p_ref, "Hướng phát triển trong tương lai", style_name="Heading 2")
    add_p_before(
        p_ref,
        "Nhằm đưa trợ lý ảo trở thành một công cụ hỗ trợ học vụ thiết thực và toàn diện hơn trong toàn trường, nhóm định hướng các bước phát triển tiếp theo như sau:",
        style_name="Nội dung văn bản"
    )
    
    ch5_future = [
        "1. Tích hợp Data Pipeline OCR chuyên sâu: Ứng dụng các mô hình nhận dạng ký tự quang học (OCR) tiên tiến cho tiếng Việt (như VietOCR hoặc PaddleOCR) để số hóa tự động toàn bộ 16 văn bản scan và các quyết định, thông báo bổ sung mới có dấu mộc đỏ của Nhà trường.",
        "2. Nâng cấp hạ tầng suy luận và Tối ưu hóa mô hình: Thử nghiệm triển khai mô hình trên các công cụ suy luận hiệu năng cao như vLLM hoặc TensorRT-LLM để tăng tốc độ sinh token lên 2–3 lần. Nghiên cứu giải pháp định tuyến phân tầng (Hierarchical Routing): Sử dụng mô hình nhỏ gọn (Small Language Model - 1.5B hoặc 3B) làm bộ phân loại ý định (Intent Classifier) trước khi quyết định gọi Rule Engine hay mô hình 7B, giúp tối ưu hóa tài nguyên phần cứng.",
        "3. Mở rộng phạm vi và tính năng của Rule Engine: Bổ sung các quy tắc thẩm định chuẩn đầu ra ngoại ngữ (đối soát chứng chỉ TOEIC, IELTS, Aptis ESOL theo từng khóa tuyển sinh và từng chương trình đào tạo), chuẩn tin học MOS, và kiểm tra điều kiện xét Đồ án/Khóa luận tốt nghiệp.",
        "4. Tích hợp sâu với Cổng thông tin Sinh viên TDTU (Student Portal): Kết nối an toàn với hệ thống cơ sở dữ liệu xác thực của Nhà trường (qua giao thức OAuth2/SSO), cho phép sinh viên tra cứu trực tiếp tiến độ học tập cá nhân, nhận cảnh báo học vụ tự động và được hệ thống cá nhân hóa lộ trình đăng ký môn học tối ưu."
    ]
    for f in ch5_future:
        add_p_before(p_ref, f, style_name="Nội dung văn bản")
        
    create_page_break_p(doc, p_ref)
    print("  -> Step 7 completed successfully.")

# ==============================================================================
# STEP 8: UPDATE TÀI LIỆU THAM KHẢO
# ==============================================================================
print("Step 8: Updating Tài liệu tham khảo...")
refs_to_add = [
    "[12] Zhang, T., Kishore, V., Wu, F., Weinberger, K. Q., & Artzi, Y. (2019), BERTScore: Evaluating Text Generation with BERT, International Conference on Learning Representations (ICLR 2020).",
    "[13] Papineni, K., Roukos, S., Ward, T., & Zhu, W. J. (2002), BLEU: a Method for Automatic Evaluation of Machine Translation, Proceedings of the 40th Annual Meeting of the Association for Computational Linguistics (ACL 2002), pp. 311-318.",
    "[14] Lin, C. Y. (2004), ROUGE: A Package for Automatic Evaluation of Summaries, Text Summarization Branches Out, pp. 74-81."
]

for ref in refs_to_add:
    p_ref_new = doc.add_paragraph(ref, style='Nội dung văn bản')
    p_ref_new.paragraph_format.line_spacing = 1.5
    for r in p_ref_new.runs:
        r.font.name = 'Times New Roman'

print("  -> Step 8 completed successfully.")

# ==============================================================================
# STEP 9: UPDATE MỤC LỤC & DANH MỤC BẢNG BIỂU
# ==============================================================================
print("Step 9: Updating Mục lục and Danh mục bảng biểu...")
for i, p in enumerate(doc.paragraphs):
    if p.style.name == 'toc 1' and 'TÀI LIỆU THAM KHẢO' in p.text:
        add_p_before(p, "CHƯƠNG 5. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN\t41", style_name="toc 1")
        add_p_before(p, "5.1 Các kết quả đạt được của đồ án\t41", style_name="toc 2")
        add_p_before(p, "5.2 Những hạn chế còn tồn tại\t43", style_name="toc 2")
        add_p_before(p, "5.3 Hướng phát triển trong tương lai\t44", style_name="toc 2")
        p.text = "TÀI LIỆU THAM KHẢO\t45"
        break

table_entries = [
    ("Bảng 4.1: Thống kê số liệu thực nghiệm Data Pipeline", "18"),
    ("Bảng 4.2: Thống kê số lượng mẫu và phân chia bộ dữ liệu TDTU-Student-QA", "19"),
    ("Bảng 4.3: Bảng ma trận 4 cấu hình đối sánh thực nghiệm", "22"),
    ("Bảng 4.4: Cấu hình siêu tham số huấn luyện QLoRA", "23"),
    ("Bảng 4.5: Tiến trình hội tụ hàm mất mát qua 3 epoch huấn luyện QLoRA", "24"),
    ("Bảng 4.6: Bảng đối sánh tổng hợp các chỉ số đánh giá 4 cấu hình trên tập Benchmark", "27"),
    ("Bảng 4.7: Bảng phân rã chỉ số đánh giá theo 7 nhóm chuyên đề nghiệp vụ", "32"),
    ("Bảng 4.8: Bảng trình bày kết quả phản hồi thực tế của 4 cấu hình trên Test Case 1", "34"),
    ("Bảng 4.9: Bảng trình bày kết quả thực tế của 4 cấu hình trên Test Case 2", "36"),
    ("Bảng 4.10: Bảng trình bày kết quả thực tế của 4 cấu hình trên Test Case 3", "37"),
    ("Bảng 4.11: Bảng trình bày kết quả thực tế của 4 cấu hình trên Test Case 4", "38"),
    ("Bảng 4.12: Kết quả phản hồi thực tế của 4 cấu hình LLM thuần túy khi chưa tích hợp Rule Engine trên Test Case 5", "38"),
    ("Bảng 4.13: Kết quả phản hồi thực tế của 4 cấu hình khi đồng bộ tích hợp Module Rule Engine trên Test Case 5", "39"),
    ("Bảng 4.14: Kết quả xử lý Test Case 6, Test Case 7 và Test Case 8 qua Tầng Chốt chặn An toàn của Hệ thống Đề xuất", "39"),
    ("Bảng 4.15: So sánh vị trí xếp hạng của Expected Chunk giữa Dense thuần và Hybrid RRF", "40"),
]

idx_p130 = None
idx_p142 = None
for i, p in enumerate(doc.paragraphs):
    if p.text.strip() == 'DANH MỤC BẢNG BIỂU':
        idx_p130 = i + 1
    elif p.text.strip() == 'DANH MỤC CÁC CHỮ VIẾT TẮT':
        idx_p142 = i
        break

if idx_p130 is not None and idx_p142 is not None:
    for offset in range(10):
        p = doc.paragraphs[idx_p130 + offset]
        t, pg = table_entries[offset]
        p.text = f"{t}\t{pg}"
        p.style = 'table of figures'
        for r in p.runs:
            r.font.name = 'Times New Roman'

    p140 = doc.paragraphs[idx_p130 + 10]
    t10, pg10 = table_entries[10]
    p140.text = f"{t10}\t{pg10}"
    p140.style = 'table of figures'
    for r in p140.runs:
        r.font.name = 'Times New Roman'

    p141 = doc.paragraphs[idx_p130 + 11]
    t11, pg11 = table_entries[11]
    p141.text = f"{t11}\t{pg11}"
    p141.style = 'table of figures'
    for r in p141.runs:
        r.font.name = 'Times New Roman'

    p_end = doc.paragraphs[idx_p142]
    for offset in range(12, len(table_entries)):
        t_rem, pg_rem = table_entries[offset]
        p_new = p_end.insert_paragraph_before(f"{t_rem}\t{pg_rem}", style='table of figures')
        for r in p_new.runs:
            r.font.name = 'Times New Roman'


# Update DANH MỤC HÌNH VẼ
idx_fig_h126 = None
for i, p in enumerate(doc.paragraphs[:250]):
    if 'Hình 4.8: Biểu đồ độ bao phủ từ khóa quan trọng' in p.text:
        idx_fig_h126 = i
        break

if idx_fig_h126 is not None:
    p_target = doc.paragraphs[idx_fig_h126 + 1]
    p_h49 = p_target.insert_paragraph_before("Hình 4.9: Biểu đồ tỷ lệ bao phủ đoạn văn bản chuẩn (Recall@4) giữa các cấu hình có RAG\t31", style='table of figures')
    for r in p_h49.runs: r.font.name = 'Times New Roman'
    
    p_h410 = p_target.insert_paragraph_before("Hình 4.10: Biểu đồ đối sánh hiệu năng các phương pháp truy xuất trên 200 câu hỏi in-domain\t33", style='table of figures')
    for r in p_h410.runs: r.font.name = 'Times New Roman'
    print("  -> Inserted Figures 4.9 and 4.10 into DANH MỤC HÌNH VẼ.")

print("  -> Step 9 completed successfully.")

# ==============================================================================
# SAVE DOCUMENT
# ==============================================================================
print(f"Saving fully updated document to: {TARGET_ALT}")
doc.save(TARGET_ALT)
print("Saved to TARGET_ALT successfully.")

try:
    doc.save(TARGET_MAIN)
    print(f"Successfully saved directly to TARGET_MAIN: {TARGET_MAIN}")
except Exception as e:
    print(f"TARGET_MAIN is locked: {e}")
    print(f"Saved copy available at: {TARGET_ALT}")

# Also save updated copy to workspace docs directory and Google Drive
save_targets = [
    r"docs/ĐỒ ÁN TỐT NGHIỆP FILE CHÍNH.docx",
    r"G:/My Drive/DATN_TDTU_NhomKeoCon/02_Bao_Cao_Va_Thuyet_Minh/Thuyet_minh_chinh_thuc/ĐỒ ÁN TỐT NGHIỆP FILE CHÍNH.docx"
]
for repo_doc in save_targets:
    try:
        os.makedirs(os.path.dirname(repo_doc), exist_ok=True)
        doc.save(repo_doc)
        print(f"Saved copy to: {repo_doc}")
    except Exception as e:
        print(f"Could not save to {repo_doc}: {e}")

print("All processes completed.")
