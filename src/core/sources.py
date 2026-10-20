"""Trích dẫn nguồn: xác định số trang PDF và dựng danh sách `sources` trả về cho giao diện."""

import logging
import urllib.parse
from pathlib import Path
from typing import Dict, List

logger = logging.getLogger(__name__)


_PDF_PAGE_CACHE: dict[str, list[str]] = {}  # Cache page texts: filename -> [clean_text_p1, clean_text_p2...]
BOILERPLATE_PATTERNS = (
    "văn bản lưu hành nội bộ",
    "trường đại học tôn đức thắng",
    "cộng hòa xã hội chủ nghĩa việt nam",
    "độc lập - tự do - hạnh phúc",
    "độc lập – tự do – hạnh phúc",
    "phòng đại học",
    "phòng công tác sinh viên",
    "bộ giáo dục và đào tạo",
    "quy định về",
)


def find_page_in_pdf(doc_name: str, snippet: str) -> int:
    """Xác định số trang (1-based) chứa đoạn trích dẫn snippet trong file PDF gốc một cách chính xác.

    Thuật toán:
    1. Lọc bỏ các dòng boilerplate / header lặp lại giữa các trang (như 'văn bản lưu hành nội bộ').
    2. Trích xuất các cụm từ đặc trưng (candidate phrases 4-8 từ) từ các dòng đầu có ý nghĩa của snippet.
       Nếu có cụm từ xuất hiện DUY NHẤT ở đúng 1 trang -> trả về ngay trang đó.
    3. Trích xuất các cụm từ đặc trưng từ phần thân snippet để định vị trang chứa nội dung.
       Nếu tìm thấy trang duy nhất và chunk bắt đầu từ trang trước đó, ưu tiên trang bắt đầu.
    4. Dự phòng: Tính điểm trùng khớp từ vựng (Word Overlap Scoring) trên toàn bộ trang.
    """
    global _PDF_PAGE_CACHE
    if not doc_name or not snippet or doc_name == "N/A":
        return 0

    import re
    project_root = Path(__file__).resolve().parents[2]
    raw_dir = project_root / "data" / "raw"
    doc_path = raw_dir / doc_name
    if not doc_path.exists():
        matches = list(raw_dir.glob(f"*{Path(doc_name).stem[:12]}*.pdf"))
        if matches:
            doc_path = matches[0]
        else:
            return 0

    fname = doc_path.name
    if fname not in _PDF_PAGE_CACHE:
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(doc_path))
            _PDF_PAGE_CACHE[fname] = [
                re.sub(r"\s+", " ", (page.extract_text() or "")).lower().strip()
                for page in reader.pages
            ]
        except Exception as e:
            logger.warning("Không thể đọc trang PDF %s: %s", fname, e)
            return 0

    pages = _PDF_PAGE_CACHE.get(fname, [])
    if not pages:
        return 0

    clean_snippet = re.sub(r"\s+", " ", snippet).lower().strip()
    raw_lines = [re.sub(r"\s+", " ", l).lower().strip() for l in snippet.split("\n")]

    # 1. Lọc các dòng boilerplate ngắn hoặc tiêu đề lặp lại giữa các trang
    meaningful_lines = []
    for l in raw_lines:
        if len(l) < 10:
            continue
        if any(bp in l for bp in BOILERPLATE_PATTERNS) and len(l) < 55:
            continue
        meaningful_lines.append(l)

    # 2. Thử các cụm từ 4-8 từ từ những dòng đầu có ý nghĩa (xác định trang bắt đầu của chunk)
    candidate_phrases = []
    for line in meaningful_lines[:6]:
        words = [w for w in line.split() if len(w) > 1]
        for win_size in (8, 7, 6, 5, 4):
            if len(words) >= win_size:
                for i in range(min(3, len(words) - win_size + 1)):
                    candidate_phrases.append(" ".join(words[i : i + win_size]))

    for phrase in candidate_phrases:
        matches = [idx + 1 for idx, p_text in enumerate(pages) if phrase in p_text]
        if len(matches) == 1:
            return matches[0]

    # 3. Thử các cụm từ từ phần thân của snippet nếu đầu trang bị trôi dạt do định dạng
    for line in meaningful_lines[6:15]:
        words = [w for w in line.split() if len(w) > 1]
        for win_size in (7, 6, 5):
            if len(words) >= win_size:
                for i in range(min(2, len(words) - win_size + 1)):
                    phrase = " ".join(words[i : i + win_size])
                    matches = [idx + 1 for idx, p_text in enumerate(pages) if phrase in p_text]
                    if len(matches) == 1:
                        p = matches[0]
                        # Nếu chunk bắt đầu ở trang trước đó, kiểm tra cụm từ đầu có thuộc trang trước không
                        if p > 1:
                            for ep in candidate_phrases[:3]:
                                if ep in pages[p - 2]:
                                    return p - 1
                        return p

    # 4. Dự phòng: Tính điểm trùng khớp từ vựng (Word overlap)
    snippet_words = set(re.findall(r"\w+", clean_snippet))
    snippet_words = {w for w in snippet_words if len(w) > 2}
    for bp in BOILERPLATE_PATTERNS:
        for bw in bp.split():
            snippet_words.discard(bw)

    if not snippet_words:
        return 1

    page_scores = []
    for idx, p_text in enumerate(pages):
        p_words = set(re.findall(r"\w+", p_text))
        overlap = len(snippet_words.intersection(p_words))
        page_scores.append((idx + 1, overlap))

    page_scores.sort(key=lambda x: x[1], reverse=True)
    best_page, best_score = page_scores[0]
    if best_score > 3:
        if best_page > 1 and len(candidate_phrases) > 0:
            for phrase in candidate_phrases[:3]:
                if phrase in pages[best_page - 2]:
                    return best_page - 1
        return best_page

    return 0


def _build_rule_engine_sources(rule_fact: Dict) -> List[Dict]:
    """Tạo metadata nguồn trích dẫn quy chế chuẩn xác cho từng loại Rule Engine."""
    rule_t = rule_fact.get("rule_type", "")
    if rule_t in ("gpa_calculation", "gpa_formula"):
        doc = "2021_Quy chế tổ chức và quản lý đào tạo.pdf"
        art = "Điều 27 (Khoản 4), Điều 28, Điều 17"
        cls_desc = "Cách tính ĐTBHK, xếp loại học lực và xét cảnh báo học tập"
        url = "/api/documents/raw/2021_Quy%20ch%E1%BA%BF%20t%E1%BB%95%20ch%E1%BB%A9c%20v%C3%A0%20qu%E1%BA%A3n%20l%C3%BD%20%C4%91%C3%A0o%20t%E1%BA%A1o.pdf"
    elif "graduation" in rule_t or rule_t == "graduation_downgrade":
        doc = "2021_Quy chế tổ chức và quản lý đào tạo.pdf"
        art = "Điều 31 (Bảng 4 và Khoản 6)"
        cls_desc = "Quy định xếp loại tốt nghiệp & điều kiện hạ bậc tốt nghiệp"
        url = "/api/documents/raw/2021_Quy%20ch%E1%BA%BF%20t%E1%BB%95%20ch%E1%BB%A9c%20v%C3%A0%20qu%E1%BA%A3n%20l%C3%BD%20%C4%91%C3%A0o%20t%E1%BA%A1o.pdf"
    elif "scholarship" in rule_t:
        doc = "Hướng dẫn học bổng, khen thưởng, hỗ trợ người học_ học bổng hỗ trợ cho cộng đồng và hỗ trợ khác năm học 2025 - 2026.pdf"
        art = "Tiêu chuẩn và điều kiện xét cấp học bổng khuyến khích học tập"
        cls_desc = "Điều kiện ĐTB, ĐRL, số tín chỉ tối thiểu và không bị điểm F"
        url = "/api/documents/raw/H%C6%B0%E1%BB%9Bng%20d%E1%BA%ABn%20h%E1%BB%8Dc%20b%E1%BB%95ng%2C%20khen%20th%C6%B0%E1%BB%9Fng%2C%20h%E1%BB%97%20tr%E1%BB%A3%20ng%C6%B0%E1%BB%9Di%20h%E1%BB%8Dc_%20h%E1%BB%8Dc%20b%E1%BB%95ng%20h%E1%BB%97%20tr%E1%BB%A3%20cho%20c%E1%BB%99ng%20%C4%91%E1%BB%93ng%20v%C3%A0%20h%E1%BB%97%20tr%E1%BB%A3%20kh%C3%A1c%20n%C4%83m%20h%E1%BB%8Dc%202025%20-%202026.pdf"
    elif "warning" in rule_t or rule_t == "academic_warning":
        doc = "2021_Quy chế tổ chức và quản lý đào tạo.pdf"
        art = "Điều 17 (Cảnh báo kết quả học tập)"
        cls_desc = "Khung ngưỡng cảnh báo học tập theo năm học"
        url = "/api/documents/raw/2021_Quy%20ch%E1%BA%BF%20t%E1%BB%95%20ch%E1%BB%A9c%20v%C3%A0%20qu%E1%BA%A3n%20l%C3%BD%20%C4%91%C3%A0o%20t%E1%BA%A1o.pdf"
    else:
        doc = "2021_Quy chế tổ chức và quản lý đào tạo.pdf"
        art = "Điều 17, Điều 24, Điều 31"
        cls_desc = "Quy định quy chế đào tạo & học vụ TDTU"
        url = "/api/documents/raw/2021_Quy%20ch%E1%BA%BF%20t%E1%BB%95%20ch%E1%BB%A9c%20v%C3%A0%20qu%E1%BA%A3n%20l%C3%BD%20%C4%91%C3%A0o%20t%E1%BA%A1o.pdf"

    res = [{
        "document": doc,
        "article": art,
        "clause": cls_desc,
        "chunk_id": f"rule_engine_{rule_t}",
        "relevance_score": 1.0,
        "text": rule_fact.get("explanation", "")[:300],
        "page": 1,
        "pdf_url": url,
    }]
    if "drl" in rule_t or "anomaly" in rule_t:
        res.append({
            "document": "Quy chế đánh giá kết quả rèn luyện.pdf",
            "article": "Điều 15 (Sử dụng kết quả đánh giá rèn luyện)",
            "clause": "Khoản 4 (Điều kiện xét tốt nghiệp: ĐRL toàn khóa ≥ 50)",
            "chunk_id": f"rule_engine_{rule_t}_drl",
            "relevance_score": 0.95,
            "text": "Điều kiện xét tốt nghiệp: Điểm rèn luyện trung bình toàn khóa phải ≥ 50 điểm.",
            "page": 9,
            "pdf_url": "/api/documents/raw/Quy%20ch%E1%BA%BF%20%C4%91%C3%A1nh%20gi%C3%A1%20k%E1%BA%BFt%20qu%E1%BA%A3%20r%C3%A8n%20luy%E1%BB%87n.pdf",
        })
    return res


def build_sources(contexts: List[Dict]) -> List[Dict]:
    """Danh sách trích dẫn trả về cho giao diện, dựng từ các ngữ cảnh đã đưa vào prompt.

    - Khối của Rule Engine -> các nguồn quy chế tương ứng (`_build_rule_engine_sources`).
    - Đoạn truy xuất từ PDF -> kèm số trang và đường dẫn PDF gốc.
    """
    sources: List[Dict] = []
    for c in contexts:
        meta = c.get("metadata", {})
        doc_name = meta.get("source", "N/A")
        text = c.get("text", "")
        if meta.get("chunk_type") == "rule_engine":
            rule_t = meta.get("chunk_id", "").replace("rule_engine_", "")
            sources.extend(_build_rule_engine_sources({"rule_type": rule_t, "explanation": text}))
            continue

        page = meta.get("page", 0)
        if not page and doc_name != "N/A":
            page = find_page_in_pdf(doc_name, text)

        pdf_url = f"/api/documents/raw/{urllib.parse.quote(doc_name)}" if doc_name != "N/A" else ""

        sources.append({
            "document": doc_name,
            "article": meta.get("article", ""),
            "clause": meta.get("clause", ""),
            "chunk_id": meta.get("chunk_id", ""),
            "relevance_score": c.get("score", 0.0),
            "text": text,
            "page": page,
            "pdf_url": pdf_url,
        })
    return sources
