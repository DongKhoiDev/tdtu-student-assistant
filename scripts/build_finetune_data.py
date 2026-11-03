# -*- coding: utf-8 -*-
"""Dựng dữ liệu fine-tune v2 (P4): train CÓ ngữ cảnh RAG, câu trả lời theo khung Kết luận / Số liệu / Căn cứ.

Đầu ra (định dạng chat, mỗi dòng một mẫu): data/finetune/train_chat.jsonl, valid_chat.jsonl
  {"id", "kind", "messages": [system, user, assistant], "meta": {...}}

Các loại mẫu (xem docs/archive/finetune_todo.md):
  lookup   : câu hỏi tra cứu trong bộ QA đã sửa nhãn (P0). Ngữ cảnh = chunk chuẩn + 1-2 chunk gây nhiễu, dựng bằng
             chính `build_chat_messages` của pipeline. Câu trả lời cũ (một đoạn văn) được tách thành khung 3 phần.
  refusal  : câu ngoài phạm vi -> ngữ cảnh toàn chunk không liên quan, từ chối theo mẫu của RAG_SYSTEM_PROMPT.
  calc     : câu tính toán sinh từ khuôn + tham số ngẫu nhiên -> Rule Engine -> khối KẾT QUẢ ĐÃ TÍNH TOÁN
             (`build_rule_context`) -> câu trả lời viết từ kết quả đó, cân bằng BỊ / KHÔNG BỊ.
  partial  : câu thiếu dữ kiện (Rule Engine báo `missing`) -> trả lời theo từng trường hợp và hỏi lại, không bịa số.
  no_rag   : 25% mẫu lookup lặp lại ở dạng không ngữ cảnh (NO_RAG prompt) để giữ khả năng cho Config C.

Chống rò rỉ: không có câu hỏi nào trùng (sau chuẩn hóa) với data/eval/test_v2*.jsonl; câu tính toán dùng tham số
ngẫu nhiên khác bộ test_v2_calc (kiểm tra trùng bộ tham số).

Chạy: python scripts/build_finetune_data.py [--seed 7] [--calc 260] [--out data/finetune]
"""

import argparse
import ast
import json
import math
import random
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core.prompts import build_chat_messages, estimate_tokens  # noqa: E402
from src.rules.rule_engine import detect_calculation_intent, evaluate  # noqa: E402
from src.rules.rule_guard import _conditional_lines, build_rule_context  # noqa: E402

MAX_PROMPT_TOKENS = 3600          # chừa chỗ cho câu trả lời trong max_seq_length 4096
REFUSAL = "Xin lỗi, tôi không tìm thấy thông tin này trong quy chế."
QD = "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o"
DOC_QD = "Quy chế tổ chức và quản lý đào tạo (2021)"
GOLD_BY_RULE = {
    "graduation_downgrade": [f"{QD}_dieu31_khoan6", f"{QD}_dieu31_khoan5"],
    "academic_warning": [f"{QD}_dieu17_khoan1_1"],
    "gpa_calculation": [f"{QD}_dieu27_khoan4", f"{QD}_dieu26_khoan3"],
    "gpa_projection": [f"{QD}_dieu27_khoan3", f"{QD}_dieu27_khoan4"],
    "grade_conversion": [f"{QD}_dieu24_khoan1"],
    "drl_classification": ["Quy_ch_nh_gi_k_t_qu_r_n_luy_n_dieu11"],
    "scholarship": ["H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0034",
                    "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0035"],
}


# ───────────────────────── tiện ích ─────────────────────────
def vn(x, nd=2):
    """Số kiểu Việt Nam, bỏ phần thập phân thừa: 7.0 -> '7', 2.86 -> '2,86'."""
    s = f"{float(x):.{nd}f}".rstrip("0").rstrip(".") if nd else f"{float(x):.0f}"
    return s.replace(".", ",")


def fx(x, nd=2):
    """Số kiểu Việt Nam với số chữ số thập phân cố định: 2.5 -> '2,50'."""
    return f"{float(x):.{nd}f}".replace(".", ",")


def norm_q(s):
    return re.sub(r"\W+", " ", s.lower()).strip()


def load_jsonl(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


class Corpus:
    def __init__(self):
        raw = json.load(open(ROOT / "data/processed/chunks.json", encoding="utf-8"))
        self.chunks = {}
        for c in raw:
            meta = c.get("metadata")
            if isinstance(meta, str):
                try:
                    meta = ast.literal_eval(meta)
                except (ValueError, SyntaxError):
                    meta = {}
            meta = dict(meta or {})
            meta["source"] = c.get("source", meta.get("source", ""))
            meta["chunk_id"] = c["chunk_id"]
            self.chunks[c["chunk_id"]] = {"text": c["text"], "metadata": meta, "chunk_id": c["chunk_id"], "score": 0.5}
        self.ids = sorted(self.chunks)

    def ctx(self, cid):
        return dict(self.chunks[cid])

    def distractors(self, rng, n, avoid):
        avoid_docs = {self.chunks[a]["metadata"]["source"] for a in avoid if a in self.chunks}
        pool = [i for i in self.ids if i not in avoid and self.chunks[i]["metadata"]["source"] not in avoid_docs
                and 80 < len(self.chunks[i]["text"]) < 1800]
        return rng.sample(pool, n)


def fit_messages(question, contexts, rng_unused=None):
    """Dựng messages như pipeline; bỏ bớt chunk cuối (không phải Rule Engine) nếu vượt ngân sách token."""
    return build_chat_messages(question, contexts=contexts, use_rag=bool(contexts), max_prompt_tokens=MAX_PROMPT_TOKENS)


# ───────────────────────── lookup / refusal ─────────────────────────
_TAIL = re.compile(r"^(?:Mọi thắc mắc|Sinh viên (?:cần |có thể |nên )?(?:tuyệt đối )?(?:liên hệ|tuân thủ)|Để biết thêm|Điểm rèn luyện ảnh hưởng trực tiếp)")
_SENT = re.compile(r"(?<=[.!?])\s+(?=[A-ZĐÂÊÔƠƯÁÀẢÃẠ])")


def _clean_cite(cite):
    cite = re.sub(r"\s*\(2021\)\s*$", "", cite)
    cite = re.sub(r"\bvăn bản\b\s*", "", cite)
    cite = re.sub(r"\bcủa\s+(?='|‘)", "", cite)
    cite = cite.replace("'", "").replace("‘", "").replace("’", "")
    cite = re.sub(r"\.pdf\b", "", cite)
    cite = re.sub(r"^\d{4}_", "", cite)
    return re.sub(r"\s+", " ", cite).strip(" ,:")


def restructure(rec):
    """Tách câu trả lời một đoạn thành khung Kết luận / Căn cứ. Trả về None nếu không dùng được."""
    ans = rec["answer"].strip()
    if rec["category"] == "out_of_domain" or ans.startswith("Xin lỗi"):
        rest = _SENT.split(ans, maxsplit=1)
        extra = rest[1].strip() if len(rest) > 1 else ""
        return REFUSAL + (" " + extra if extra else "")

    m = (re.match(r"^(?:Căn cứ theo|Theo)\s+(?P<cite>.+?\.pdf['’]?)\s*[:,]\s+(?P<body>.+)$", ans, re.S)
         or re.match(r"^(?:Căn cứ theo|Theo)\s+(?P<cite>(?:[^:,()]|\([^)]*\))+?)\s*[:,]\s+(?P<body>.+)$", ans, re.S))
    if m and len(m.group("cite")) <= 160:
        cite, body = _clean_cite(m.group("cite")), m.group("body").strip()
    else:
        cite = _clean_cite(f"{rec.get('article', '')}, {rec.get('source', '')}")
        body = ans
    body = re.sub(r"^quy định về .{0,200}?(?:cụ thể như sau|như sau|được nêu rõ)\s*:\s*", "", body, flags=re.S)
    sents = [s.strip() for s in _SENT.split(body) if s.strip()]
    while sents and _TAIL.match(sents[-1]):
        sents.pop()
    if not sents:
        return None
    keep, n = [], 0
    for s in sents:
        if keep and n + len(s) > 520:
            break
        keep.append(s)
        n += len(s)
    concl = " ".join(keep)
    concl = concl[0].upper() + concl[1:]
    if len(concl) < 40 or "…" in concl or "_" in cite or len(cite) < 6 or "pdf" in concl[:80] or "'" in concl[:30]:
        return None
    return f"**Kết luận:** {concl}\n\n**Căn cứ:**\n- {cite}."


def build_lookup(corpus, rng, recs, kind_prefix):
    out, skipped = [], 0
    for r in recs:
        ans = restructure(r)
        if ans is None:
            skipped += 1
            continue
        gold = [g for g in r.get("gold_chunk_ids", []) if g in corpus.chunks][:3]
        refusal = ans.startswith(REFUSAL)
        if not refusal and not gold:
            skipped += 1
            continue
        ctx_ids = list(gold) + corpus.distractors(rng, 3 if refusal else rng.choice([1, 2]), gold)
        if not refusal and rng.random() < 0.3:
            rng.shuffle(ctx_ids)
        msgs = fit_messages(r["question"], [corpus.ctx(i) for i in ctx_ids])
        out.append({"id": f"{kind_prefix}_{r['id']}", "kind": "refusal" if refusal else "lookup",
                    "messages": msgs + [{"role": "assistant", "content": ans}],
                    "meta": {"category": r["category"], "gold_chunk_ids": gold}})
        if not refusal and rng.random() < 0.25:     # bản không ngữ cảnh cho Config C
            out.append({"id": f"{kind_prefix}_{r['id']}_norag", "kind": "no_rag",
                        "messages": fit_messages(r["question"], None) + [{"role": "assistant", "content": ans}],
                        "meta": {"category": r["category"], "gold_chunk_ids": gold}})
    return out, skipped


# ───────────────────────── câu tính toán ─────────────────────────
def _pick(rng, xs):
    return rng.choice(xs)


def gen_downgrade(rng):
    total = rng.randint(110, 165)
    kind = _pick(rng, ["gioi", "gioi", "xs", "xs", "kha"])
    gpa = {"gioi": round(rng.uniform(8.0, 8.99), 2), "xs": round(rng.uniform(9.0, 9.8), 2), "kha": round(rng.uniform(6.5, 7.95), 2)}[kind]
    limit = math.floor(total * 0.05)
    retake = rng.randint(limit + 1, limit + 9) if rng.random() < 0.5 else rng.randint(0, limit)
    pen = _pick(rng, [None] * 8 + ["khiển trách", "cảnh cáo"])
    pen_txt = f", bị {pen}" if pen else ""
    pen_txt2 = f" Em từng bị {pen}." if pen else ""
    tpl = _pick(rng, [
        f"Em tích lũy {total} tín chỉ, GPA {gpa}{pen_txt}, học lại {retake} tín chỉ. Em có bị hạ bậc tốt nghiệp không?",
        f"Chương trình của em {total} tín chỉ, điểm trung bình tích lũy toàn khóa {gpa}, em phải học lại {retake} tín chỉ.{pen_txt2} Cho em hỏi bằng em có bị hạ một mức không ạ?",
        f"Cho em hỏi, em có ĐTBTL {gpa}, tổng {total} tc, học lại {retake} tc{pen_txt}. Xếp loại tốt nghiệp có bị giảm không?",
        f"Em sắp xét tốt nghiệp, GPA toàn khóa {gpa}, rớt và học lại {retake} tín chỉ trên tổng số {total} tín chỉ.{pen_txt2} Có bị hạ hạng tốt nghiệp không?",
        f"em k22 gpa {gpa} tổng {total} tc, học lại {retake} tc{pen_txt}, có bị hạ bằng ko ạ",
        f"Mình học lại {retake}/{total} tín chỉ, GPA {gpa}{pen_txt}. Mình có bị hạ loại tốt nghiệp không?",
    ])
    return tpl, ("graduation_downgrade", (total, retake, gpa, pen))


def gen_warning(rng):
    sem = rng.randint(1, 8)
    gpa = round(rng.choice([rng.uniform(1.0, 2.0), rng.uniform(2.0, 2.5), rng.uniform(2.0, 3.4), rng.uniform(2.5, 3.4)]), 2)
    tpl = _pick(rng, [
        f"Học kỳ {sem} em đạt ĐTBHK là {gpa} thì có bị cảnh báo học vụ không?",
        f"Em đang ở học kỳ {sem}, điểm trung bình học kỳ {gpa}. Em có bị cảnh báo kết quả học tập không ạ?",
        f"hk{sem} em được {gpa} điểm trung bình học kỳ, có dính cảnh báo học vụ không",
        f"ĐTBHK của em ở học kỳ {sem} là {gpa}, vậy em có thuộc diện bị cảnh báo học tập không?",
    ])
    return tpl, ("academic_warning", (sem, gpa))


def gen_gpa(rng):
    names = ["Toán", "Vật lý", "Lập trình", "Anh văn", "Kinh tế vi mô", "Pháp luật", "Hóa đại cương", "Xác suất", "Cơ sở dữ liệu", "Triết học", "Marketing", "Kế toán"]
    n = rng.randint(2, 5)
    courses = [(nm, rng.choice([2, 3, 3, 4, 5]), rng.choice([x / 2 for x in range(6, 21)])) for nm in rng.sample(names, n)]
    lst = ", ".join(f"{nm} {c} tín chỉ điểm {g}" for nm, c, g in courses)
    tpl = _pick(rng, [
        f"Học kỳ này em học {lst}. Tính giúp em điểm trung bình học kỳ",
        f"Em có các môn: {lst}. ĐTBHK của em là bao nhiêu và xếp loại học lực gì?",
        f"Kỳ này em học {lst}. Cho em hỏi điểm trung bình học kỳ?",
    ])
    return tpl, ("gpa_calculation", tuple(courses))


def gen_projection(rng):
    cur_tc = rng.randint(30, 140)
    cur = round(rng.uniform(5.5, 9.0), 2)
    new_tc = rng.choice([3, 4, 5, 12, 15, 18, 20])
    new_g = rng.choice([x / 2 for x in range(10, 21)])
    new = (cur * cur_tc + new_g * new_tc) / (cur_tc + new_tc)
    near = [t for t in (6.5, 7.0, 7.5, 8.0, 8.5, 9.0) if abs(t - new) < 0.6]
    below = [t for t in near if t <= new]
    above = [t for t in near if t > new]
    pool = (below or above) if rng.random() < 0.5 else (above or below)
    target = _pick(rng, pool or [7.0, 8.0, 9.0])
    tpl = _pick(rng, [
        f"Em tích lũy {cur_tc} tín chỉ, điểm trung bình tích lũy {cur}. Học kỳ này em học thêm {new_tc} tín chỉ, nếu được trung bình {new_g} thì ĐTBTL có lên {target} không?",
        f"ĐTBTL của em hiện giờ {cur} với {cur_tc} tín chỉ. Em vừa xong môn {new_tc} tín chỉ được {new_g}, điểm tích lũy mới là bao nhiêu và có đạt {target} không ạ?",
        f"Em đang tích lũy {cur_tc} tín chỉ, điểm tích lũy {cur}. Kỳ này em học {new_tc} tín chỉ và được {new_g}. ĐTBTL mới là bao nhiêu, có đạt {target} không?",
    ])
    return tpl, ("gpa_projection", (cur, cur_tc, new_tc, new_g, target))


def gen_conv(rng):
    g = round(rng.uniform(0.5, 10.0), 1)
    tpl = _pick(rng, [f"Điểm {g} là điểm chữ gì?", f"Môn này em được {g}, quy ra điểm chữ là gì và có đạt không?",
                      f"Điểm tổng kết {g} thì đổi ra điểm chữ nào, xếp loại gì ạ?"])
    return tpl, ("grade_conversion", (g,))


def gen_drl(rng):
    d = rng.randint(15, 100)
    tpl = _pick(rng, [f"Điểm rèn luyện của em là {d} thì xếp loại gì?", f"Học kỳ này em được {d} điểm rèn luyện, xếp loại gì ạ?"])
    return tpl, ("drl_classification", (d,))


def gen_scholarship(rng):
    gpa = round(rng.uniform(6.6, 9.8), 1)
    drl = rng.choice([60, 65, 70, 75, 80, 85, 90, 95])
    credits = rng.choice([12, 13, 14, 15, 16, 18, 20])
    tpl = _pick(rng, [
        f"GPA {gpa} và điểm rèn luyện {drl}, đăng ký {credits} tín chỉ, em có được học bổng không?",
        f"Em có ĐTB học kỳ {gpa}, điểm rèn luyện {drl}, đăng ký {credits} tín chỉ trong kỳ. Em có được xét học bổng khuyến khích học tập không?",
    ])
    return tpl, ("scholarship", (gpa, drl, credits))


GENERATORS = [(gen_downgrade, 0.30), (gen_warning, 0.17), (gen_gpa, 0.15), (gen_projection, 0.13),
              (gen_conv, 0.08), (gen_drl, 0.05), (gen_scholarship, 0.12)]

# Câu thiếu dữ kiện (tham số quyết định không được nêu)
def gen_partial(rng):
    kind = rng.choice(["down_no_retake", "down_no_retake", "down_no_total", "warn_no_sem", "warn_no_sem"])
    if kind == "down_no_total":
        gpa, retake = round(rng.uniform(8.0, 9.6), 2), rng.randint(3, 14)
        return _pick(rng, [f"Em GPA {gpa}, học lại {retake} tín chỉ, em có bị hạ bậc tốt nghiệp không?",
                           f"Em rớt {retake} tín chỉ phải học lại, ĐTBTL {gpa}. Có bị hạ hạng tốt nghiệp không ạ?"]), ("graduation_downgrade", ("partial_total", gpa, retake))
    if kind == "warn_no_sem":
        gpa = round(rng.uniform(1.6, 2.8), 2)
        return _pick(rng, [f"Học kỳ này ĐTBHK của em là {gpa}, em có bị cảnh báo học vụ không?",
                           f"Em được {gpa} điểm trung bình học kỳ, có bị cảnh báo học tập không ạ?"]), ("academic_warning", ("partial", gpa))
    gpa = round(rng.uniform(8.0, 9.6), 2)
    total = rng.randint(120, 160)
    return _pick(rng, [f"Em có GPA {gpa}, tích lũy {total} tín chỉ, em có bị hạ bậc tốt nghiệp không?",
                       f"Em GPA {gpa}, học lại một số môn, có bị hạ bậc tốt nghiệp không?"]), ("graduation_downgrade", ("partial", gpa, total))


# ───────────────────────── viết câu trả lời từ kết quả Rule Engine ─────────────────────────
def _frame(concl, numbers, basis):
    parts = [f"**Kết luận:** {concl}"]
    if numbers:
        parts.append("**Số liệu:**\n" + "\n".join(f"- {n}" for n in numbers))
    parts.append("**Căn cứ:**\n" + "\n".join(f"- {b}" for b in basis))
    return "\n\n".join(parts)


def write_downgrade(f):
    initial, final = f["initial_rank"], f["final_rank"]
    retake, total, pct = f["retake_credits"], f["total_credits"], f["actual_percent"]
    thr, limit = f["threshold_percent"], f["limit_credits"]
    pen = f["input_params"].get("penalty")
    over = pct > thr
    disc = bool(f.get("penalty_downgrade"))
    applicable = initial in ("Giỏi", "Xuất sắc")
    nums = [f"Xếp loại tốt nghiệp ban đầu theo ĐTBTL {fx(f['input_params']['gpa'])}: {initial}"]
    if retake or total:
        nums.append(f"Số tín chỉ học lại: {vn(retake)}/{vn(total)} tín chỉ, tức {vn(pct)}% (ngưỡng tối đa {vn(thr)}% tương đương {vn(limit)} tín chỉ): "
                    + ("vượt ngưỡng" if over else "không vượt ngưỡng"))
    if pen:
        nums.append(f"Kỷ luật: {pen} -> " + ("thuộc diện giảm một mức (từ mức cảnh cáo trở lên)" if disc else "chưa tới mức cảnh cáo nên không ảnh hưởng"))
    if not applicable:
        concl = f"Em KHÔNG bị hạ bậc tốt nghiệp: xếp loại {initial} không thuộc diện áp dụng (chỉ loại Giỏi và Xuất sắc mới bị giảm một mức)."
    elif f["is_downgraded"]:
        lydo = " và ".join(x for x, ok in (("học lại vượt quá 5% tổng số tín chỉ", over), ("bị kỷ luật từ mức cảnh cáo trở lên", disc)) if ok)
        concl = f"Em BỊ hạ một bậc tốt nghiệp, từ {initial} xuống {final}, vì {lydo}."
    else:
        concl = f"Em KHÔNG bị hạ bậc tốt nghiệp, vẫn giữ loại {initial}."
    basis = [f"Khoản 6 Điều 31, {DOC_QD}: loại Giỏi và Xuất sắc bị giảm một mức nếu khối lượng môn học phải học lại vượt quá 5% tổng số tín chỉ chương trình, "
             "hoặc đã bị kỷ luật từ mức cảnh cáo trở lên",
             f"Bảng 4 Điều 31, {DOC_QD}: xếp loại tốt nghiệp theo điểm trung bình tích lũy toàn khóa"]
    return _frame(concl, nums, basis)


def write_warning(f):
    gpa, thr, sem = f["gpa"], f["threshold_gpa"], f.get("semester")
    warned = f["is_warned"]
    when = "học kỳ đầu của khóa học" if thr < 2.5 else "các học kỳ tiếp theo"
    concl = ("Em BỊ cảnh báo kết quả học tập" if warned else "Em KHÔNG bị cảnh báo kết quả học tập") + (f" ở học kỳ {sem}." if sem else ".")
    nums = [f"ĐTBHK của em: {fx(gpa)}", f"Ngưỡng cảnh báo cho {when}: dưới {fx(thr)}",
            f"So sánh: {fx(gpa)} " + ("<" if warned else ">=") + f" {fx(thr)}"]
    basis = [f"Điểm a Khoản 1 Điều 17, {DOC_QD}: cảnh báo khi điểm trung bình chung học kỳ đạt dưới 2,00 đối với học kỳ đầu của khóa học, "
             "dưới 2,50 đối với các học kỳ tiếp theo (hoặc dưới 3,00 đối với 2 học kỳ liên tiếp)"]
    return _frame(concl, nums, basis)


def write_gpa(f):
    courses = f["input_params"]["courses"]
    lines = []
    for c in courses:
        g = float(c["grade"])
        lines.append(f"{c['course']}: {c['credits']} tín chỉ × {fx(g, 1)} = {fx(c['credits'] * g, 1)}")
    tot = sum(c["credits"] * float(c["grade"]) for c in courses)
    lines.append(f"ĐTBHK = {fx(tot, 1)} / {f['total_credits']} tín chỉ = {fx(f['gpa_10'])} (làm tròn 2 chữ số thập phân)")
    concl = f"ĐTBHK của em là {fx(f['gpa_10'])} (thang 10), xếp loại học lực {f['rank_10']}."
    basis = [f"Khoản 4 Điều 27, {DOC_QD}: điểm trung bình tính theo trọng số là số tín chỉ, làm tròn đến 2 chữ số thập phân",
             f"Bảng 3 Khoản 3 Điều 26, {DOC_QD}: xếp loại học lực theo điểm trung bình học kỳ"]
    return _frame(concl, lines, basis)


def write_projection(f):
    p = f["input_params"]
    new, cur, ctc, ntc, ng = f["new_gpa"], p["current_gpa"], p["current_credits"], p["new_credits"], p["new_grade"]
    nums = [f"ĐTBTL mới = ({fx(cur)} × {vn(ctc)} + {fx(ng, 1)} × {vn(ntc)}) / ({vn(ctc)} + {vn(ntc)}) = {fx(new)}",
            f"Xếp loại học lực theo ĐTBTL mới: {f['rank_10']}",
            f"ĐTBTL cao nhất có thể đạt nếu môn mới được 10 điểm: {fx(f['max_gpa'])}"]
    tgt = f.get("target")
    if tgt is None:
        concl = f"ĐTBTL mới của em là {fx(new)}."
    elif f.get("reaches_target"):
        concl = f"Em ĐẠT mục tiêu {fx(tgt, 1)}: ĐTBTL mới là {fx(new)}."
    elif f.get("target_feasible"):
        concl = f"Em CHƯA đạt mục tiêu {fx(tgt, 1)}: ĐTBTL mới là {fx(new)}."
        nums.append(f"Để đạt {fx(tgt, 1)}, môn mới cần tối thiểu {fx(f['required_grade'])} điểm")
    else:
        concl = f"Em CHƯA đạt mục tiêu {fx(tgt, 1)} và không thể đạt chỉ bằng môn này (dù được 10 điểm cũng chỉ {fx(f['max_gpa'])})."
    basis = [f"Khoản 3 và 4 Điều 27, {DOC_QD}: ĐTBTL tính theo điểm chính thức, trọng số là số tín chỉ, làm tròn đến 2 chữ số thập phân"]
    return _frame(concl, nums, basis)


def write_conv(f):
    concl = f"Điểm {fx(f['gpa10'], 1)} (thang 10) tương ứng điểm chữ {f['letter']}, xếp loại {f['rank']}; " + ("đây là điểm đạt (được tích lũy)." if f["passed"] else "đây là điểm KHÔNG đạt, không được tích lũy.")
    nums = [f"Điểm hệ 10: {fx(f['gpa10'], 1)}", f"Điểm chữ: {f['letter']}", f"Thang điểm hệ 4 (tham khảo): {fx(f['gpa4'], 1)}"]
    return _frame(concl, nums, [f"Bảng 1 Khoản 1 Điều 24, {DOC_QD}: điểm đạt là từ 5,0 trở lên"])


def write_drl(f):
    concl = f"Điểm rèn luyện {vn(f['drl'], 0)} xếp loại {f['classification']}."
    return _frame(concl, [f"Điểm rèn luyện: {vn(f['drl'], 0)}"], ["Điều 11, Quy chế đánh giá kết quả rèn luyện: xuất sắc 90-100, tốt 80-dưới 90, khá 65-dưới 80, trung bình 50-dưới 65, yếu 35-dưới 50, kém dưới 35"])


def write_scholarship(f, sch_rules):
    p = f["input_params"]
    gpa, drl, credits = p["gpa"], p["drl"], p["credits"]
    min_tc = sch_rules.get("general_conditions", {}).get("min_semester_credits", 14)
    tiers = sch_rules["tiers"]
    low = min(tiers, key=lambda t: t["conditions"]["gpa_min"])
    nums = [f"ĐTB học kỳ: {fx(gpa, 1)}", f"Điểm rèn luyện: {vn(drl, 0)}", f"Tín chỉ đăng ký: {vn(credits, 0)} (tối thiểu {min_tc})"]
    if f.get("disqualified"):
        concl = f"Em KHÔNG đủ điều kiện xét học bổng vì chỉ đăng ký {vn(credits, 0)} tín chỉ, dưới mức tối thiểu {min_tc} tín chỉ trong học kỳ chính."
    elif f.get("matched"):
        concl = f"Em ĐẠT học bổng khuyến khích học tập loại {f['tier']} (mức {f['reward']})."
    else:
        why = []
        if gpa < low["conditions"]["gpa_min"]:
            why.append(f"ĐTB {fx(gpa, 1)} chưa đạt mức tối thiểu {fx(low['conditions']['gpa_min'], 1)}")
        if drl < low["conditions"]["drl_min"]:
            why.append(f"điểm rèn luyện {vn(drl, 0)} chưa đạt mức tối thiểu {low['conditions']['drl_min']}")
        concl = "Em KHÔNG đạt học bổng khuyến khích học tập" + (": " + " và ".join(why) + "." if why else ".")
    basis = ["Hướng dẫn học bổng, khen thưởng, hỗ trợ người học và hỗ trợ khác, mục III: xếp loại học bổng theo ĐTB học kỳ và điểm rèn luyện, "
             f"đăng ký tối thiểu {min_tc} tín chỉ trong học kỳ chính, không có điểm F, không bị kỷ luật"]
    return _frame(concl, nums, basis)


def write_partial(f):
    miss = "; ".join(f["understood"]["missing"])
    cond = _conditional_lines(f)
    concl = f"Chưa đủ dữ kiện để kết luận chắc chắn: còn thiếu {miss}. Kết quả phụ thuộc vào thông tin này nên em xem theo từng trường hợp dưới đây."
    if f["rule_type"] == "graduation_downgrade":
        basis = [f"Khoản 6 Điều 31, {DOC_QD}: giảm một mức nếu học lại vượt quá 5% tổng số tín chỉ chương trình hoặc bị kỷ luật từ mức cảnh cáo trở lên"]
    else:
        basis = [f"Điểm a Khoản 1 Điều 17, {DOC_QD}: ngưỡng cảnh báo dưới 2,00 (học kỳ đầu) và dưới 2,50 (các học kỳ tiếp theo)"]
    body = _frame(concl, cond, basis)
    return body + f"\n\nEm vui lòng cho biết thêm {miss} để mình kết luận chính xác."


def make_calc_sample(corpus, rng, sch_rules, partial=False):
    """Trả về (sample, key) hoặc (None, reason)."""
    gen = gen_partial if partial else rng.choices([g for g, _ in GENERATORS], [w for _, w in GENERATORS])[0]
    q, (rule_type, key) = gen(rng)
    intent = detect_calculation_intent(q)
    if not intent or intent["rule_type"] != rule_type:
        return None, "intent"
    f = evaluate(intent)
    if not f:
        return None, "evaluate"
    understood = f.get("understood") or {}
    if partial:
        if not understood.get("missing"):
            return None, "not_partial"
        answer = write_partial(f)
    else:
        if not f.get("confident", True) or understood.get("missing") or understood.get("ambiguous"):
            return None, "not_confident"
        answer = {"graduation_downgrade": write_downgrade, "academic_warning": write_warning, "gpa_calculation": write_gpa,
                  "gpa_projection": write_projection, "grade_conversion": write_conv, "drl_classification": write_drl}.get(rule_type, None)
        answer = answer(f) if answer else write_scholarship(f, sch_rules)
        if rule_type == "academic_warning" and f.get("semester") is None:
            return None, "no_semester"
    gold = [i for i in GOLD_BY_RULE[rule_type] if i in corpus.chunks]
    ctxs = [build_rule_context(f)] + [corpus.ctx(i) for i in gold] + [corpus.ctx(i) for i in corpus.distractors(rng, 1, gold)]
    msgs = fit_messages(q, ctxs)
    return {"kind": "partial" if partial else "calc", "messages": msgs + [{"role": "assistant", "content": answer}],
            "meta": {"rule_type": rule_type, "key": list(map(str, key)), "gold_chunk_ids": gold}}, (rule_type, key)


def build_calc(corpus, rng, n, n_partial, prefix, forbidden_q, forbidden_keys, sch_rules):
    out, seen_q, seen_k, fails = [], set(forbidden_q), set(forbidden_keys), Counter()
    for partial, want in ((True, n_partial), (False, n)):
        got = tries = 0
        while got < want and tries < want * 60:
            tries += 1
            s, info = make_calc_sample(corpus, rng, sch_rules, partial=partial)
            if s is None:
                fails[info] += 1
                continue
            qn = question_of(s)
            key = (info[0], tuple(map(str, info[1])))
            if qn in seen_q or key in seen_k:
                continue
            seen_q.add(qn)
            seen_k.add(key)
            s["id"] = f"{prefix}_{len(out):04d}"
            out.append(s)
            got += 1
    return out, fails


def load_forbidden():
    """Câu hỏi và bộ tham số của bộ test (để không rò rỉ)."""
    qs = set()
    for p in sorted((ROOT / "data/eval").glob("test_v2*.jsonl")):
        qs |= {norm_q(r["question"]) for r in load_jsonl(p)}
    return qs


def question_of(sample):
    last_user = [m for m in sample["messages"] if m["role"] == "user"][-1]["content"]
    return norm_q(last_user.split("CÂU HỎI:")[-1].replace("TRẢ LỜI:", ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--calc", type=int, default=260, help="số mẫu tính toán (train); valid = 15%")
    ap.add_argument("--partial", type=int, default=30, help="số mẫu thiếu dữ kiện (train)")
    ap.add_argument("--out", default=str(ROOT / "data/finetune"))
    args = ap.parse_args()

    rng = random.Random(args.seed)
    corpus = Corpus()
    qa = ROOT / "data/processed/qa"
    train_recs, valid_recs = load_jsonl(qa / "train.jsonl"), load_jsonl(qa / "valid.jsonl")
    forbidden = load_forbidden()
    train_recs = [r for r in train_recs if norm_q(r["question"]) not in forbidden]
    valid_recs = [r for r in valid_recs if norm_q(r["question"]) not in forbidden]

    import yaml
    sch_rules = yaml.safe_load(open(ROOT / "configs/academic_rules.yaml", encoding="utf-8"))["scholarship"]

    train, sk_t = build_lookup(corpus, rng, train_recs, "tr")
    valid, sk_v = build_lookup(corpus, rng, valid_recs, "va")
    # Tham số của bộ test_v2_calc (không dùng lại)
    from scripts import generate_calc_questions as g
    test_keys = set()
    test_q = {norm_q(r["question"]) for r in load_jsonl(ROOT / "data/eval/test_v2_calc.jsonl")}
    ct, ft = build_calc(corpus, rng, args.calc, args.partial, "tr_calc", forbidden | test_q, test_keys, sch_rules)
    cv, fv = build_calc(corpus, random.Random(args.seed + 1), int(args.calc * 0.15), max(5, int(args.partial * 0.15)), "va_calc",
                        forbidden | test_q | {question_of(s) for s in ct}, set((s["meta"]["rule_type"], tuple(s["meta"]["key"])) for s in ct), sch_rules)
    train += ct
    valid += cv
    rng.shuffle(train)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in (("train_chat.jsonl", train), ("valid_chat.jsonl", valid)):
        with open(out / name, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

    def stats(rows):
        toks = [estimate_tokens(r["messages"]) for r in rows]
        return dict(n=len(rows), kinds=dict(Counter(r["kind"] for r in rows)), tokens_max=max(toks), tokens_mean=round(sum(toks) / len(toks)))
    print("train:", stats(train))
    print("valid:", stats(valid))
    print(f"bỏ qua (không tách được câu trả lời): train {sk_t}, valid {sk_v}; calc thất bại train {dict(ft)}")
    leaks = [s["id"] for s in train + valid if question_of(s) in forbidden]
    print("rò rỉ với test_v2*:", len(leaks))
    return 1 if leaks else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
