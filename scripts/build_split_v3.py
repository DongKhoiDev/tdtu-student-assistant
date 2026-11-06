# -*- coding: utf-8 -*-
"""Tách bộ test mới (khóa) và bộ dev từ các câu hỏi thật chưa dùng trong data/raw_question_candidates.json.

Các bước (tất định, seed cố định):
1. Bỏ 76 câu của test_v2, các câu gần giống câu test_v2 (Jaccard 3-gram ký tự >= 0,5) và các câu đã bị đánh dấu "bỏ"
   ở lượt rà soát trước (data/raw_question_review.csv).
2. Gộp các câu gần giống nhau (Jaccard >= 0,7), mỗi cụm giữ một câu, để test và dev không có câu trùng nhau.
3. Ẩn danh bằng quy tắc (link, email, số điện thoại, MSSV, tên tự giới thiệu, @tag); câu còn chữ viết hoa giữa câu
   (có thể là tên người) được đánh dấu để người duyệt đọc lại.
4. Lấy mẫu ngẫu nhiên phân tầng theo loại câu (tra cứu / thủ tục / ngoài phạm vi / tính toán).

Đầu ra (data/ nằm trong .gitignore, không commit câu hỏi thật):
  data/eval/test_v3.jsonl, data/eval/dev.jsonl   cùng định dạng test_v2 (đáp án để trống hoặc lấy bản nháp chưa duyệt)
  data/eval/split_v3_review.csv                  bảng cho người duyệt: loại câu, cờ ẩn danh, đáp án nháp
  docs/evaluation/split_v3.md                    số lượng, id và mã băm (không có nội dung câu hỏi) để khóa bộ test
Chạy: python scripts/build_split_v3.py
"""

import csv
import glob
import hashlib
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Sequence, Set, Tuple

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261103
NEAR_TEST_V2 = 0.5
NEAR_DUP = 0.7

# Số câu mỗi loại; tỉ lệ gần với test_v2 (tra cứu chiếm đa số, có câu thủ tục, ngoài phạm vi, tính toán)
TEST_QUOTA = {"tra cứu": 52, "thủ tục": 9, "ngoài phạm vi": 7, "tính toán": 7}
DEV_QUOTA = {"tra cứu": 42, "thủ tục": 7, "ngoài phạm vi": 5, "tính toán": 6}

# Loại gợi ý tự động ở bước thu thập -> loại câu của bộ đánh giá (người duyệt xác nhận lại)
TYPE_MAP = {"tra cứu": "tra cứu", "tính toán": "tính toán",
            "thủ tục / ngoài phạm vi (nghi)": "thủ tục", "ngoài phạm vi (nghi)": "ngoài phạm vi"}

# Chữ hoa tiếng Việt (khoảng À-Ỹ trong Unicode lẫn cả chữ thường nên phải liệt kê)
_UP = "A-ZÀÁẢÃẠĂẰẮẲẴẶÂẦẤẨẪẬĐÈÉẺẼẸÊỀẾỂỄỆÌÍỈĨỊÒÓỎÕỌÔỒỐỔỖỘƠỜỚỞỠỢÙÚỦŨỤƯỪỨỬỮỰỲÝỶỸỴ"
_NAME = rf"[{_UP}][^\W\d_]*(?:\s+[{_UP}][^\W\d_]*){{0,3}}"
ANON_RULES = [
    (re.compile(r"https?://\S+|www\.\S+|\b(?:facebook|fb)\.com/\S*", re.I), "[link]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "[email]"),
    (re.compile(r"(?<!\d)(?:\+?84|0)\d{9,10}(?!\d)"), "[sđt]"),
    # MSSV TDTU (vd. 521H0123) hoặc dãy 8 chữ số đứng riêng; không bắt số thập phân (7.94999999) hay số tiền (12000000)
    (re.compile(r"\b\d{3}[A-Za-z]\d{4}\b|(?<![\d.,])\d{8}(?<!000)(?![\d.,])"), "[mssv]"),
    (re.compile(rf"@{_NAME}"), "[tên]"),
    (re.compile(rf"\b((?i:mình|em|tôi|tớ|tui)\s+(?:là|tên(?:\s+là)?))\s+{_NAME}"), r"\1 [tên]"),
]
# Chữ viết hoa giữa câu thường gặp nhưng không phải tên người
CAPS_OK = {"TDTU", "TĐT", "Tôn", "Đức", "Thắng", "Điều", "Khoản", "GPA", "ĐTB", "ĐTBTL", "ĐTBHK", "IELTS", "TOEIC", "TOEFL",
           "MOS", "IC3", "Anh", "Tiếng", "Trường", "Khoa", "Phòng", "Đại", "Học", "Quy", "Thầy", "Cô", "Covid", "Elearning",
           "Mình", "Em", "Cho", "Dạ", "Ad", "Admin", "HK", "HKI", "HKII", "TC", "KTX", "BHYT", "CLC", "CTSV", "ĐH", "Zalo",
           "Ạ", "Vậy", "Nếu", "Mọi", "Ai", "Các", "Tức", "Thì", "Mà", "Nhưng", "Còn", "Với", "Và", "Hay", "Hoặc",
           "Mos", "Excel", "Word", "Powerpoint", "Thạc", "Triết", "Cơ", "Giáo", "Khá", "Giỏi", "Xuất", "Trung", "Ẩn"}


def norm(s: str) -> str:
    s = re.sub(r"[^\wà-ỹ ]+", " ", (s or "").lower())
    return re.sub(r"\s+", " ", s).strip()


def grams(s: str, n: int = 3) -> Set[str]:
    s = norm(s)
    return {s[i:i + n] for i in range(max(1, len(s) - n + 1))}


def jaccard(a: Set[str], b: Set[str]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def anonymize(text: str) -> Tuple[str, List[str]]:
    """(câu đã ẩn danh, các quy tắc đã áp dụng). Câu còn chữ viết hoa lạ giữa câu được đánh dấu "kiểm tra tên"."""
    applied = []
    for pattern, repl in ANON_RULES:
        text, n = pattern.subn(repl, text)
        if n:
            applied.append(repl.split()[-1])
    words = re.findall(rf"(?<=[^\W_,]|,) ([{_UP}][^\W\d_]+)", text)
    if any(w not in CAPS_OK and not w.isupper() for w in words):
        applied.append("kiểm tra tên")
    return text, applied


def cluster(ids: Sequence[str], g: Dict[str, Set[str]], thr: float = NEAR_DUP) -> List[List[str]]:
    """Gom các câu gần giống nhau (union-find); thứ tự cụm và phần tử theo thứ tự `ids`."""
    parent = {i: i for i in ids}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for n, a in enumerate(ids):
        for b in ids[n + 1:]:
            if jaccard(g[a], g[b]) >= thr:
                parent[find(b)] = find(a)
    groups: Dict[str, List[str]] = defaultdict(list)
    for i in ids:
        groups[find(i)].append(i)
    return list(groups.values())


def stratified(items: List[Dict], quota: Dict[str, int], rng: random.Random) -> List[Dict]:
    """Mỗi loại lấy ngẫu nhiên đúng `quota` câu, nên chủ đề giữ đúng tỉ lệ như trong câu hỏi thật
    (không rải đều theo văn bản: làm vậy sẽ dồn quá nhiều câu vào các văn bản ít người hỏi)."""
    out = []
    for typ, k in quota.items():
        pool = [it for it in items if it["type"] == typ]
        if len(pool) < k:
            raise ValueError(f"không đủ câu loại '{typ}': cần {k}, có {len(pool)}")
        out += rng.sample(pool, k)
    return out


def _top_doc(retrieved) -> str:
    m = re.search(r"'source': '([^']+)'", str(retrieved))
    return m.group(1) if m else "?"


def load_json_values(path: Path) -> List:
    """Đọc file JSON, kể cả khi nhiều mảng bị ghi nối tiếp nhau."""
    text, dec, i, out = path.read_text(encoding="utf-8"), json.JSONDecoder(), 0, []
    while True:
        while i < len(text) and text[i] in " \r\n\t,":
            i += 1
        if i >= len(text):
            return out
        obj, i = dec.raw_decode(text, i)
        out.extend(obj if isinstance(obj, list) else [obj])


def build(pool: List[Dict], test_v2_ids: Set[str], dropped: Set[str], drafts: Dict[str, Dict]) -> Tuple[List[Dict], List[Dict], Dict]:
    rng = random.Random(SEED)
    g = {r["id"]: grams(r["question"]) for r in pool}
    near_v2 = {r["id"] for r in pool if r["id"] not in test_v2_ids
               and any(jaccard(g[r["id"]], g[t]) >= NEAR_TEST_V2 for t in test_v2_ids if t in g)}
    free = [r["id"] for r in pool if r["id"] not in test_v2_ids | near_v2 | dropped]
    reps = [c[0] for c in cluster(free, g)]
    by_id = {r["id"]: r for r in pool}
    items = []
    for i in reps:
        r = by_id[i]
        q, flags = anonymize(r["question"])
        items.append({"id": i, "question": q, "anon": flags, "top_doc": _top_doc(r.get("retrieved")),
                      "type": TYPE_MAP.get(str(r.get("suggested_type")), "tra cứu"), "rule_intent": r.get("rule_intent")})
    test = stratified(items, TEST_QUOTA, rng)
    taken = {it["id"] for it in test}
    dev = stratified([it for it in items if it["id"] not in taken], DEV_QUOTA, rng)
    stats = {"pool": len(pool), "test_v2": len(test_v2_ids), "near_test_v2": sorted(near_v2), "dropped_review": len(dropped & {r["id"] for r in pool}),
             "free": len(free), "after_dedup": len(reps)}

    def to_row(it: Dict, prefix: str) -> Dict:
        # Bản nháp đáp án (nếu có) ghi loại câu sau khi đọc quy chế: tin hơn loại máy gợi ý lúc thu thập
        d = drafts.get(it["id"], {})
        typ = d.get("type") or it["type"]
        row = {"id": f"{prefix}_{it['id']}", "source": "diễn đàn sinh viên (đã ẩn danh theo quy tắc)",
               "group": it["top_doc"], "type": typ, "question": it["question"],
               "reference_answer": d.get("answer", ""), "evidence": d.get("evidence", []),
               "should_refuse": typ == "ngoài phạm vi", "reviewed_by_user": False,
               "reviewer_note": "; ".join(filter(None, [
                   "loại câu do người soạn đáp án đề xuất" if d.get("type") else "loại câu do máy gợi ý, cần xác nhận",
                   "đáp án nháp chưa duyệt" if d else "chưa có đáp án",
                   d.get("note", ""),
                   ("ẩn danh: " + ", ".join(it["anon"])) if it["anon"] else ""]))}
        if "key_numbers" in d:
            row["key_numbers"] = d["key_numbers"]
        return row
    return [to_row(it, "t3") for it in test], [to_row(it, "dev") for it in dev], stats


def _sha(rows: List[Dict]) -> str:
    return hashlib.sha256("\n".join(r["id"] + "\t" + r["question"] for r in rows).encode("utf-8")).hexdigest()[:16]


def main() -> int:
    data = ROOT / "data"
    pool = load_json_values(data / "raw_question_candidates.json")
    test_v2_ids = {json.loads(l)["id"].removeprefix("rq_") for l in open(data / "eval/test_v2.jsonl", encoding="utf-8") if l.strip()}
    review = data / "raw_question_review.csv"
    dropped = {r["id"] for r in csv.DictReader(open(review, encoding="utf-8-sig")) if r.get("status_suggest") == "bỏ"} if review.exists() else set()
    drafts = {}
    for f in sorted(glob.glob(str(data / "raw_question_drafts*.json"))):
        for d in json.load(open(f, encoding="utf-8")):
            drafts[d["id"]] = d

    test, dev, stats = build(pool, test_v2_ids, dropped, drafts)
    out = data / "eval"
    for name, rows in (("test_v3.jsonl", test), ("dev.jsonl", dev)):
        with open(out / name, "w", encoding="utf-8") as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    with open(out / "split_v3_review.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "bộ", "loại (đề xuất)", "loại (người duyệt)", "câu hỏi (đã ẩn danh)", "ghi chú", "đáp án nháp",
                    "số khóa", "trích dẫn (chunk_id: câu trích)", "đáp án đúng? (người duyệt)"])
        for split, rows in (("test", test), ("dev", dev)):
            for r in rows:
                ev = " | ".join(f"{e['chunk_id']}: {e['quote']}" for e in r["evidence"])
                w.writerow([r["id"], split, r["type"], "", r["question"], r["reviewer_note"], r["reference_answer"],
                            json.dumps(r["key_numbers"]) if "key_numbers" in r else "", ev, ""])

    def summary(rows):
        return (f"{len(rows)} câu · loại {dict(Counter(r['type'] for r in rows))} · có đáp án nháp "
                f"{sum(bool(r['reference_answer']) for r in rows)} · cần kiểm tra ẩn danh {sum('ẩn danh' in r['reviewer_note'] for r in rows)}")

    doc = ROOT / "docs/evaluation/split_v3.md"
    doc.write_text(
        "# Tập kiểm tra v3 (giữ kín) và tập phát triển\n\n"
        "Sinh bằng `python scripts/build_split_v3.py` (seed cố định). Câu hỏi thật nằm trong `data/eval/` (không commit); "
        "file này chỉ ghi id và mã băm để kiểm tra tập kiểm tra không bị đổi sau khi khóa.\n\n"
        f"- Kho câu hỏi: {stats['pool']} câu; bỏ {stats['test_v2']} câu của test_v2, {len(stats['near_test_v2'])} câu gần giống test_v2 "
        f"({', '.join(stats['near_test_v2'])}), {stats['dropped_review']} câu bị đánh dấu \"bỏ\" khi rà soát → còn {stats['free']} câu; "
        f"gộp câu gần trùng → {stats['after_dedup']} câu.\n"
        f"- **Tập kiểm tra v3**: {summary(test)} · sha256 `{_sha(test)}`\n"
        f"- **Tập phát triển**: {summary(dev)} · sha256 `{_sha(dev)}`\n\n"
        "**Quy tắc dùng:** chỉnh prompt, bộ đánh giá truy xuất và truy xuất chỉ trên tập phát triển. Tập kiểm tra v3 chỉ chạy "
        "hệ thống một lần ở lần thực nghiệm cuối (bước 4 của kế hoạch); trước đó chỉ được soạn và duyệt đáp án tham chiếu.\n\n"
        "## Id tập kiểm tra v3\n\n" + ", ".join(r["id"] for r in test) + "\n\n## Id tập phát triển\n\n" + ", ".join(r["id"] for r in dev) + "\n",
        encoding="utf-8")
    print("test:", summary(test))
    print("dev: ", summary(dev))
    print("thống kê:", {k: (v if not isinstance(v, list) else len(v)) for k, v in stats.items()})
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
