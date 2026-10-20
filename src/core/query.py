"""Xử lý câu hỏi trước/sau truy xuất: nhận diện câu hỏi nối tiếp, mở rộng truy vấn, lọc ngữ cảnh lạc đề."""

import logging
import re
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


def is_followup_query(q: str) -> bool:
    """Kiểm tra câu hỏi có phải là câu hỏi nối tiếp (follow-up) cần ngữ cảnh trước không."""
    q_lower = q.lower().strip()
    words = q.split()

    # Rất ngắn (<= 5 từ) hầu như luôn là follow-up
    if len(words) <= 5:
        return True

    start_triggers = (
        "thế còn", "còn ", "còn", "vậy ", "vậy thì", "thế thì", "thế ", "nếu ",
        "nếu vậy", "trường hợp ", "đối với ",
        "có cần", "có phải", "có được", "có yêu cầu", "có bị", "có tính",
        "có áp dụng", "có bắt buộc", "có mất", "có cho",
        "bao nhiêu", "mức bao nhiêu", "ở đâu", "khi nào", "hạn chót", "thời hạn",
        "bao lâu", "chi phí", "học phí", "mức tiền", "tiền thưởng", "tiền phạt",
        "hồ sơ gồm", "thủ tục gồm", "giấy tờ gì", "cần những gì", "ai được",
        "có được nhận", "có được xét", "có được đăng ký", "có bị cấm", "có bị hủy"
    )
    if any(q_lower.startswith(t) for t in start_triggers):
        return True

    end_triggers = (
        "được không?", "được không", "thì sao?", "thì sao", "thế nào?", "thế nào",
        "như thế nào?", "như thế nào", "là bao nhiêu?", "là bao nhiêu", "ở đâu?", "ở đâu",
        "khi nào?", "khi nào", "bao nhiêu tiền?", "bao nhiêu tiền", "không?", "không"
    )
    if any(q_lower.endswith(t) for t in end_triggers) and len(words) <= 10:
        return True

    pronoun_triggers = [
        "nó", "loại này", "mức này", "trường hợp này", "khoản này", "việc này",
        "mục này", "đoạn này", "điều này", "chứng chỉ này", "học bổng này",
        "môn này", "học phần này", "kỳ này", "năm này"
    ]
    if any(p in q_lower for p in pronoun_triggers):
        return True

    return False


def expand_academic_query(query: str) -> str:
    """Mở rộng câu hỏi từ ngôn ngữ đời thường/từ lóng sinh viên sang thuật ngữ quy chế chuẩn của TDTU.
    
    Giúp BM25 và Vector Search bắt trúng chính xác các Điều/Khoản trong quy chế ngay cả khi
    sinh viên dùng từ thông dụng không trùng tên chương/điều (VD: 'bảo lưu' -> 'Điều 16. Nghỉ học tạm thời').
    """
    if not query:
        return query

    import re
    q_lower = query.lower()
    expanded_terms = []

    # 1. Bảo lưu học tập -> Nghỉ học tạm thời Điều 16
    if any(k in q_lower for k in ["bảo lưu", "bao luu", "tạm dừng học", "nghỉ một học kỳ", "nghỉ 1 học kỳ"]):
        if not any(k in q_lower for k in ["nghỉ học tạm thời", "điều 16"]):
            expanded_terms.append("nghỉ học tạm thời Điều 16 bảo lưu kết quả học tập")

    # 2. Cải thiện điểm / Học lại -> Điều 14
    if any(k in q_lower for k in ["học cải thiện", "cải thiện điểm", "học lại", "hoc lai"]):
        if "điều 14" not in q_lower:
            expanded_terms.append("học lại học cải thiện điểm Điều 14")

    # 3. Rút môn học -> Điều 13
    if any(k in q_lower for k in ["rút môn", "rut mon", "hủy môn"]):
        if "điều 13" not in q_lower:
            expanded_terms.append("rút môn học Điều 13")

    # 4. Hoãn thi -> Điểm H Điều 25
    if any(k in q_lower for k in ["hoãn thi", "hoan thi", "vắng thi"]):
        if "điều 25" not in q_lower:
            expanded_terms.append("hoãn thi điểm H vắng thi Điều 25")

    # 5. Cảnh báo học vụ / Buộc thôi học -> Điều 17
    if any(k in q_lower for k in ["buộc thôi học", "buoc thoi hoc", "cảnh báo học vụ", "bị đuổi học"]):
        if "điều 17" not in q_lower:
            expanded_terms.append("cảnh báo học tập buộc thôi học Điều 17")

    # 6. Hạ bậc tốt nghiệp / Xếp loại tốt nghiệp -> Điều 31
    if any(k in q_lower for k in ["hạ bậc", "ha bac", "xếp loại tốt nghiệp", "hạng tốt nghiệp"]):
        if "điều 31" not in q_lower:
            expanded_terms.append("hạng tốt nghiệp hạ bậc tốt nghiệp Điều 31")

    # 7. Học vượt / rút ngắn tiến độ -> Điều 5
    if any(k in q_lower for k in ["học vượt", "hoc vuot", "vượt tiến độ", "rút ngắn tiến độ"]):
        if "điều 5" not in q_lower:
            expanded_terms.append("thời gian đào tạo rút ngắn tiến độ Điều 5")

    # 8. Chuẩn đầu ra -> Điều 30
    if any(k in q_lower for k in ["chuẩn đầu ra", "chứng chỉ tiếng anh", "chứng chỉ toeic", "chứng chỉ tin học"]):
        if "điều 30" not in q_lower:
            expanded_terms.append("chuẩn đầu ra công nhận tốt nghiệp Điều 30")

    # 9. Tính điểm trung bình / GPA / ĐTBHK / ĐTBTL -> Điều 27, Điều 24
    if any(k in q_lower for k in ["tính đtb", "tính gpa", "đtbhk", "đtbtl", "điểm trung bình", "tính giúp em đtb", "tính giúp đtb"]):
        if "điều 27" not in q_lower:
            expanded_terms.append("cách tính điểm trung bình học kỳ tích lũy Điều 27 Điều 24")

    if expanded_terms:
        expanded_query = f"{query} {' '.join(expanded_terms)}"
        logger.info("Academic Query Expanded: '%s' -> '%s'", query, expanded_query)
        return expanded_query

    return query


def extract_core_topic(query: str) -> str:
    """Trích xuất từ khóa chủ đề cốt lõi từ câu hỏi gốc (loại bỏ từ nối, từ hỏi)."""
    import re
    q = query.strip()
    # Loại bỏ lời chào / thưa gửi
    q = re.sub(
        r"^(cho tôi hỏi|cho em hỏi|thầy cô cho em hỏi|bạn cho hỏi|ad cho hỏi|vậy|thế|dạ|dạ cho em hỏi|xin cho hỏi)\s*",
        "",
        q,
        flags=re.IGNORECASE,
    ).strip()
    # Loại bỏ cấu trúc khung câu hỏi mở đầu
    q = re.sub(
        r"^(điều kiện để|điều kiện|quy định về|quy định|thủ tục để|thủ tục|tiêu chí để|tiêu chí|tiêu chuẩn để|tiêu chuẩn|hướng dẫn về|thông tin về|cách thức để|làm sao để|muốn hỏi về)\s*",
        "",
        q,
        flags=re.IGNORECASE,
    ).strip()
    # Loại bỏ từ để hỏi ở cuối
    q = re.sub(
        r"(\s+(là gì|như thế nào|thế nào|ra sao|ở đâu|khi nào|bao nhiêu|như sao|được không|không|ạ)[\?\.]*)+$",
        "",
        q,
        flags=re.IGNORECASE,
    ).strip()
    return q


def contextualize_query(question: str, history: Optional[List[Dict]] = None) -> str:
    """Tái tạo truy vấn độc lập (standalone query) kết hợp với chủ đề gốc trong lịch sử chat.

    Giải quyết triệt để 'topic drift': Khi người dùng hỏi nối tiếp nhiều lượt
    (Lượt 1: 'Điều kiện học bổng KKHT?', Lượt 2: 'có yêu cầu ĐRL không?', Lượt 3: 'mức tiền thưởng bao nhiêu?'),
    hệ thống sẽ dò ngược để tìm đúng câu hỏi chủ đề gốc (Anchor Question) thay vì chỉ ghép với câu kế trước,
    tránh làm mất từ khóa chủ đề 'học bổng' trong Vector DB.
    """
    if not history or not question:
        return question

    import re
    prev_user_questions = [
        h.get("content", "").strip()
        for h in history
        if h.get("role") == "user" and h.get("content", "").strip()
    ]
    if not prev_user_questions:
        return question

    if not is_followup_query(question):
        return question

    # Dò ngược tìm câu hỏi chủ đề độc lập gần nhất (Anchor question)
    anchor_q = None
    for q in reversed(prev_user_questions):
        if not is_followup_query(q):
            anchor_q = q
            break

    # Nếu tất cả câu trước đều ngắn, dùng câu đầu tiên của phiên chat
    if not anchor_q:
        anchor_q = prev_user_questions[0]

    core_topic = extract_core_topic(anchor_q)

    # Làm sạch các liên từ đầu câu hỏi hiện tại
    clean_curr = re.sub(
        r"^(vậy|thế thì|vậy thì|thế còn|còn|cho em hỏi|cho tôi hỏi|dạ)\s*",
        "",
        question,
        flags=re.IGNORECASE,
    ).strip()

    contextualized = f"{core_topic} {clean_curr}"
    logger.info("Contextualized query from '%s' to '%s' (Anchor: '%s')", question, contextualized, anchor_q)
    return contextualized


def filter_irrelevant_contexts(
    question: str,
    contexts: List[Dict],
    rule_type: Optional[str] = None,
    max_retrieved: int = 4,
) -> List[Dict]:
    """Lọc bỏ các context rác, chéo chủ đề (cross-domain noise) làm loãng và gây mâu thuẫn cho LLM.

    Ví dụ:
      - Khi câu hỏi về 'Tốt nghiệp / Hạ bậc tốt nghiệp', các văn bản về 'Thư khen' hoặc 'Học bổng'
        thường có các điều kiện ngặt nghèo ('không được kỷ luật từ khiển trách trở lên', 'không thi lại lần 2').
        Nếu đưa vào ngữ cảnh, LLM sẽ bị nhầm lẫn giữa xét Thư khen và xét Tốt nghiệp!
      - Khi câu hỏi về 'Học bổng', loại trừ các văn bản về hạ bậc tốt nghiệp.
    """
    if not contexts:
        return []

    q_lower = question.lower()

    # 1. Nhận diện miền chủ đề chính
    is_graduation = (
        rule_type in ("graduation_downgrade", "graduation_classification")
        or any(k in q_lower for k in ["tốt nghiệp", "tot nghiep", "hạ bậc", "ha bac", "cấp bằng"])
    )
    is_academic_warning_or_gpa = (
        rule_type in ("academic_warning", "gpa_calculation")
        or any(k in q_lower for k in ["cảnh báo học vụ", "buộc thôi học", "điểm trung bình học kỳ", "đtbhk", "gpa", "tính gpa", "tính điểm", "hệ 4", "thang 4"])
    )
    is_scholarship = (
        rule_type == "scholarship_qualification"
        or any(k in q_lower for k in ["học bổng", "hoc bong", "suất học bổng"])
    )
    is_commendation = any(k in q_lower for k in ["thư khen", "thu khen", "khen thưởng học tập"])

    is_leave_of_absence = any(k in q_lower for k in [
        "bảo lưu", "bao luu", "nghỉ học tạm thời", "tạm dừng học", "thôi học", "nghi hoc tam thoi"
    ])

    # Xác định các từ khóa tên tài liệu cần loại trừ
    negative_doc_keywords: List[str] = []
    if (is_graduation or is_academic_warning_or_gpa) and not (is_scholarship or is_commendation):
        # Câu hỏi thuần về tốt nghiệp hoặc cảnh báo học vụ/GPA -> KHÔNG cho các văn bản thư khen, học bổng gây nhiễu
        negative_doc_keywords = [
            "thư khen", "thu_khen", "th_khen",
            "học bổng", "hoc_bong", "h_c_b_ng",
            "miễn giảm học phí", "hoc_phi",
        ]
    elif is_leave_of_absence and not (is_scholarship or is_commendation):
        # Câu hỏi về nghỉ học tạm thời / bảo lưu -> Loại trừ các văn bản học bổng, thư khen, ký túc xá gây nhiễu
        negative_doc_keywords = [
            "thư khen", "thu_khen", "th_khen",
            "học bổng", "hoc_bong", "h_c_b_ng",
            "miễn giảm học phí", "hoc_phi",
            "ký túc xá", "khen thưởng", "nội trú",
        ]
    elif is_scholarship and not (is_graduation or is_academic_warning_or_gpa):
        negative_doc_keywords = ["hạ bậc tốt nghiệp", "ha_bac", "tot_nghiep"]
    elif is_commendation and not (is_graduation or is_academic_warning_or_gpa):
        negative_doc_keywords = ["hạ bậc tốt nghiệp", "ha_bac", "tot_nghiep"]

    # Lọc bỏ các chunk thuộc tài liệu loại trừ
    filtered = []
    for c in contexts:
        source_name = str(c.get("metadata", {}).get("source", "")).lower()
        chunk_id = str(c.get("chunk_id", "")).lower()
        article_name = str(c.get("metadata", {}).get("article", "")).lower()

        is_negative = any(neg in source_name or neg in chunk_id or neg in article_name for neg in negative_doc_keywords)
        if not is_negative:
            filtered.append(c)
        else:
            logger.info("Filtered out cross-domain noise chunk: source='%s', article='%s', id='%s'", source_name, article_name, chunk_id)

    # Nếu lọc quá tay khiến không còn context nào, fallback về danh sách gốc
    if not filtered:
        filtered = contexts

    # Nếu là câu hỏi về nghỉ học tạm thời / bảo lưu, ưu tiên các chunk thuộc Điều 16 lên đầu
    if is_leave_of_absence:
        filtered.sort(
            key=lambda x: (
                0 if "16" in str(x.get("metadata", {}).get("article", "")) or "điều 16" in str(x.get("text", "")).lower() else 1
            )
        )

    return filtered[:max_retrieved]
