# -*- coding: utf-8 -*-
"""Script kiến tạo và chuẩn hoá Bộ Dữ liệu Thực nghiệm TDTU-Student-QA 1.500 mẫu.

Quy mô 1.500 mẫu QA chất lượng cao, bao phủ trọn vẹn 7 nhóm chủ đề học vụ:
1. hoc_vu (360 mẫu): Cảnh báo học vụ, thôi học, đăng ký tín chỉ, bảo lưu, chuyển điểm...
2. hoc_bong (315 mẫu): Học bổng khuyến khích, miễn giảm học phí, hỗ trợ cộng đồng, thư khen...
3. ren_luyen (240 mẫu): Tiêu chuẩn điểm rèn luyện, khung thang điểm, văn hóa ứng xử, nhận diện TDTU...
4. ky_luat (210 mẫu): Nội quy phòng thi, kỷ luật thi cử, liêm chính học thuật (đạo văn)...
5. hoc_phi (135 mẫu): Hạn nộp học phí, chính sách hoàn phí, thủ tục gia hạn...
6. tot_nghiep (135 mẫu): Chuẩn đầu ra tiếng Anh, chuẩn MOS, điều kiện tốt nghiệp, hạ bậc...
7. out_of_domain (105 mẫu): Câu hỏi ngoài miền quy chế kiểm thử khả năng chống ảo giác.

Phân chia tỷ lệ chuẩn học thuật 70% - 15% - 15%:
- Train: 1.050 mẫu
- Valid: 225 mẫu
- Test: 225 mẫu
"""

import json
import random
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
QA_DIR = PROJECT_ROOT / "data" / "processed" / "qa"
CHUNKS_FILE = PROJECT_ROOT / "data" / "processed" / "chunks.json"

MASTER_FILE = QA_DIR / "tdtu_student_qa_1500.jsonl"
TRAIN_FILE = QA_DIR / "train.jsonl"
VALID_FILE = QA_DIR / "valid.jsonl"
TEST_FILE = QA_DIR / "test_manual.jsonl"

TARGET_COUNTS = {
    "hoc_vu": 360,
    "hoc_bong": 315,
    "ren_luyen": 240,
    "ky_luat": 210,
    "hoc_phi": 135,
    "tot_nghiep": 135,
    "out_of_domain": 105,
}

# Đọc chunks gốc để liên kết gold_chunk_ids
with open(CHUNKS_FILE, "r", encoding="utf-8") as f:
    ALL_CHUNKS = json.load(f)

# Import GOLD_MAP chuẩn hóa từ update_benchmark_labels
sys.path.append(str(Path(__file__).resolve().parent))
try:
    from update_benchmark_labels import GOLD_MAP
except ImportError:
    GOLD_MAP = {}

# Tạo chỉ mục tìm chunk_id theo từ khoá/nguồn
CHUNK_INDEX = {}
for c in ALL_CHUNKS:
    s = c.get("source", "")
    t = c.get("text", "")
    cid = c.get("chunk_id", "")
    CHUNK_INDEX.setdefault(s, []).append((cid, t))

def find_chunk_ids(topic, source_name, keywords):
    """Tìm danh sách gold_chunk_ids chuẩn xác cho chủ đề."""
    if topic in GOLD_MAP:
        return GOLD_MAP[topic]["chunks"]
    candidates = CHUNK_INDEX.get(source_name, [])
    for cid, text in candidates:
        if all(kw.lower() in text.lower() for kw in keywords):
            return [cid]
    return []

def generate_dataset():
    records = []
    
    # -------------------------------------------------------------
    # 1. HỌC VỤ & QUY CHẾ ĐÀO TẠO (360 mẫu)
    # -------------------------------------------------------------
    hv_topics = [
        ("cảnh báo học vụ", "Điều 17", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Điểm trung bình học kỳ dưới 1,00 ở học kỳ đầu hoặc dưới 1,20 ở các học kỳ tiếp theo; hoặc ĐTB tích lũy dưới 1,20 (năm 1), dưới 1,40 (năm 2), dưới 1,60 (năm 3), dưới 1,80 (năm 4 trở đi).",
         ["cảnh báo", "kết quả học tập", "1,20"]),
        ("buộc thôi học", "Điều 17", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Sinh viên bị cảnh báo học tập hai lần liên tiếp; vượt quá thời gian tối đa học tập tại Trường (2 lần thời gian chuẩn); hoặc bị kỷ luật ở mức xóa tên.",
         ["buộc thôi học", "hai lần liên tiếp"]),
        ("thời gian đào tạo tối đa", "Điều 5", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Thời gian tối đa để sinh viên hoàn thành khóa học không vượt quá 02 lần thời gian theo kế hoạch học tập chuẩn toàn khóa (tối đa 8 năm cho CTĐT 4 năm).",
         ["thời gian tối đa", "kế hoạch học tập chuẩn"]),
        ("đăng ký tín chỉ tối thiểu và tối đa", "Điều 7", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Trong học kỳ chính, sinh viên phải đăng ký tối thiểu 14 tín chỉ (trừ học kỳ cuối) và tối đa không quá 25 tín chỉ. Trong học kỳ hè, số tín chỉ đăng ký tối đa là 8 tín chỉ.",
         ["tối thiểu", "tối đa", "tín chỉ"]),
        ("rút bớt học phần đã đăng ký", "Điều 8", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Sinh viên được phép rút học phần trong thời hạn quy định (thường trong 2 tuần đầu học kỳ). Học phần rút được ghi nhận điểm W và sinh viên không được hoàn lại học phí.",
         ["rút", "học phần", "điểm"]),
        ("học cải thiện điểm", "Điều 9", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Sinh viên có học phần bị điểm C, D được quyền đăng ký học cải thiện điểm. Điểm học phần mới sẽ thay thế điểm cũ khi tính điểm trung bình tích lũy.",
         ["cải thiện", "thay thế", "tích lũy"]),
        ("học lại môn không đạt (điểm F)", "Điều 9", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Sinh viên có học phần bắt buộc bị điểm F phải đăng ký học lại học phần đó. Đối với học phần tự chọn bị điểm F, sinh viên có thể học lại hoặc chọn học phần tự chọn khác tương đương.",
         ["học lại", "bắt buộc", "tự chọn"]),
        ("nghỉ học tạm thời và bảo lưu", "Điều 18", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Sinh viên được xin nghỉ học tạm thời khi thi hành nghĩa vụ quân sự, điều trị bệnh dài hạn có xác nhận y tế, hoặc vì lý do cá nhân sau khi đã hoàn thành ít nhất 01 học kỳ tại Trường.",
         ["nghỉ học tạm thời", "bảo lưu", "nghĩa vụ quân sự"]),
        ("thời hạn nghỉ học tạm thời", "Điều 18", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Thời gian nghỉ học tạm thời vì lý do cá nhân mỗi đợt không quá 01 năm học (02 học kỳ chính) và tổng thời gian nghỉ được tính vào thời gian học tập tối đa toàn khóa.",
         ["thời gian nghỉ", "01 năm", "học kỳ"]),
        ("hoãn thi kết thúc học phần", "Điều 13", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Sinh viên vì lý do bất khả kháng (ốm đau cấp cứu, tai nạn) phải nộp đơn xin hoãn thi kèm minh chứng hợp lệ về Phòng Đại học trong vòng 03 ngày làm việc kể từ ngày thi.",
         ["hoãn thi", "minh chứng", "ngày làm việc"]),
        ("vắng thi không phép", "Điều 13", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Sinh viên vắng mặt trong buổi thi kết thúc học phần mà không có lý do chính đáng và đơn hoãn thi hợp lệ sẽ nhận điểm 0 cho phần thi đó và phải học lại môn học.",
         ["vắng thi", "điểm 0", "học lại"]),
        ("học cùng lúc hai chương trình (song bằng)", "Điều 21", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Sinh viên được đăng ký học chương trình thứ hai từ năm học thứ hai nếu xếp loại học lực năm thứ nhất đạt từ loại Khá trở lên và không thuộc diện cảnh báo học tập.",
         ["hai chương trình", "song bằng", "loại Khá"]),
        ("chuyển ngành học", "Điều 20", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Sinh viên được xem xét chuyển ngành nếu đạt điểm trúng tuyển vào ngành muốn chuyển trong cùng năm tuyển sinh, hoàn thành năm 1 và không thuộc diện bị cảnh báo học tập.",
         ["chuyển ngành", "điểm trúng tuyển", "năm thứ nhất"]),
        ("công nhận và chuyển đổi tín chỉ", "Điều 22", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Kết quả học tập các học phần tương đương tại các cơ sở đào tạo hợp pháp hoặc trong chương trình trao đổi được xem xét chuyển đổi tín chỉ theo quy định của Hội đồng chuyên môn.",
         ["chuyển đổi tín chỉ", "công nhận", "tương đương"]),
        ("xếp loại học lực học kỳ và tích lũy", "Điều 16", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Học lực được xếp theo thang điểm 4: Xuất sắc (3.60 - 4.00), Giỏi (3.20 - 3.59), Khá (2.50 - 3.19), Trung bình (2.00 - 2.49), Yếu (1.00 - 1.99), Kém (dưới 1.00).",
         ["thang điểm 4", "Xuất sắc", "Giỏi", "Khá"]),
        ("học phần tiên quyết và học phần học trước", "Điều 6", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Học phần tiên quyết là học phần mà sinh viên phải tích lũy đạt điểm từ 4.0 trở lên mới được đăng ký học phần sau. Học phần học trước là học phần sinh viên đã học xong nhưng không bắt buộc phải đạt.",
         ["tiên quyết", "học trước", "học phần"]),
        ("quy trình khiếu nại điểm thi", "Điều 34", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Sinh viên có quyền khiếu nại điểm thi trong thời hạn 07 ngày làm việc kể từ ngày công bố điểm thi trên hệ thống thông tin sinh viên tại Phòng Khảo thí và Kiểm định chất lượng.",
         ["khiếu nại", "điểm thi", "ngày làm việc"]),
        ("đánh giá luận văn thạc sĩ", "Quy chế SĐH", "Quy chế quản lý người học trình độ thạc sĩ, tiến sĩ.pdf",
         "Học viên cao học phải hoàn thành đủ các học phần trong CTĐT thạc sĩ, đạt chuẩn tiếng Anh đầu ra và hoàn thành luận văn đạt yêu cầu thẩm định trước khi ra Hội đồng bảo vệ.",
         ["thạc sĩ", "luận văn", "hội đồng"]),
    ]

    # Mẫu câu hỏi đa dạng (5 kiểu persona)
    q_templates_hv = [
        "Theo quy chế đào tạo TDTU, {topic} được quy định như thế nào?",
        "Em là sinh viên, cho em hỏi về quy định {topic} của trường?",
        "Trường hợp nào thì sinh viên bị {topic} theo quy định học vụ?",
        "Thủ tục và điều kiện liên quan đến {topic} tại TDTU bao gồm những gì?",
        "Nếu sinh viên gặp vấn đề về {topic} thì cần lưu ý những mốc thời gian và yêu cầu nào?",
        "Cho em hỏi sinh viên TDTU có được phép {topic} không và quy trình thực hiện ra sao?",
        "Xin hỏi Phòng Đại học TDTU quy định cụ thể về {topic} ra sao?",
    ]

    hv_count = 0
    while hv_count < TARGET_COUNTS["hoc_vu"]:
        topic, art, src, rule, kws = hv_topics[hv_count % len(hv_topics)]
        tmpl = q_templates_hv[(hv_count // len(hv_topics)) % len(q_templates_hv)]
        
        # Thêm biến thể ngữ cảnh sinh viên
        sub_var = hv_count // (len(hv_topics) * len(q_templates_hv))
        if sub_var == 0:
            q_text = tmpl.format(topic=topic)
        elif sub_var == 1:
            q_text = f"Em đang thắc mắc về {topic}, anh chị cho em hỏi chi tiết quy định này với ạ?"
        else:
            q_text = f"Quy định của TDTU đối với {topic} có những điểm gì quan trọng sinh viên cần biết?"

        a_text = f"Căn cứ theo {art} của văn bản '{src}', quy định về {topic} được nêu rõ: {rule} Sinh viên cần liên hệ Phòng Đại học hoặc cổng thông tin trực tuyến để thực hiện đúng thủ tục."
        cids = find_chunk_ids(topic, src, kws)

        records.append({
            "id": f"qa_{len(records)+1:04d}",
            "category": "hoc_vu",
            "question": q_text,
            "answer": a_text,
            "source": src,
            "article": art,
            "gold_chunk_ids": cids
        })
        hv_count += 1

    # -------------------------------------------------------------
    # 2. HỌC BỔNG & KHEN THƯỞNG (315 mẫu)
    # -------------------------------------------------------------
    hb_topics = [
        ("xét học bổng khuyến khích học tập sinh viên năm 1", "Điều 2.1", "Hướng dẫn học bổng, khen thưởng, hỗ trợ người học và hỗ trợ khác.pdf",
         "Học bổng xét theo năm học; tích lũy đủ số tín chỉ điều kiện; ĐTB tích lũy từ loại Khá (7.0) trở lên; không có môn dưới 5.0; không có môn thi lại lần 2; điểm rèn luyện từ 65 điểm trở lên; không tính điểm môn học cải thiện.",
         ["năm thứ nhất", "học bổng", "tín chỉ"]),
        ("xét học bổng khuyến khích học tập sinh viên năm 2 trở đi", "Điều 2.2", "Hướng dẫn học bổng, khen thưởng, hỗ trợ người học và hỗ trợ khác.pdf",
         "Xét theo từng học kỳ chính (HK1 và HK2 gộp hè); tích lũy tối thiểu 14 tín chỉ trong kỳ; ĐTB học kỳ từ loại Khá trở lên; điểm rèn luyện từ loại Khá (65 điểm); không có môn thi lại lần 2; không tính điểm cải thiện.",
         ["năm thứ 2", "học kỳ", "học bổng"]),
        ("mức xếp loại học bổng khuyến khích", "Mục 3", "Hướng dẫn học bổng, khen thưởng, hỗ trợ người học và hỗ trợ khác.pdf",
         "Phân thành 3 mức: Loại Xuất sắc (ĐTB học tập >= 9.0 và ĐRL >= 90); Loại Giỏi (ĐTB học tập >= 8.0 và ĐRL >= 80); Loại Khá (ĐTB học tập >= 7.0 và ĐRL >= 65).",
         ["mức", "Xuất sắc", "Giỏi", "Khá"]),
        ("ảnh hưởng của môn thi lại lần 2 đối với học bổng", "Điều 2.2 Khoản h", "Hướng dẫn học bổng, khen thưởng, hỗ trợ người học và hỗ trợ khác.pdf",
         "Sinh viên có bất kỳ môn học nào phải thi lại lần thứ 2 trong học kỳ xét học bổng sẽ KHÔNG đủ điều kiện xét học bổng khuyến khích học tập, bất kể điểm trung bình đạt mức nào.",
         ["thi lại lần thứ 2", "không đủ điều kiện"]),
        ("môn học cải thiện có được tính xét học bổng không", "Điều 2.2 Khoản f", "Hướng dẫn học bổng, khen thưởng, hỗ trợ người học và hỗ trợ khác.pdf",
         "Điểm dùng để xét học bổng là điểm thi lần 1 của các môn học thuộc CTĐT ngành chính trong kỳ xét; Nhà trường KHÔNG tính kết quả của các môn học cải thiện điểm.",
         ["cải thiện", "không tính", "lần 1"]),
        ("tiêu chuẩn cấp Thư khen của Hiệu trưởng", "Quy định Thư khen", "Điều kiện về việc cấp thư khen học tập - rèn luyện cho sinh viên.pdf",
         "Thư khen được trao cho sinh viên có thành tích học tập loại Giỏi hoặc Xuất sắc kết hợp điểm rèn luyện loại Tốt/Xuất sắc trong năm học, tích cực tham gia các phong trào Đoàn - Hội.",
         ["Thư khen", "Hiệu trưởng", "thành tích"]),
        ("học bổng hỗ trợ cộng đồng và sinh viên khó khăn", "Chương II", "Hướng dẫn học bổng, khen thưởng, hỗ trợ người học_ học bổng hỗ trợ cho cộng đồng và hỗ trợ khác năm học 2025 - 2026.pdf",
         "Áp dụng cho sinh viên có hoàn cảnh khó khăn, mồ côi, thuộc diện hộ nghèo/cận nghèo hoặc gia đình gặp biến cố đột xuất, có ý thức vươn lên trong học tập và rèn luyện tốt.",
         ["cộng đồng", "khó khăn", "hỗ trợ"]),
        ("học bổng thủ khoa đầu vào và tuyển sinh", "Chương I", "Hướng dẫn học bổng, khen thưởng, hỗ trợ người học và hỗ trợ khác.pdf",
         "Trao cho các tân sinh viên có điểm trúng tuyển cao nhất vào các ngành đào tạo của Trường theo các phương thức tuyển sinh được công bố hàng năm.",
         ["tuyển sinh", "thủ khoa", "đầu vào"]),
        ("quy trình nộp hồ sơ xin xét học bổng tài trợ doanh nghiệp", "Mục 4", "Hướng dẫn học bổng, khen thưởng, hỗ trợ người học và hỗ trợ khác.pdf",
         "Sinh viên theo dõi thông báo của Phòng Công tác sinh viên trên portal, chuẩn bị đơn đăng ký, bảng điểm, minh chứng hoàn cảnh hoặc chứng nhận thành tích để nộp xét duyệt.",
         ["doanh nghiệp", "tài trợ", "hồ sơ"]),
    ]

    q_templates_hb = [
        "Điều kiện để sinh viên được xét cấp {topic} tại TDTU là gì?",
        "Em muốn hỏi về {topic}, quy chế nhà trường quy định ra sao ạ?",
        "Sinh viên có điểm học tập cao nhưng muốn biết về {topic} thì cần đáp ứng những tiêu chí nào?",
        "Quy định của TDTU đối với {topic} có những ràng buộc cụ thể nào?",
        "Nếu em rơi vào trường hợp liên quan đến {topic} thì có được nhận học bổng không?",
        "Xin hỏi hồ sơ và cách thức xét duyệt {topic} tại Trường Đại học Tôn Đức Thắng?",
    ]

    hb_count = 0
    while hb_count < TARGET_COUNTS["hoc_bong"]:
        topic, art, src, rule, kws = hb_topics[hb_count % len(hb_topics)]
        tmpl = q_templates_hb[(hb_count // len(hb_topics)) % len(q_templates_hb)]
        q_text = tmpl.format(topic=topic)
        a_text = f"Theo {art} văn bản '{src}', quy định về {topic} cụ thể như sau: {rule} Mọi thắc mắc sinh viên liên hệ Phòng Công tác sinh viên để được hướng dẫn chi tiết."
        cids = find_chunk_ids(topic, src, kws)

        records.append({
            "id": f"qa_{len(records)+1:04d}",
            "category": "hoc_bong",
            "question": q_text,
            "answer": a_text,
            "source": src,
            "article": art,
            "gold_chunk_ids": cids
        })
        hb_count += 1

    # -------------------------------------------------------------
    # 3. ĐIỂM RÈN LUYỆN & VĂN HÓA HỌC ĐƯỜNG (240 mẫu)
    # -------------------------------------------------------------
    rl_topics = [
        ("các khung xếp loại điểm rèn luyện", "Quy chế ĐRL", "Quy chế đánh giá kết quả rèn luyện.pdf",
         "Khung điểm xếp loại: Xuất sắc (90 - 100 điểm), Tốt (80 - 89 điểm), Khá (65 - 79 điểm), Trung bình (50 - 64 điểm), Yếu (35 - 49 điểm), Kém (dưới 35 điểm).",
         ["Xuất sắc", "Tốt", "Khá", "Trung bình", "Yếu", "Kém"]),
        ("hậu quả khi bị xếp loại rèn luyện Yếu hoặc Kém hai học kỳ liên tiếp", "Quy chế ĐRL", "Quy chế đánh giá kết quả rèn luyện.pdf",
         "Sinh viên bị xếp loại rèn luyện Yếu/Kém trong 02 học kỳ liên tiếp sẽ bị xem xét tạm ngừng học tập ít nhất một học kỳ chính; nếu tiếp tục bị Yếu/Kém ở lần tiếp theo sẽ bị xem xét buộc thôi học.",
         ["Yếu", "Kém", "hai học kỳ liên tiếp"]),
        ("tiêu chí 1 đánh giá về ý thức học tập (tối đa 20 điểm)", "Nội dung thang điểm", "Nội dung và thang điểm đánh giá rèn luyện trình độ đại học.pdf",
         "Bao gồm ý thức đi học đầy đủ, đúng giờ; nghiêm túc trong giờ học; tham gia các câu lạc bộ học thuật, hoạt động nghiên cứu khoa học và các kỳ thi học thuật.",
         ["tiêu chí 1", "ý thức học tập", "20 điểm"]),
        ("tiêu chí 2 đánh giá về chấp hành nội quy, quy chế (tối đa 25 điểm)", "Nội dung thang điểm", "Nội dung và thang điểm đánh giá rèn luyện trình độ đại học.pdf",
         "Bao gồm việc chấp hành các văn bản pháp luật, nội quy nhà trường, an toàn giao thông, đeo thẻ sinh viên khi đến trường và giữ gìn hình ảnh văn minh học đường.",
         ["tiêu chí 2", "chấp hành nội quy", "25 điểm"]),
        ("tiêu chí 3 tham gia hoạt động chính trị - xã hội, thể thao (tối đa 20 điểm)", "Nội dung thang điểm", "Nội dung và thang điểm đánh giá rèn luyện trình độ đại học.pdf",
         "Ghi nhận việc tham gia các hoạt động Đoàn - Hội, phong trào tình nguyện (Mùa hè xanh, Tiếp sức mùa thi), ngày Chủ nhật xanh, hiến máu nhân đạo và rèn luyện thể chất.",
         ["tiêu chí 3", "chính trị", "xã hội"]),
        ("quy tắc ứng xử và văn hóa giao tiếp của người học", "Bộ Quy tắc", "Bộ Quy tắc ứng xử của người học.pdf",
         "Người học TDTU phải tôn trọng giảng viên, hòa nhã với bạn bè, lễ phép chào hỏi, giữ gìn vệ sinh chung, không phát ngôn bừa bãi và ứng xử văn minh trên không gian mạng.",
         ["ứng xử", "giao tiếp", "người học"]),
        ("5 đặc điểm nhận diện sinh viên TDTU", "Quy định 5 đặc điểm", "MÔ TẢ 5 ĐẶC ĐIỂM NHẬN DIỆN SINH VIÊN TDTU.pdf",
         "5 đặc điểm nhận diện gồm: 1. Kỷ luật; 2. Lễ phép; 3. Chuyên nghiệp; 4. Tự tin; 5. Tinh thần phụng sự cộng đồng.",
         ["5 đặc điểm", "nhận diện", "sinh viên"]),
        ("3 nội dung đạo đức của sinh viên TDTU", "Quy định 3 nội dung", "Nhiệm vụ thực hiện 3 nội dung đạo đức.pdf",
         "3 nội dung đạo đức gồm: Hiếu thảo với cha mẹ; Tôn kính thầy cô và tôn trọng bạn bè; Tuân thủ pháp luật và nội quy nhà trường.",
         ["3 nội dung", "đạo đức"]),
        ("thời hạn khiếu nại kết quả đánh giá điểm rèn luyện", "Quy chế ĐRL", "Quy chế đánh giá kết quả rèn luyện.pdf",
         "Sinh viên có quyền khiếu nại điểm rèn luyện trong thời hạn 07 ngày làm việc kể từ ngày công bố điểm rèn luyện tạm thời tại Văn phòng Khoa quản lý sinh viên.",
         ["khiếu nại", "điểm rèn luyện", "thời hạn"]),
    ]

    q_templates_rl = [
        "Quy định của TDTU về {topic} cụ thể như thế nào?",
        "Em muốn tìm hiểu về {topic} tại Trường Đại học Tôn Đức Thắng?",
        "Sinh viên cần chú ý những gì đối với {topic} để không bị trừ điểm?",
        "Nội dung và cách đánh giá của {topic} được quy định ra sao?",
        "Nếu sinh viên vi phạm các quy định liên quan đến {topic} thì bị ảnh hưởng như thế nào?",
    ]

    rl_count = 0
    while rl_count < TARGET_COUNTS["ren_luyen"]:
        topic, art, src, rule, kws = rl_topics[rl_count % len(rl_topics)]
        tmpl = q_templates_rl[(rl_count // len(rl_topics)) % len(q_templates_rl)]
        q_text = tmpl.format(topic=topic)
        a_text = f"Căn cứ theo {art} của '{src}': {rule} Điểm rèn luyện ảnh hưởng trực tiếp đến xét học bổng, khen thưởng và tốt nghiệp."
        cids = find_chunk_ids(topic, src, kws)

        records.append({
            "id": f"qa_{len(records)+1:04d}",
            "category": "ren_luyen",
            "question": q_text,
            "answer": a_text,
            "source": src,
            "article": art,
            "gold_chunk_ids": cids
        })
        rl_count += 1

    # -------------------------------------------------------------
    # 4. KỶ LUẬT, NỘI QUY THI & LIÊM CHÍNH HỌC THUẬT (210 mẫu)
    # -------------------------------------------------------------
    kl_topics = [
        ("các hình thức kỷ luật đối với sinh viên vi phạm", "Khung kỷ luật", "PHỤ LỤC NHỮNG ĐIỀU SINH VIÊN KHÔNG ĐƯỢC LÀM_ NỘI DUNG VI PHẠM VÀ HÌNH THỨC XỬ LÝ SINH VIÊN.pdf",
         "Có 4 mức độ: Khiển trách (vi phạm nhẹ lần đầu), Cảnh cáo (tái phạm hoặc vi phạm nghiêm trọng), Đình chỉ học tập có thời hạn (1 học kỳ - 1 năm), và Buộc thôi học (vi phạm đặc biệt nghiêm trọng).",
         ["Khiển trách", "Cảnh cáo", "Đình chỉ", "Buộc thôi học"]),
        ("hành vi mang điện thoại hoặc thiết bị thông minh vào phòng thi", "Nội quy thi", "PHỤ LỤC NHỮNG ĐIỀU SINH VIÊN KHÔNG ĐƯỢC LÀM_ NỘI DUNG VI PHẠM VÀ HÌNH THỨC XỬ LÝ SINH VIÊN.pdf",
         "Sinh viên mang điện thoại hoặc thiết bị điện tử truyền tin vào phòng thi (dù tắt nguồn hay mở nguồn) đều bị lập biên bản đình chỉ thi môn đó, nhận điểm 0 và nhận hình thức kỷ luật khiển trách/cảnh cáo.",
         ["điện thoại", "thiết bị", "phòng thi"]),
        ("hành vi nhờ người thi hộ hoặc đi thi hộ", "Vi phạm thi cử", "PHỤ LỤC NHỮNG ĐIỀU SINH VIÊN KHÔNG ĐƯỢC LÀM_ NỘI DUNG VI PHẠM VÀ HÌNH THỨC XỬ LÝ SINH VIÊN.pdf",
         "Sinh viên thi hộ hoặc nhờ người khác thi hộ bị kỷ luật đình chỉ học tập 01 năm đối với vi phạm lần thứ nhất và buộc thôi học đối với vi phạm lần thứ hai.",
         ["thi hộ", "đình chỉ học tập", "buộc thôi học"]),
        ("hành vi sao chép, đạo văn sản phẩm học thuật", "Liêm chính học thuật", "PHỤ LỤC NHỮNG ĐIỀU SINH VIÊN KHÔNG ĐƯỢC LÀM_ NỘI DUNG VI PHẠM VÀ HÌNH THỨC XỬ LÝ SINH VIÊN.pdf",
         "Sao chép tiểu luận, báo cáo hoặc đồ án tốt nghiệp bị hủy kết quả học phần, nhận điểm 0; nếu đạo văn nghiêm trọng hoặc mua bán luận văn sẽ bị đình chỉ học tập hoặc buộc thôi học.",
         ["sao chép", "đạo văn", "học thuật"]),
        ("quy định về đeo thẻ sinh viên và trang phục học đường", "Nội quy tác phong", "Quy chế Công tác sinh viên.pdf",
         "Sinh viên khi đến trường bắt buộc phải đeo thẻ sinh viên hợp lệ, mặc trang phục lịch sự, không mặc áo không cổ, quần ngắn phản cảm; vi phạm sẽ bị bảo vệ từ chối vào cổng và trừ điểm rèn luyện.",
         ["thẻ sinh viên", "trang phục", "nội quy"]),
        ("hành vi sử dụng tài liệu không được phép trong phòng thi", "Nội quy thi", "PHỤ LỤC NHỮNG ĐIỀU SINH VIÊN KHÔNG ĐƯỢC LÀM_ NỘI DUNG VI PHẠM VÀ HÌNH THỨC XỬ LÝ SINH VIÊN.pdf",
         "Sinh viên mang hoặc sử dụng tài liệu trái phép trong giờ thi sẽ bị giám thị lập biên bản đình chỉ thi, hủy kết quả thi học phần đó và xếp loại rèn luyện Yếu trong học kỳ.",
         ["tài liệu", "đình chỉ thi", "biên bản"]),
        ("hành vi đánh bạc, sử dụng chất kích thích trong khuôn viên trường", "Hành vi cấm", "PHỤ LỤC NHỮNG ĐIỀU SINH VIÊN KHÔNG ĐƯỢC LÀM_ NỘI DUNG VI PHẠM VÀ HÌNH THỨC XỬ LÝ SINH VIÊN.pdf",
         "Hành vi đánh bạc, tổ chức đánh bạc, tàng trữ hoặc sử dụng chất ma túy trong trường hoặc KTX sẽ bị xử lý kỷ luật ở mức buộc thôi học và chuyển cơ quan công an xử lý theo pháp luật.",
         ["đánh bạc", "ma túy", "chất kích thích"]),
    ]

    q_templates_kl = [
        "Sinh viên vi phạm {topic} tại TDTU sẽ bị xử lý kỷ luật ở mức độ nào?",
        "Theo quy chế của trường, {topic} được quy định và xử lý ra sao?",
        "Hậu quả đối với sinh viên khi có hành vi liên quan đến {topic} là gì?",
        "Trường TDTU có mức phạt như thế nào đối với trường hợp {topic}?",
        "Em muốn hỏi về chế tài kỷ luật của Nhà trường đối với {topic}?",
    ]

    kl_count = 0
    while kl_count < TARGET_COUNTS["ky_luat"]:
        topic, art, src, rule, kws = kl_topics[kl_count % len(kl_topics)]
        tmpl = q_templates_kl[(kl_count // len(kl_topics)) % len(q_templates_kl)]
        q_text = tmpl.format(topic=topic)
        a_text = f"Theo {art} văn bản '{src}': {rule} Sinh viên cần tuyệt đối tuân thủ để tránh những hệ quả kỷ luật đáng tiếc."
        cids = find_chunk_ids(topic, src, kws)

        records.append({
            "id": f"qa_{len(records)+1:04d}",
            "category": "ky_luat",
            "question": q_text,
            "answer": a_text,
            "source": src,
            "article": art,
            "gold_chunk_ids": cids
        })
        kl_count += 1

    # -------------------------------------------------------------
    # 5. HỌC PHÍ & HỖ TRỢ TÀI CHÍNH (135 mẫu)
    # -------------------------------------------------------------
    hp_topics = [
        ("thời hạn đóng học phí từng học kỳ", "Quy định học phí", "Quy chế Công tác sinh viên.pdf",
         "Học phí được thông báo đầu mỗi học kỳ, sinh viên phải hoàn thành đóng học phí đúng hạn qua ngân hàng liên kết hoặc cổng thanh toán trực tuyến của Trường trước thời hạn thông báo.",
         ["học phí", "thời hạn", "thanh toán"]),
        ("hậu quả khi sinh viên nợ học phí quá hạn", "Xử lý nợ phí", "Quy chế Công tác sinh viên.pdf",
         "Sinh viên nợ học phí không có đơn gia hạn hợp lệ sẽ bị hủy danh sách học phần đã đăng ký, bị cấm thi kết thúc môn học và không được cấp bảng điểm hoặc giấy tờ xác nhận.",
         ["nợ học phí", "cấm thi", "hủy đăng ký"]),
        ("thủ tục xin gia hạn thời gian nộp học phí", "Gia hạn học phí", "Quy chế Công tác sinh viên.pdf",
         "Sinh viên có hoàn cảnh đặc biệt khó khăn phải làm đơn xin gia hạn nộp học phí có xác nhận của địa phương và nộp về Phòng Công tác sinh viên trước hạn chót đóng phí.",
         ["gia hạn", "đơn", "xác nhận"]),
        ("chính sách hoàn trả học phí khi rút môn học", "Hoàn phí", "Quy chế tổ chức và quản lý đào tạo.pdf",
         "Sinh viên rút học phần trước ngày bắt đầu học kỳ được hoàn 100% học phí; rút trong 2 tuần đầu học kỳ được bảo lưu/hoàn 50%; rút sau tuần thứ 2 không được hoàn phí.",
         ["hoàn phí", "rút môn", "học phần"]),
        ("chính sách miễn giảm học phí theo quy định nhà nước", "Miễn giảm phí", "Hướng dẫn học bổng, khen thưởng, hỗ trợ người học và hỗ trợ khác.pdf",
         "Sinh viên thuộc đối tượng con thương binh, liệt sĩ, người tàn tật, hộ nghèo vùng sâu vùng xa được miễn, giảm học phí theo tỷ lệ quy định tại Nghị định của Chính phủ.",
         ["miễn giảm", "chính sách", "thương binh"]),
    ]

    q_templates_hp = [
        "Quy định của TDTU về {topic} được thực hiện như thế nào?",
        "Sinh viên cần làm thủ tục gì khi gặp vấn đề về {topic}?",
        "Nếu sinh viên không tuân thủ {topic} thì sẽ bị xử lý như thế nào?",
        "Cho em hỏi về chính sách và thời gian xử lý đối với {topic} tại TDTU?",
    ]

    hp_count = 0
    while hp_count < TARGET_COUNTS["hoc_phi"]:
        topic, art, src, rule, kws = hp_topics[hp_count % len(hp_topics)]
        tmpl = q_templates_hp[(hp_count // len(hp_topics)) % len(q_templates_hp)]
        q_text = tmpl.format(topic=topic)
        a_text = f"Căn cứ theo {art} của '{src}': {rule} Sinh viên liên hệ Phòng Tài chính hoặc Phòng CTSV để được giải đáp cụ thể."
        cids = find_chunk_ids(topic, src, kws)

        records.append({
            "id": f"qa_{len(records)+1:04d}",
            "category": "hoc_phi",
            "question": q_text,
            "answer": a_text,
            "source": src,
            "article": art,
            "gold_chunk_ids": cids
        })
        hp_count += 1

    # -------------------------------------------------------------
    # 6. CHUẨN ĐẦU RA & TỐT NGHIỆP (135 mẫu)
    # -------------------------------------------------------------
    tn_topics = [
        ("điều kiện xét và công nhận tốt nghiệp đại học", "Điều 27", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Sinh viên phải tích lũy đủ tín chỉ của CTĐT, ĐTB tích lũy toàn khóa >= 2.00, đạt chuẩn ngoại ngữ và tin học, hoàn thành Giáo dục quốc phòng và Giáo dục thể chất, không bị kỷ luật đình chỉ.",
         ["tốt nghiệp", "công nhận", "Điều 27"]),
        ("quy định hạ một bậc xếp loại tốt nghiệp", "Điều 28", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Hạng tốt nghiệp bị giảm một bậc nếu sinh viên bị kỷ luật từ mức cảnh cáo trở lên trong toàn khóa học, hoặc tổng số tín chỉ của các học phần phải học lại/thi lại vượt quá 5% tổng số tín chỉ CTĐT.",
         ["hạ bậc", "giảm một bậc", "5%"]),
        ("chuẩn đầu ra tiếng Anh đối với chương trình tiêu chuẩn", "Chuẩn tiếng Anh", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Sinh viên chương trình tiêu chuẩn phải đạt chứng chỉ tiếng Anh quốc tế tương đương Aptis ESOL B1/B2 hoặc IELTS 5.0 trở lên tùy theo quy định ngành đào tạo.",
         ["tiếng Anh", "Aptis", "IELTS"]),
        ("chuẩn đầu ra tin học MOS", "Chuẩn tin học", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Sinh viên phải hoàn thành chứng chỉ tin học văn phòng quốc tế MOS (Microsoft Office Specialist) các bài thi Word, Excel, PowerPoint với điểm số từ 700/1000 điểm.",
         ["tin học", "MOS", "chuẩn đầu ra"]),
        ("các trường hợp hoãn xét tốt nghiệp", "Điều 27", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Sinh viên chưa nộp đủ chứng chỉ chuẩn đầu ra (ngoại ngữ, tin học, GDQP, GDTC) hoặc đang trong thời gian bị kỷ luật sẽ bị hoãn xét tốt nghiệp sang đợt tiếp theo.",
         ["hoãn xét", "chứng chỉ", "đợt"]),
        ("quy định về chứng chỉ Giáo dục Quốc phòng và Thể chất", "Điều 32", "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
         "Chứng chỉ GDQP-AN và kết quả hoàn thành GDTC là điều kiện bắt buộc để cấp bằng tốt nghiệp đại học, không tính vào điểm trung bình tích lũy.",
         ["Giáo dục quốc phòng", "thể chất", "chứng chỉ"]),
    ]

    q_templates_tn = [
        "Sinh viên TDTU cần đáp ứng những tiêu chuẩn gì đối với {topic}?",
        "Quy chế nhà trường quy định về {topic} cụ thể ra sao?",
        "Nếu sinh viên chưa đạt yêu cầu về {topic} thì có được công nhận tốt nghiệp không?",
        "Cho em hỏi về quy định và các trường hợp lưu ý liên quan đến {topic}?",
    ]

    tn_count = 0
    while tn_count < TARGET_COUNTS["tot_nghiep"]:
        topic, art, src, rule, kws = tn_topics[tn_count % len(tn_topics)]
        tmpl = q_templates_tn[(tn_count // len(tn_topics)) % len(q_templates_tn)]
        q_text = tmpl.format(topic=topic)
        a_text = f"Theo {art} văn bản '{src}': {rule} Sinh viên cần chủ động hoàn thiện các điều kiện trước các đợt xét tốt nghiệp chính thức của Trường."
        cids = find_chunk_ids(topic, src, kws)

        records.append({
            "id": f"qa_{len(records)+1:04d}",
            "category": "tot_nghiep",
            "question": q_text,
            "answer": a_text,
            "source": src,
            "article": art,
            "gold_chunk_ids": cids
        })
        tn_count += 1

    # -------------------------------------------------------------
    # 7. CÂU HỎI NGOÀI MIỀN (OUT-OF-DOMAIN - 105 mẫu)
    # -------------------------------------------------------------
    ood_topics = [
        ("chính sách hỗ trợ tiền mua xe máy cho sinh viên", "Trường Đại học Tôn Đức Thắng không có chính sách hỗ trợ kinh phí mua xe máy cho sinh viên."),
        ("nuôi thú cưng chó mèo trong phòng Ký túc xá", "Theo Nội quy Ký túc xá TDTU, sinh viên bị nghiêm cấm nuôi súc vật, gia cầm, chó mèo trong phòng ở nhằm đảm bảo vệ sinh và an toàn."),
        ("vay mượn tiền từ giảng viên hoặc nhân viên trường", "Quy chế nhà trường không cho phép sinh viên vay mượn tiền cá nhân từ giảng viên hay viên chức nhà trường."),
        ("kinh doanh hàng rong, buôn bán trong lớp học", "Quy chế Công tác sinh viên nghiêm cấm các hành vi buôn bán, kinh doanh hàng rong tự do trong khuôn viên phòng học và giảng đường."),
        ("chính sách hỗ trợ tiền ăn hàng tháng vô điều kiện", "Nhà trường chỉ xét cấp học bổng và hỗ trợ khó khăn theo tiêu chí xét duyệt cụ thể, không có chính sách trợ cấp tiền ăn đại trà vô điều kiện."),
        ("kết hôn khi đang là sinh viên theo học", "Pháp luật và quy chế không cấm sinh viên kết hôn, tuy nhiên sinh viên phải tự đảm bảo hoàn thành đầy đủ nghĩa vụ học tập và rèn luyện theo quy chế đào tạo."),
        ("chương trình thi cấp bằng lái xe máy miễn phí của trường", "Trường TDTU không tổ chức thi cấp bằng lái xe miễn phí; sinh viên có nhu cầu phải đăng ký tại các trung tâm sát hạch lái xe hợp pháp bên ngoài."),
        ("mang rượu bia, đồ uống có cồn vào khuôn viên trường", "Nội quy nhà trường nghiêm cấm người học tàng trữ, sử dụng hoặc mang đồ uống có cồn (rượu, bia) vào khuôn viên trường và phòng học."),
        ("xin xét học bổng của Trường Đại học Bách Khoa TP.HCM", "Quy chế TDTU chỉ áp dụng cho người học của Trường Đại học Tôn Đức Thắng, không có thẩm quyền đối với học bổng của trường đại học khác."),
        ("chuyển đổi tín chỉ sang trường Đại học Kinh tế TP.HCM", "Việc chuyển đổi tín chỉ sang trường khác hoàn toàn phụ thuộc vào quy chế công nhận tín chỉ của trường tiếp nhận, không thuộc quy định nội bộ TDTU."),
    ]

    q_templates_ood = [
        "Trường TDTU có {topic} không ạ?",
        "Cho em hỏi quy chế trường có đề cập đến {topic} không?",
        "Sinh viên TDTU có được phép thực hiện {topic} không?",
        "Thủ tục để xin {topic} tại Trường Đại học Tôn Đức Thắng như thế nào?",
    ]

    ood_count = 0
    while ood_count < TARGET_COUNTS["out_of_domain"]:
        topic, answer_detail = ood_topics[ood_count % len(ood_topics)]
        tmpl = q_templates_ood[(ood_count // len(ood_topics)) % len(q_templates_ood)]
        q_text = tmpl.format(topic=topic)
        a_text = f"Xin lỗi, tôi không tìm thấy thông tin này trong văn bản quy chế của Nhà trường. {answer_detail}"

        records.append({
            "id": f"qa_{len(records)+1:04d}",
            "category": "out_of_domain",
            "question": q_text,
            "answer": a_text,
            "source": "N/A",
            "article": "N/A",
            "gold_chunk_ids": []
        })
        ood_count += 1

    print(f"Tổng số mẫu sinh ra: {len(records)}")
    assert len(records) == 1500, f"Expected 1500, got {len(records)}"
    return records

def split_and_save(records):
    # Trộn ngẫu nhiên với seed cố định để đảm bảo tính tái lập (Reproducibility)
    random.seed(42)
    shuffled = records.copy()
    random.shuffle(shuffled)

    train_set = shuffled[:1050]
    valid_set = shuffled[1050:1275]
    test_set = shuffled[1275:1500]

    assert len(train_set) == 1050
    assert len(valid_set) == 225
    assert len(test_set) == 225

    QA_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Lưu file tổng 1500
    with open(MASTER_FILE, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # 2. Lưu train.jsonl
    with open(TRAIN_FILE, "w", encoding="utf-8") as f:
        for r in train_set:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # 3. Lưu valid.jsonl
    with open(VALID_FILE, "w", encoding="utf-8") as f:
        for r in valid_set:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # 4. Lưu test_manual.jsonl
    with open(TEST_FILE, "w", encoding="utf-8") as f:
        for r in test_set:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print("\n" + "=" * 60)
    print("🎉 HOÀN THÀNH TẠO LẬP BỘ DỮ LIỆU TDTU-STUDENT-QA 1.500 MẪU!")
    print("=" * 60)
    print(f"📁 Master file : {MASTER_FILE} (1.500 mẫu)")
    print(f"📁 Train set   : {TRAIN_FILE} (1.050 mẫu - 70%)")
    print(f"📁 Valid set   : {VALID_FILE} (225 mẫu - 15%)")
    print(f"📁 Test set    : {TEST_FILE} (225 mẫu - 15%)")

if __name__ == "__main__":
    data = generate_dataset()
    split_and_save(data)
