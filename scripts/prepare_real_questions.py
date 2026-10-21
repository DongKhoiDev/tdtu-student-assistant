# -*- coding: utf-8 -*-
"""Chuẩn bị câu hỏi thật của sinh viên (thu từ diễn đàn) để duyệt và đưa vào tập test.

Đầu vào : data/raw_question*.json (danh sách chuỗi; đã .gitignore, KHÔNG commit vì chưa ẩn danh hoàn toàn)
Đầu ra  : data/raw_question_candidates.json  (đầy đủ, gồm chữ các đoạn quy chế truy xuất được, để soạn đáp án)
          data/raw_question_review.csv       (gọn, để người duyệt điền review_status)

Các bước:
  1. Ẩn danh cơ bản (số điện thoại, MSSV, email, link) rồi lọc trùng (kể cả bản bị cụt / bản có thêm chữ ở đuôi).
  2. Loại bài không phải hỏi về quy chế: lễ tốt nghiệp, mua bán vé, quảng cáo, chuyện phiếm.
  3. Gắn cờ câu nhiều ý ("1. ... 2. ..."), câu có số liệu mà Rule Engine nhận diện được.
  4. Truy xuất top-k đoạn quy chế cho từng câu (cùng bộ truy xuất của hệ thống) kèm điểm.
  5. Gợi ý loại câu hỏi: tra cứu / tính toán / thủ tục-ngoài phạm vi / mơ hồ. Chỉ là GỢI Ý để người duyệt quyết định.

Chạy:  python scripts/prepare_real_questions.py [--top-k 3]
"""

from __future__ import annotations

import argparse
import csv
import glob
import json
import logging
import re
import sys
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

DATA_DIR = ROOT / "data"

CEREMONY = re.compile(
    r"lễ tốt nghiệp|\bvé\b|photo|chụp (hình|ảnh)|giày|hội trường|áo cử nhân|kỷ yếu|rước|trao bằng|thợ ảnh|mặc (gì|áo)|đón phụ huynh",
    re.I)
OFF_TOPIC = re.compile(r"\bbán\b|\bpass\b|\btặng\b|ship|inbox|tuyển (dụng|sinh viên)|gia sư|cho thuê|kefir|review (quán|đồ)|sài gòn đông", re.I)
QUESTION_LIKE = re.compile(r"\?|hỏi|thắc mắc|tư vấn|nhờ|giúp|cho (em|mình|mik) biết|có (được|phải|bị)", re.I)
PROCEDURAL = re.compile(
    r"liên hệ (phòng|ai|khoa)|phòng nào|ở đâu|khi nào|bao giờ|mấy giờ|mẫu đơn|link|kết quả .{0,25}chưa|chưa (có|thấy) (kết quả|thông báo)|nộp (ở|tại)|xem (ở|trong) (mục|đâu)",
    re.I)
PHONE = re.compile(r"(\+?84|0)\d{8,10}")
MSSV = re.compile(r"\b\d{8}\b")
EMAIL = re.compile(r"\S+@\S+")
URL = re.compile(r"https?://\S+")


def anonymize(text: str) -> str:
    text = URL.sub("[LINK]", text)
    text = EMAIL.sub("[EMAIL]", text)
    text = PHONE.sub("[SĐT]", text)
    text = MSSV.sub("[MSSV]", text)
    return re.sub(r"[ \t]+", " ", text).strip()


def _norm(text: str) -> str:
    return re.sub(r"\W+", " ", text.lower()).strip()


def load_raw() -> List[str]:
    items: List[str] = []
    decoder = json.JSONDecoder()
    for path in sorted(glob.glob(str(DATA_DIR / "raw_question*.json"))):
        name = Path(path).name
        if name.endswith("_candidates.json") or "_drafts" in name:   # đầu ra/nháp của chính quy trình này
            continue
        # File có thể chứa nhiều mảng JSON nối nhau (do chạy scraper nhiều lần ghi nối vào cùng file)
        text = open(path, encoding="utf-8").read()
        pos = 0
        while True:
            while pos < len(text) and text[pos].isspace():
                pos += 1
            if pos >= len(text):
                break
            data, pos = decoder.raw_decode(text, pos)
            items.extend(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) for x in data)
    return items


def load_existing_ids() -> Dict[str, str]:
    """{câu hỏi chuẩn hóa -> id} từ lần chạy trước, để id (R001...) ổn định khi thêm dữ liệu mới."""
    path = DATA_DIR / "raw_question_candidates.json"
    if not path.exists():
        return {}
    return {_norm(c["question"]): c["id"] for c in json.load(open(path, encoding="utf-8"))}


def dedupe(items: List[str]) -> List[str]:
    """Bỏ bản trùng, bản cụt (là phần đầu của bản dài hơn) và bản có phần đầu giống hệt."""
    ordered = sorted(items, key=len, reverse=True)       # bản dài nhất đứng trước
    kept: List[str] = []
    kept_norm: List[str] = []
    for text in ordered:
        n = _norm(text)
        if any(n[:70] == k[:70] or n in k for k in kept_norm):
            continue
        kept.append(text)
        kept_norm.append(n)
    kept.sort(key=lambda t: items.index(t))              # trả về thứ tự xuất hiện ban đầu
    return kept


def parts_count(text: str) -> int:
    numbered = len(re.findall(r"(?:^|\s|\n)\(?\d{1,2}[\.\)]\s", text))
    return max(numbered, text.count("?"), 1)


def suggest_type(text: str, top_score: float, has_calc: bool, n_chars: int) -> str:
    if has_calc:
        return "tính toán"
    if n_chars < 45 and not re.search(r"\?|hỏi", text):
        return "mơ hồ"
    if PROCEDURAL.search(text):
        return "thủ tục / ngoài phạm vi (nghi)"
    # Lưu ý: top1_score là điểm RRF chuẩn hóa (0,5 = chỉ một bộ truy xuất tìm ra), KHÔNG phải độ liên quan,
    # nên không dùng để đoán câu ngoài phạm vi (đã thử: nhiều câu về bảo lưu/cấm thi bị gắn nhầm).
    return "tra cứu"


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--min-chars", type=int, default=25)
    parser.add_argument("--max-chars", type=int, default=1500)
    args = parser.parse_args(argv)

    logging.disable(logging.CRITICAL)
    raw = load_raw()
    if not raw:
        raise SystemExit("Không thấy data/raw_question*.json")
    anon = [anonymize(x) for x in raw]
    uniq = dedupe(anon)

    kept, drop = [], {"lễ tốt nghiệp / vé": 0, "quảng cáo / phiếm": 0, "không phải câu hỏi": 0, "quá ngắn / quá dài": 0}
    for text in uniq:
        if CEREMONY.search(text):
            drop["lễ tốt nghiệp / vé"] += 1
        elif OFF_TOPIC.search(text):
            drop["quảng cáo / phiếm"] += 1
        elif not QUESTION_LIKE.search(text):
            drop["không phải câu hỏi"] += 1
        elif not args.min_chars <= len(text) <= args.max_chars:
            drop["quá ngắn / quá dài"] += 1
        else:
            kept.append(text)
    print(f"Thô {len(raw)} → duy nhất {len(uniq)} → giữ {len(kept)} | loại: {drop}")

    from src.core.retrieval import retrieve_context
    from src.rules.rule_engine import detect_calculation_intent

    # id ổn định: câu đã có ở lần chạy trước giữ nguyên id (để đáp án nháp khớp), câu mới nhận id tiếp theo
    existing = load_existing_ids()
    next_no = max((int(v[1:]) for v in existing.values()), default=0) + 1
    old_cands = {}
    path_old = DATA_DIR / "raw_question_candidates.json"
    if path_old.exists():
        old_cands = {c["id"]: c for c in json.load(open(path_old, encoding="utf-8"))}

    candidates: List[Dict] = []
    for i, text in enumerate(kept, 1):
        key = _norm(text)
        if key in existing:
            cid = existing[key]
            if cid in old_cands:             # đã truy xuất xong ở lần trước, dùng lại
                candidates.append(old_cands[cid])
                continue
        else:
            cid = f"R{next_no:03d}"
            next_no += 1
        ctxs = retrieve_context(query=text, top_k=args.top_k)
        intent = detect_calculation_intent(text)
        top = ctxs[0]["score"] if ctxs else 0.0
        candidates.append({
            "id": cid,
            "question": text,
            "parts": parts_count(text),
            "rule_intent": intent["rule_type"] if intent else None,
            "suggested_type": suggest_type(text, top, bool(intent), len(text)),
            "top1_score": round(float(top), 4),
            "retrieved": [{
                "chunk_id": c.get("chunk_id") or c["metadata"].get("chunk_id"),
                "source": c["metadata"].get("source", ""),
                "article": c["metadata"].get("article", ""),
                "clause": c["metadata"].get("clause", ""),
                "score": round(float(c.get("score", 0.0)), 4),
                "text": c["text"],
            } for c in ctxs],
        })
        if i % 40 == 0:
            print(f"  đã truy xuất {i}/{len(kept)}", flush=True)

    # Giữ lại cả câu cũ không còn qua bộ lọc (tránh mất id đã soạn đáp án)
    have = {c["id"] for c in candidates}
    candidates.extend(c for cid, c in old_cands.items() if cid not in have)
    candidates.sort(key=lambda c: int(c["id"][1:]))

    out_json = DATA_DIR / "raw_question_candidates.json"
    out_json.write_text(json.dumps(candidates, ensure_ascii=False, indent=1), encoding="utf-8")
    # CSV duyệt do scripts/merge_drafts_into_review.py tạo (gộp đáp án nháp), không ghi ở đây để khỏi xóa công duyệt

    from collections import Counter
    print("\nGợi ý loại:", dict(Counter(c["suggested_type"] for c in candidates)))
    print("Câu nhiều ý (parts ≥ 2):", sum(c["parts"] >= 2 for c in candidates))
    scores = sorted(c["top1_score"] for c in candidates)
    if scores:
        q = lambda p: scores[min(len(scores) - 1, int(p * len(scores)))]
        print(f"Điểm truy xuất top-1: p10={q(.1):.2f} p25={q(.25):.2f} trung vị={q(.5):.2f} p75={q(.75):.2f} p90={q(.9):.2f}")
    print(f"\nĐã ghi {out_json.name} trong {DATA_DIR}. Chạy tiếp scripts/merge_drafts_into_review.py để tạo CSV duyệt.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
