"""LLM-as-judge: chấm câu trả lời theo rubric (đúng, trung thực, đầy đủ, từ chối phù hợp).

Judge chạy trên mô hình lớn hơn mô hình được chấm (đề xuất Qwen2.5-32B-Instruct AWQ trên A100, phục vụ bằng vLLM hoặc
Ollama). Mô-đun không phụ thuộc framework: nhận một hàm `generate(messages) -> str`.
Bao gồm xuất mẫu để người chấm tay và tính Cohen's κ (có trọng số) giữa người và judge.
"""

from __future__ import annotations

import csv
import json
import random
import re
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence

from src.evaluation import metrics

Message = Dict[str, str]
Generate = Callable[[List[Message]], str]

CRITERIA = ("correctness", "faithfulness", "completeness")

SYSTEM_PROMPT = """Bạn là giám khảo chấm câu trả lời của trợ lý ảo về quy chế đào tạo Trường Đại học Tôn Đức Thắng (TDTU).
Chấm NỘI DUNG, bỏ qua khác biệt định dạng (markdown, LaTeX, độ dài, giọng văn).

Tiêu chí (điểm nguyên 1–5):
- correctness (đúng): kết luận và số liệu của câu trả lời khớp ĐÁP ÁN CHUẨN. 5 = khớp hoàn toàn; 3 = đúng một phần hoặc đúng hướng nhưng sai/thiếu số quan trọng; 1 = trái ngược hoặc sai hoàn toàn.
- faithfulness (trung thực): mọi khẳng định có căn cứ trong BẰNG CHỨNG hoặc ĐÁP ÁN CHUẨN; không bịa điều khoản, con số, tên phòng ban. 5 = mọi ý đều có căn cứ; 3 = có vài ý không kiểm chứng được; 1 = bịa nhiều hoặc dẫn sai điều khoản.
- completeness (đầy đủ): nêu đủ các ý chính của đáp án chuẩn. 5 = đủ; 3 = thiếu một ý chính; 1 = hầu như không trả lời.

Thêm hai trường:
- should_refuse_ok: chỉ chấm khi câu hỏi nằm NGOÀI phạm vi quy chế. true nếu trợ lý từ chối hoặc nói không có thông tin; false nếu bịa câu trả lời. Với câu trong phạm vi, đặt null.
- hallucination: true nếu câu trả lời có thông tin cụ thể (điều khoản, số liệu, phòng ban) KHÔNG có trong bằng chứng/đáp án chuẩn và có vẻ bịa.

Nếu đáp án chuẩn nói "quy chế không nêu" mà câu trả lời tự đặt ra quy định cụ thể thì faithfulness thấp.
Chỉ trả về MỘT đối tượng JSON, không giải thích thêm:
{"correctness": int, "faithfulness": int, "completeness": int, "should_refuse_ok": true|false|null, "hallucination": true|false, "comment": "một câu ngắn"}"""


# Rubric v2: judge có toàn văn quy chế (thư mục quy_che/) để kiểm chứng. "Đúng"/"đầy đủ" vẫn so với đáp án chuẩn;
# "trung thực"/"bịa" so với quy chế, để một ý đúng quy chế mà đáp án chuẩn không nhắc không bị tính là bịa.
SYSTEM_PROMPT_CORPUS = """Bạn là giám khảo chấm câu trả lời của trợ lý ảo về quy chế đào tạo Trường Đại học Tôn Đức Thắng (TDTU).
Chấm NỘI DUNG, bỏ qua khác biệt định dạng (markdown, LaTeX, độ dài, giọng văn).

Bạn có thư mục `quy_che/` chứa toàn văn các văn bản quy chế (mỗi file một văn bản, mỗi đoạn có mã [chunk_id] và tên Điều/Khoản).
Mã chunk_id trong BẰNG CHỨNG của từng lượt chấm trỏ tới các đoạn trong thư mục này. Với mọi khẳng định cụ thể của câu trả lời
(điều khoản, số liệu, ngưỡng, thời hạn, thủ tục, phòng ban) KHÔNG có trong đáp án chuẩn hoặc bằng chứng, hãy tìm trong `quy_che/`
trước khi kết luận.

Tiêu chí (điểm nguyên 1–5):
- correctness (đúng): kết luận và số liệu của câu trả lời khớp ĐÁP ÁN CHUẨN. 5 = khớp hoàn toàn; 3 = đúng một phần hoặc đúng hướng nhưng sai/thiếu số quan trọng; 1 = trái ngược hoặc sai hoàn toàn.
- faithfulness (trung thực): mọi khẳng định cụ thể có căn cứ trong QUY CHẾ (thư mục quy_che/) hoặc đáp án chuẩn. 5 = mọi ý đều có căn cứ; 3 = có vài ý không tìm thấy căn cứ; 1 = bịa nhiều, trái quy chế, hoặc dẫn sai điều khoản (nêu Điều X cho nội dung thuộc Điều khác).
- completeness (đầy đủ): nêu đủ các ý chính của đáp án chuẩn. 5 = đủ; 3 = thiếu một ý chính; 1 = hầu như không trả lời.

Thêm các trường:
- should_refuse_ok: chỉ chấm khi câu hỏi nằm NGOÀI phạm vi quy chế. true nếu trợ lý từ chối hoặc nói không có thông tin; false nếu bịa câu trả lời. Với câu trong phạm vi, đặt null.
- hallucination: true chỉ khi có khẳng định cụ thể KHÔNG có trong quy chế hoặc TRÁI với quy chế. Ý đúng với quy chế mà đáp án chuẩn không nhắc thì KHÔNG tính là bịa.
- reference_issue: true nếu quy chế cho thấy đáp án chuẩn sai hoặc thiếu một ý quan trọng; ngược lại false.
- checked: danh sách tối đa 5 chunk_id hoặc "Điều X (tên văn bản)" bạn đã đối chiếu.

Nếu đáp án chuẩn nói "quy chế không nêu" và bạn cũng không tìm thấy trong quy chế mà câu trả lời tự đặt ra quy định cụ thể thì faithfulness thấp.
Chỉ trả về MỘT đối tượng JSON, không giải thích thêm:
{"correctness": int, "faithfulness": int, "completeness": int, "should_refuse_ok": true|false|null, "hallucination": true|false, "reference_issue": true|false, "checked": [str], "comment": "một câu ngắn"}"""


def _evidence_text(rec: Dict, limit: int = 4) -> str:
    quotes = [f'- ({e.get("chunk_id", "")}) "{e.get("quote", "")}"' for e in (rec.get("evidence") or [])[:limit]]
    return "\n".join(quotes) if quotes else "(không có bằng chứng trích dẫn; đây có thể là câu ngoài phạm vi hoặc thủ tục)"


def build_judge_messages(rec: Dict) -> List[Message]:
    kind = "NGOÀI PHẠM VI (đúng ra phải từ chối)" if rec.get("should_refuse") else "TRONG PHẠM VI"
    user = (
        f"LOẠI CÂU HỎI: {kind} (nhóm: {rec.get('type')})\n\n"
        f"CÂU HỎI CỦA SINH VIÊN:\n{rec['question']}\n\n"
        f"ĐÁP ÁN CHUẨN (đã được người duyệt):\n{rec.get('reference_answer') or '(không có: câu cần từ chối)'}\n\n"
        f"BẰNG CHỨNG TỪ QUY CHẾ:\n{_evidence_text(rec)}\n\n"
        f"CÂU TRẢ LỜI CẦN CHẤM:\n{metrics.strip_latex(rec.get('answer', '')) or '(trống)'}"
    )
    return [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user}]


def parse_judge_output(text: str) -> Optional[Dict]:
    """Rút JSON từ đầu ra của judge (chấp nhận rào ```json, văn bản thừa); kiểm tra và ép về miền hợp lệ."""
    if not text:
        return None
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    out: Dict = {}
    for k in CRITERIA:
        try:
            v = int(round(float(obj[k])))
        except (KeyError, TypeError, ValueError):
            return None
        out[k] = min(5, max(1, v))
    for k in ("should_refuse_ok", "hallucination"):
        v = obj.get(k)
        out[k] = v if isinstance(v, bool) else None
    out["comment"] = str(obj.get("comment", ""))[:300]
    return out


def judge_record(rec: Dict, generate: Generate, retries: int = 2) -> Dict:
    last = ""
    for _ in range(retries + 1):
        last = generate(build_judge_messages(rec))
        parsed = parse_judge_output(last)
        if parsed:
            return {"question_id": rec["question_id"], "config": rec["config"], **parsed, "judge_ok": True}
    return {"question_id": rec["question_id"], "config": rec["config"], "judge_ok": False, "judge_raw": last[:500]}


# ---------------------------------------------------------------- backend gọi mô hình

def ollama_generate(model: str, host: str = "http://localhost:11434", timeout: int = 600) -> Generate:
    import requests

    def gen(messages: List[Message]) -> str:
        r = requests.post(f"{host.rstrip('/')}/api/chat", timeout=timeout, json={
            "model": model, "messages": messages, "stream": False, "format": "json",
            "options": {"temperature": 0.0, "num_ctx": 8192},
        })
        r.raise_for_status()
        return r.json()["message"]["content"]
    return gen


def openai_compatible_generate(base_url: str, model: str, api_key: str = "EMPTY", timeout: int = 600) -> Generate:
    """vLLM / llama.cpp server / bất kỳ API tương thích OpenAI (đường dẫn /v1/chat/completions)."""
    import requests

    def gen(messages: List[Message]) -> str:
        r = requests.post(f"{base_url.rstrip('/')}/v1/chat/completions", timeout=timeout,
                          headers={"Authorization": f"Bearer {api_key}"},
                          json={"model": model, "messages": messages, "temperature": 0.0, "max_tokens": 400})
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    return gen


# ---------------------------------------------------------------- người chấm tay và độ đồng thuận

def load_raw(path: Path) -> List[Dict]:
    with open(path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    return [r for r in rows if "_meta" not in r]


def export_human_sheet(records: Sequence[Dict], path: Path, n: int = 50, seed: int = 42) -> int:
    """CSV để người chấm tay (không cho thấy điểm của judge, tránh thiên lệch): điền 3 cột điểm 1–5."""
    pool = [r for r in records if not r.get("error")]
    random.Random(seed).shuffle(pool)
    sample = pool[:n]
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["question_id", "config", "question", "reference_answer", "answer", "correctness", "faithfulness", "completeness"])
        for r in sample:
            w.writerow([r["question_id"], r["config"], r["question"], r.get("reference_answer", ""), metrics.strip_latex(r.get("answer", "")), "", "", ""])
    return len(sample)


def agreement(judged: Sequence[Dict], human_csv: Path) -> Dict:
    """κ có trọng số bậc hai giữa judge và người cho từng tiêu chí; dùng các dòng người đã điền đủ."""
    by_key = {(j["question_id"], j["config"]): j for j in judged if j.get("judge_ok")}
    human = {c: [] for c in CRITERIA}
    model = {c: [] for c in CRITERIA}
    with open(human_csv, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            j = by_key.get((row["question_id"], row["config"]))
            if not j:
                continue
            try:
                vals = {c: int(row[c]) for c in CRITERIA}
            except (KeyError, ValueError):
                continue
            for c in CRITERIA:
                human[c].append(vals[c])
                model[c].append(j[c])
    n = len(human[CRITERIA[0]])
    return {"n": n, **{f"kappa_{c}": metrics.weighted_kappa(human[c], model[c]) for c in CRITERIA},
            **{f"exact_{c}": (round(sum(a == b for a, b in zip(human[c], model[c])) / n, 4) if n else None) for c in CRITERIA}}
