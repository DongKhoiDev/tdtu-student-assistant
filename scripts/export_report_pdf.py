import os
import subprocess
import pathlib
import sys

if sys.stdout:
    sys.stdout.reconfigure(encoding="utf-8")


def build_student_html_report():
    html_content = """<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<title>Báo Cáo Tiến Độ ĐATN — Tuần 4</title>
<style>
  @page {
    size: A4;
    margin: 18mm 18mm 18mm 18mm;
    @top-left {
      content: "ĐATN: Hệ thống hỏi đáp tự động quy chế học vụ & CTSV TDTU";
      font-family: 'Times New Roman', Times, serif;
      font-size: 8.5pt;
      font-style: italic;
      color: #555555;
    }
    @top-right {
      content: "Báo cáo Tuần 4 (05/09/2026)";
      font-family: 'Times New Roman', Times, serif;
      font-size: 8.5pt;
      font-style: italic;
      color: #555555;
    }
    @bottom-left {
      content: "Nhóm sinh viên: Kẹo Con";
      font-family: 'Times New Roman', Times, serif;
      font-size: 8.5pt;
      color: #555555;
    }
    @bottom-right {
      content: "Trang " counter(page);
      font-family: 'Times New Roman', Times, serif;
      font-size: 8.5pt;
      color: #555555;
    }
  }

  body {
    font-family: 'Times New Roman', 'Liberation Serif', Times, serif;
    font-size: 11pt;
    line-height: 1.35;
    color: #111827;
    background-color: #ffffff;
    margin: 0;
    padding: 0;
  }

  .header-block {
    text-align: center;
    margin-bottom: 8px;
  }
  .univ-title {
    font-size: 10.5pt;
    font-weight: bold;
    text-transform: uppercase;
    margin: 0;
  }
  .faculty-title {
    font-size: 10.5pt;
    font-weight: bold;
    text-transform: uppercase;
    margin: 2px 0 6px 0;
  }
  .short-line {
    width: 120px;
    height: 1px;
    background-color: #333333;
    margin: 0 auto 10px auto;
  }
  .report-title {
    font-size: 14.5pt;
    font-weight: bold;
    text-transform: uppercase;
    margin: 0 0 3px 0;
    color: #0f2c59;
  }
  .report-week {
    font-size: 11pt;
    font-weight: bold;
    margin: 0 0 10px 0;
  }

  .meta-table {
    width: 100%;
    border-collapse: collapse;
    margin-bottom: 8px;
    font-size: 10pt;
  }
  .meta-table td {
    padding: 2.5px 0;
    vertical-align: top;
  }
  .meta-divider {
    border: 0;
    height: 1px;
    background-color: #333333;
    margin-bottom: 12px;
  }

  h1 {
    font-size: 12pt;
    font-weight: bold;
    color: #0f2c59;
    border-bottom: 1px solid #0f2c59;
    padding-bottom: 2px;
    margin-top: 14px;
    margin-bottom: 6px;
    text-transform: uppercase;
    page-break-after: avoid;
  }
  h2 {
    font-size: 11pt;
    font-weight: bold;
    color: #0f2c59;
    margin-top: 10px;
    margin-bottom: 4px;
    page-break-after: avoid;
  }

  p {
    margin: 4px 0;
    text-align: justify;
  }

  ul, ol {
    margin: 3px 0 6px 0;
    padding-left: 20px;
  }
  li {
    margin-bottom: 2px;
    text-align: justify;
  }

  table.report-table {
    width: 100%;
    border-collapse: collapse;
    margin: 8px 0;
    font-size: 9.5pt;
    page-break-inside: avoid;
  }
  table.report-table th {
    border-top: 1.5px solid #111827;
    border-bottom: 0.75px solid #111827;
    padding: 4px 6px;
    text-align: left;
    font-weight: bold;
    background-color: transparent;
  }
  table.report-table td {
    padding: 4px 6px;
    border-bottom: 0.5px solid #e5e7eb;
    vertical-align: middle;
  }
  table.report-table tr:last-child td {
    border-bottom: 1.5px solid #111827;
  }
  .table-caption {
    font-size: 9pt;
    font-weight: bold;
    text-align: center;
    margin-bottom: 3px;
    color: #1f2937;
  }

  code {
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 9pt;
    background-color: #f3f4f6;
    padding: 1px 3px;
    border-radius: 2px;
  }

  .case-item {
    margin: 6px 0;
    padding-left: 8px;
    border-left: 3px solid #0f2c59;
  }
  .case-item p {
    margin: 2px 0;
  }

  .signature-block {
    margin-top: 28px;
    float: right;
    text-align: right;
    page-break-inside: avoid;
    font-size: 10.5pt;
  }
  .sig-space {
    height: 40px;
  }
  .clear {
    clear: both;
  }
</style>
</head>
<body>

<div class="header-block">
  <div class="univ-title">Trường Đại học Tôn Đức Thắng</div>
  <div class="faculty-title">Khoa Công nghệ Thông tin</div>
  <div class="short-line"></div>
  <div class="report-title">Báo Cáo Tiến Độ Đồ Án Tốt Nghiệp</div>
  <div class="report-week">Tuần 4 (Giai đoạn từ 30/08/2026 đến 05/09/2026)</div>
</div>

<table class="meta-table">
  <tr>
    <td style="width: 10%; font-weight: bold;">Đề tài:</td>
    <td style="width: 90%; font-weight: bold;">HỆ THỐNG HỎI ĐÁP TỰ ĐỘNG VỀ QUY ĐỊNH HỌC VỤ VÀ QUY CHẾ CÔNG TÁC SINH VIÊN TRƯỜNG ĐẠI HỌC TÔN ĐỨC THẮNG DỰA TRÊN MÔ HÌNH NGÔN NGỮ LỚN VÀ KỸ THUẬT RAG</td>
  </tr>
  <tr>
    <td style="font-weight: bold;">Nhóm SV:</td>
    <td>Kẹo Con &nbsp;&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;&nbsp; <strong>Ngày báo cáo:</strong> 05/09/2026</td>
  </tr>
</table>
<hr class="meta-divider">

<h1>1. Công việc đã thực hiện trong tuần</h1>
<p>Tiếp nối kết quả Tuần 3 (đã hoàn thiện Data Pipeline xử lý 32 file PDF quy chế thành 621 chunks lưu trữ trong ChromaDB và chạy thử nghiệm RAG với bộ trích xuất câu tạm thời), trong Tuần 4 nhóm đã tập trung thực hiện các công việc kỹ thuật sau:</p>

<h2>1.1 Tích hợp mô hình ngôn ngữ lớn cục bộ (Qwen2.5-7B qua Ollama)</h2>
<ul>
  <li><strong>Lựa chọn mô hình:</strong> Thay vì sử dụng bộ trích xuất câu đơn giản hay các mô hình nhỏ (1.5B/3B) thường có khả năng hiểu ngữ cảnh hạn chế, nhóm quyết định tích hợp mô hình <strong>Qwen2.5-7B-Instruct</strong>. Đây là mô hình mã nguồn mở có năng lực suy luận và khả năng xử lý tiếng Việt rất tốt, đáp ứng được yêu cầu diễn đạt chuẩn xác văn bản quy chế.</li>
  <li><strong>Cài đặt chạy cục bộ (Local Inference):</strong> Nhóm cấu hình mô hình chạy trực tiếp trên máy thông qua <strong>Ollama</strong> với phiên bản lượng tử hóa 4-bit (<code>Q4_K_M</code>, dung lượng khoảng 4,7 GB). Mô hình được phân bổ chạy trên card đồ họa (NVIDIA GTX 1650 4GB) và chia sẻ bộ nhớ RAM hệ thống, vận hành ổn định không bị tràn VRAM, đạt tốc độ sinh văn bản từ 15 đến 25 tokens/giây và không phụ thuộc vào API trả phí bên ngoài.</li>
  <li><strong>Thiết kế Prompt chống ảo giác (Anti-hallucination):</strong> Nhóm đã thiết kế cấu trúc prompt ràng buộc chặt chẽ: yêu cầu mô hình chỉ trả lời dựa trên các đoạn văn bản được truy xuất từ cơ sở tri thức, bắt buộc trích dẫn rõ tên văn bản và Điều/Khoản căn cứ. Nếu tài liệu không có thông tin thì mô hình phải trả lời là không tìm thấy, tuyệt đối không được tự suy đoán.</li>
</ul>

<h2>1.2 Hoàn thiện hệ thống API Backend (FastAPI)</h2>
<p>Nhóm xây dựng và hoàn chỉnh các endpoint của máy chủ FastAPI phục vụ việc tích hợp:</p>
<ul>
  <li><code>POST /api/ask</code>: Tiếp nhận câu hỏi và các tham số thực nghiệm: loại cấu hình (<code>config_type</code> A/B/C/D), số lượng đoạn trích (<code>top_k</code>), ngưỡng tương đồng (<code>similarity_threshold</code>) và nhiệt độ sinh (<code>temperature</code>). Trả về câu trả lời kèm danh sách nguồn trích dẫn chi tiết.</li>
  <li><code>GET /api/documents</code>: Trả về danh mục toàn bộ 32 văn bản quy chế, quy định đang lưu trong hệ thống.</li>
  <li><code>GET /api/health</code>: Kiểm tra trạng thái kết nối của API, cơ sở dữ liệu ChromaDB và dịch vụ Ollama.</li>
  <li><code>POST /api/feedback</code>: Tiếp nhận đánh giá (hài lòng / không hài lòng kèm nhận xét) của người dùng để lưu vào file <code>feedback.jsonl</code>, phục vụ việc phân tích lỗi và cải thiện dữ liệu.</li>
</ul>

<h2>1.3 Xây dựng bộ dữ liệu thực nghiệm 1.500 mẫu QA (TDTU-Student-QA)</h2>
<p>Để chuẩn bị cho việc fine-tune mô hình và đánh giá định lượng chất lượng câu trả lời, nhóm đã phát triển script tự động kết hợp lọc và kiểm tra nội dung để tạo ra bộ dữ liệu gồm <strong>1.500 cặp câu hỏi — câu trả lời</strong> bám sát 621 chunks quy chế:</p>

<div class="table-caption">Bảng 1: Phân bổ bộ dữ liệu 1.500 câu hỏi — đáp theo các nhóm chủ đề quy chế</div>
<table class="report-table">
  <thead>
    <tr>
      <th style="width: 6%; text-align: center;">STT</th>
      <th style="width: 34%;">Chủ đề quy chế</th>
      <th style="width: 14%; text-align: center;">Số lượng</th>
      <th style="width: 12%; text-align: center;">Tỷ lệ</th>
      <th style="width: 34%;">Nội dung chính</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td style="text-align: center;">1</td>
      <td>Đào tạo và Học vụ</td>
      <td style="text-align: center;">350</td>
      <td style="text-align: center;">23,3%</td>
      <td>Đăng ký môn học, chuẩn đầu ra, điểm số, cảnh báo học vụ</td>
    </tr>
    <tr>
      <td style="text-align: center;">2</td>
      <td>Học bổng và Miễn giảm học phí</td>
      <td style="text-align: center;">230</td>
      <td style="text-align: center;">15,3%</td>
      <td>Học bổng khuyến khích, học bổng doanh nghiệp, trợ cấp</td>
    </tr>
    <tr>
      <td style="text-align: center;">3</td>
      <td>Điểm rèn luyện và Công tác sinh viên</td>
      <td style="text-align: center;">220</td>
      <td style="text-align: center;">14,7%</td>
      <td>Tiêu chí đánh giá rèn luyện, hoạt động ngoại khóa</td>
    </tr>
    <tr>
      <td style="text-align: center;">4</td>
      <td>Khen thưởng và Xử lý kỷ luật</td>
      <td style="text-align: center;">180</td>
      <td style="text-align: center;">12,0%</td>
      <td>Quy chế thi cử, xử lý vi phạm, kỷ luật, thư khen</td>
    </tr>
    <tr>
      <td style="text-align: center;">5</td>
      <td>Nội trú và Ký túc xá</td>
      <td style="text-align: center;">180</td>
      <td style="text-align: center;">12,0%</td>
      <td>Nội quy lưu trú, tính điểm ưu tiên phòng ở, thủ tục KTX</td>
    </tr>
    <tr>
      <td style="text-align: center;">6</td>
      <td>Học phí và Thủ tục hành chính</td>
      <td style="text-align: center;">180</td>
      <td style="text-align: center;">12,0%</td>
      <td>Thời hạn đóng học phí, gia hạn nợ, xin giấy xác nhận SV</td>
    </tr>
    <tr>
      <td style="text-align: center;">7</td>
      <td>Thực tập và Đồ án tốt nghiệp</td>
      <td style="text-align: center;">160</td>
      <td style="text-align: center;">10,7%</td>
      <td>Điều kiện làm ĐATN, điều kiện xét tốt nghiệp ra trường</td>
    </tr>
    <tr style="font-weight: bold;">
      <td style="text-align: center;">&Sigma;</td>
      <td>Tổng cộng</td>
      <td style="text-align: center;">1.500</td>
      <td style="text-align: center;">100,0%</td>
      <td>Bao phủ 32 văn bản quy chế hiện hành của TDTU</td>
    </tr>
  </tbody>
</table>

<p>Nhóm tiến hành phân chia bộ dữ liệu theo tỷ lệ chuẩn 70 / 15 / 15:</p>
<ul>
  <li><strong>Tập Train (1.050 mẫu — 70%):</strong> Lưu tại <code>data/processed/qa/train.jsonl</code>, dùng để huấn luyện fine-tune mô hình thích nghi với ngữ liệu quy chế TDTU bằng QLoRA.</li>
  <li><strong>Tập Valid (225 mẫu — 15%):</strong> Lưu tại <code>data/processed/qa/valid.jsonl</code>, dùng để theo dõi độ hội tụ trong lúc huấn luyện.</li>
  <li><strong>Tập Test (225 mẫu — 15%):</strong> Lưu tại <code>data/processed/qa/test_manual.jsonl</code>. Toàn bộ 225 mẫu này đều có gắn nhãn đoạn trích dẫn chuẩn (<code>gold_chunk_ids</code>) để chấm điểm tự động các chỉ số (Recall@K, BLEU-4, ROUGE-L).</li>
  <li><strong>Thống kê độ dài:</strong> Chiều dài trung bình mỗi câu hỏi là 102,9 ký tự; chiều dài trung bình câu trả lời là 362,4 ký tự.</li>
</ul>

<h2>1.4 Thiết lập ma trận 4 cấu hình thử nghiệm (A/B/C/D)</h2>
<p>Để chứng minh rõ vai trò của từng thành phần trong đồ án, nhóm đã thiết lập 4 cấu hình thử nghiệm để đưa vào báo cáo và đánh giá so sánh:</p>

<div class="table-caption">Bảng 2: Ma trận 4 cấu hình thử nghiệm để đánh giá hệ thống</div>
<table class="report-table">
  <thead>
    <tr>
      <th style="width: 14%; text-align: center;">Cấu hình</th>
      <th style="width: 18%;">Mô hình</th>
      <th style="width: 12%; text-align: center;">Có RAG</th>
      <th style="width: 28%;">Mục đích thử nghiệm</th>
      <th style="width: 28%;">Hiện trạng / Kết quả mong đợi</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td style="text-align: center;"><strong>Config A</strong></td>
      <td>Base Qwen 7B</td>
      <td style="text-align: center;">Không</td>
      <td>Đo năng lực tự thân của mô hình khi chưa có dữ liệu trường</td>
      <td>Điểm thấp, dễ bị ảo giác thông tin, có thể bị lẫn tiếng Trung</td>
    </tr>
    <tr>
      <td style="text-align: center;"><strong>Config B</strong></td>
      <td>Base Qwen 7B</td>
      <td style="text-align: center;">Có</td>
      <td>Đánh giá hiệu quả của việc gắn thêm RAG vào mô hình gốc</td>
      <td>Trả lời đúng trọng tâm quy chế, dẫn nguồn rõ ràng, hết ảo giác</td>
    </tr>
    <tr>
      <td style="text-align: center;"><strong>Config C</strong></td>
      <td>QLoRA Fine-tuned</td>
      <td style="text-align: center;">Không</td>
      <td>Đo hiệu quả độc lập của việc fine-tune học ngữ liệu TDTU</td>
      <td>Nắm tốt văn phong và thuật ngữ của trường nhưng thiếu trích dẫn</td>
    </tr>
    <tr style="font-weight: bold;">
      <td style="text-align: center;"><strong>Config D</strong></td>
      <td>QLoRA Fine-tuned</td>
      <td style="text-align: center;">Có</td>
      <td>Hệ thống hoàn chỉnh đề xuất</td>
      <td>Đạt điểm cao nhất về độ chính xác và văn phong chuyên nghiệp</td>
    </tr>
  </tbody>
</table>

<h2>1.5 Thử nghiệm thực tế và hai trường hợp điển hình (Case Studies)</h2>
<p>Trong quá trình kiểm thử hệ thống trên máy, nhóm ghi nhận hai trường hợp thực tế đáng chú ý:</p>

<div class="case-item">
  <p><strong>Trường hợp 1 (Kiểm thử câu hỏi ngoài quy chế):</strong> Khi hỏi câu không có trong văn bản: <em>"Trường TDTU có chính sách hỗ trợ mua xe máy cho sinh viên không?"</em>.</p>
  <ul>
    <li>Cấu hình B (có RAG) nhận diện không có tài liệu liên quan và trả lời đúng: <em>"Xin lỗi, tôi không tìm thấy thông tin về chính sách hỗ trợ mua xe máy trong quy chế hiện hành của trường."</em></li>
    <li>Cấu hình A (không RAG) tự suy diễn và bị hiện tượng trôi ngôn ngữ sang tiếng Trung (<code>"Bạn có thể liên hệ trực tiếp với 校方以获取最新信息..."</code>). Điều này chứng minh RAG là bắt buộc để ngăn chặn mô hình bịa đặt thông tin.</li>
  </ul>
</div>

<div class="case-item">
  <p><strong>Trường hợp 2 (Câu hỏi tình huống nhiều điều kiện và hiện tượng trôi thông tin):</strong> Khi hỏi: <em>"Sinh viên năm 2, điểm học tập 8.2 (Giỏi), rèn luyện 85 (Tốt), có 1 môn thi lại lần 2 thì có được xét học bổng khuyến khích không?"</em>.</p>
  <ul>
    <li>Theo quy định của trường (Điều 2.2 Khoản h): Sinh viên có môn thi lại lần 2 trong học kỳ xét học bổng là <strong>không đủ điều kiện</strong>.</li>
    <li>Khi kiểm thử với <code>top_k = 10</code>, ngữ cảnh quá dài và nhiều thông tin gây nhiễu (điểm 8.2, rèn luyện 85) khiến mô hình bỏ sót điều kiện thi lại nằm ở giữa ngữ cảnh (<em>Lost in the Middle</em>) và kết luận sai. Tuy nhiên, khi hỏi trực tiếp vào điều kiện thi lại thì hệ thống trả lời đúng 100%.</li>
    <li><strong>Hướng xử lý:</strong> Nhóm ghi nhận đây là vấn đề thực tế quan trọng để đề xuất áp dụng kỹ thuật <em>Parent-Document Retrieval</em> (kéo toàn bộ Điều luật cha) và <em>Query Decomposition</em> (phân rã câu hỏi phức) trong giai đoạn tiếp theo.</li>
  </ul>
</div>

<h1>2. Kết quả đạt được trong Tuần 4</h1>
<ol>
  <li>Tích hợp thành công mô hình ngôn ngữ lớn Qwen2.5-7B-Instruct chạy ổn định trên phần cứng cục bộ qua Ollama (15–25 tokens/s), có prompt kiểm soát nguồn trích dẫn chặt chẽ.</li>
  <li>Hoàn thiện server API FastAPI với đầy đủ các chức năng nhận câu hỏi, điều chỉnh tham số động và lưu trữ feedback người dùng.</li>
  <li>Hoàn thành bộ dữ liệu 1.500 cặp câu hỏi — trả lời chuẩn (TDTU-Student-QA), chia thành 3 tập Train/Valid/Test (70/15/15) có gán nhãn căn cứ trích dẫn.</li>
  <li>Xây dựng xong ma trận đánh giá 4 cấu hình và phân tích được 2 case study thực tế phục vụ viết luận văn.</li>
</ol>

<h1>3. Kế hoạch thực hiện Tuần 5</h1>
<ol>
  <li><strong>Thực hiện Fine-tune mô hình (QLoRA):</strong> Sử dụng tập dữ liệu Train 1.050 mẫu để huấn luyện thích nghi miền cho Qwen2.5-7B trên GPU Tesla T4 (Google Colab) với thư viện Unsloth.</li>
  <li><strong>Chạy đánh giá định lượng 4 cấu hình:</strong> Chạy kiểm thử tự động trên 225 mẫu Test độc lập để đo lường các chỉ số ROUGE-L, BLEU-4, BERTScore và Recall@K cho ma trận A/B/C/D.</li>
  <li><strong>Bắt đầu xây dựng giao diện người dùng:</strong> Phát triển giao diện tương tác trực quan kết nối với API Backend để phục vụ việc demo đồ án.</li>
  <li><strong>Nghiên cứu cải tiến bộ truy xuất:</strong> Thử nghiệm kỹ thuật Parent-Document Retrieval để giải quyết hiện tượng đứt gãy ngữ cảnh giữa các Điều/Khoản.</li>
</ol>

<div class="signature-block">
  <em>TP. Hồ Chí Minh, ngày 05 tháng 09 năm 2026</em><br>
  <strong>Đại diện nhóm sinh viên thực hiện</strong>
  <div class="sig-space"></div>
  <strong>Nhóm Kẹo Con</strong>
</div>
<div class="clear"></div>

</body>
</html>
"""
    return html_content

def export_pdf():
    workspace = pathlib.Path(r"d:\source\HK7\DATN\repo\tdtu-student-assistant")
    docs_dir = workspace / "docs"
    html_file = docs_dir / "temp_export_w4.html"
    pdf_file = docs_dir / "Báo cáo tiến độ tuần 4.pdf"
    
    html_content = build_student_html_report()
    html_file.write_text(html_content, encoding="utf-8")
    
    edge_exe = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    if not os.path.exists(edge_exe):
        edge_exe = r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"
    
    cmd = [
        edge_exe,
        "--headless",
        "--disable-gpu",
        f"--print-to-pdf={pdf_file.resolve()}",
        "--no-pdf-header-footer",
        str(html_file.resolve())
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if html_file.exists():
        html_file.unlink()
        
    if pdf_file.exists():
        size_kb = pdf_file.stat().st_size / 1024
        print(f"SUCCESS: Student Thesis PDF exported to {pdf_file} ({size_kb:.1f} KB)")
    else:
        print("FAILED to create PDF. Stderr:", result.stderr)

if __name__ == "__main__":
    export_pdf()
