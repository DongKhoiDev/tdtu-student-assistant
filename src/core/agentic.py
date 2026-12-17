"""Các bước agentic của pipeline: Doc Grader, viết lại truy vấn, tự kiểm tra (self-reflection).

Chuyển từ thiết kế CRAG của dự án TBS, rút gọn cho quy chế TDTU (không có web search, không có văn bản hết hiệu lực):
- Doc Grader: MỘT lượt LLM gắn nhãn từng đoạn (relevant / partial / irrelevant) + mức bao phủ; CODE quyết định
  đủ căn cứ hay chưa và giữ đoạn nào: luôn giữ GRADER_ANCHOR đoạn hạng đầu theo rerank, grader chỉ THÊM đoạn
  relevant/partial xếp thấp hơn (≤ GRADER_MAX_KEEP). JSON hỏng → giữ top theo thứ hạng rerank, đánh dấu UNVERIFIED.
  (Đo trên tập phát triển: để grader được loại đoạn thì nó gán "irrelevant" cho đoạn chuẩn ở hạng 1–3, recall giảm.)
- Viết lại truy vấn: chỉ khi không có đoạn nào liên quan (INCORRECT), LLM viết lại câu hỏi sang thuật ngữ quy chế
  để truy xuất lại một lần.
- Tự kiểm tra: chỉ cho câu tra cứu (câu tính toán đã có Rule Guard), bỏ qua khi bản nháp là câu từ chối; LLM chỉ
  bắt khẳng định không có trong tài liệu, sai thì viết lại một lần với nhận xét thẩm định.

Mọi bước dùng cùng model nền của cấu hình (`ollama_model`), nhiệt độ 0. LLM không chạy được → bước đó tự bỏ qua.
"""

import json
import logging
import re
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

from src.common.io_utils import load_config
from src.core import generation
from src.core.config import resolve_config_path

logger = logging.getLogger(__name__)

# Số đoạn truy xuất đưa vào Doc Grader, số ký tự trích mỗi đoạn khi chấm, số đoạn và tổng ký tự giữ lại để sinh
GRADER_DEPTH = 15
GRADER_EXCERPT_CHARS = 1000
GRADER_MAX_KEEP = 5
GRADER_MAX_CONTEXT_CHARS = 9000
GRADER_ANCHOR = 3   # số đoạn hạng đầu theo rerank luôn được giữ, grader không loại được

VERDICT_RANK = {"CORRECT": 3, "UNVERIFIED": 2, "AMBIGUOUS": 1, "INCORRECT": 0}

LLM = Callable[[str, str, int], str]   # (system, user, max_tokens) -> văn bản; "" khi lỗi


def make_llm(config_path: str = "configs/config.yaml") -> LLM:
    """Hàm gọi model nền qua Ollama ở nhiệt độ 0; trả "" nếu Ollama không chạy hoặc lỗi."""
    def call(system: str, user: str, max_tokens: int = 512) -> str:
        try:
            cfg = load_config(str(resolve_config_path(config_path)))
            if cfg.get("model", {}).get("llm_provider", "ollama") != "ollama":
                return ""
            target = generation.resolve_ollama_target(cfg, use_finetuned=False)
            if not target["available"]:
                return ""
            return generation._generate_with_ollama(
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                model=target["model"], base_url=target["base_url"], temperature=0.0,
                max_new_tokens=max_tokens, timeout=target["timeout"], num_ctx=target["num_ctx"],
            )
        except Exception as e:
            logger.warning("Gọi LLM cho bước agentic lỗi: %s", e)
            return ""
    return call


def _chunk_id(ctx: Dict) -> str:
    return ctx.get("chunk_id") or ctx.get("metadata", {}).get("chunk_id", "")


def _title(ctx: Dict) -> str:
    meta = ctx.get("metadata", {})
    return " | ".join(p for p in (meta.get("source", ""), meta.get("article", ""), meta.get("clause", "")) if p)


def _json_object(raw: str) -> Optional[Dict]:
    """Đối tượng JSON đầu tiên trong văn bản của LLM (bỏ ```json, <think>); None nếu không đọc được."""
    if not raw:
        return None
    cleaned = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL)
    cleaned = re.sub(r"```(?:json)?", "", cleaned)
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
    except (ValueError, TypeError):
        return None
    return data if isinstance(data, dict) else None


# ---------------------------------------------------------------- Doc Grader

def excerpt(text: str, query: str, size: int = GRADER_EXCERPT_CHARS) -> str:
    """~size ký tự cho grader: phần đầu đoạn (thường là khoản chính) + cửa sổ khớp nhiều từ của câu hỏi nhất."""
    text = (text or "").strip()
    if len(text) <= size:
        return text
    head_len = size * 2 // 5
    window = size - head_len
    head, rest = text[:head_len], text[head_len:]
    q_tokens = {t for t in re.findall(r"[a-zà-ỹ0-9]+", (query or "").lower()) if len(t) > 1}
    rest_lower = rest.lower()
    best_start, best_score = 0, -1
    for start in range(0, max(1, len(rest) - window + 1), 100):
        score = sum(rest_lower[start:start + window].count(t) for t in q_tokens)
        if score > best_score:
            best_start, best_score = start, score
    gap = " … " if best_start > 0 else ""
    return f"{head}{gap}{rest[best_start:best_start + window].strip()} …[đã cắt bớt]"


GRADER_SYSTEM = ("Bạn là người thẩm định tài liệu cho trợ lý giải đáp quy chế sinh viên Trường Đại học Tôn Đức Thắng. "
                 "Chỉ trả về MỘT đối tượng JSON hợp lệ, không giải thích, không dùng markdown.")


def build_grader_user(question: str, candidates: List[Dict]) -> str:
    docs = "\n\n".join(f"[{i}] {_title(c)}\n{excerpt(c.get('text', ''), question)}" for i, c in enumerate(candidates, 1))
    return f"""CÂU HỎI: "{question}"

CÁC ĐOẠN QUY CHẾ ỨNG VIÊN (đoạn dài đã bị cắt bớt, đánh dấu "…[đã cắt bớt]"):
{docs}

NHIỆM VỤ:
1. Gán nhãn TỪNG đoạn theo NỘI DUNG. Nếu tiêu đề và phần trích cho thấy đoạn quy định đúng vấn đề được hỏi thì coi là
   "relevant", KHÔNG coi phần bị cắt bớt là thông tin còn thiếu.
   - "relevant": chứa thông tin trực tiếp trả lời câu hỏi (toàn bộ hoặc một phần).
   - "partial": cùng chủ đề, hữu ích làm bối cảnh nhưng không trực tiếp trả lời.
   - "irrelevant": không liên quan đến câu hỏi (ví dụ câu hỏi về tốt nghiệp nhưng đoạn nói về học bổng, thư khen).
2. "coverage": các đoạn gộp lại trả lời câu hỏi ở mức nào?
   - "full": đủ căn cứ để trả lời đúng trọng tâm (không cần mọi chi tiết phụ).
   - "partial": chỉ trả lời được một phần, thiếu thông tin quan trọng.
   - "none": không trả lời được.
3. "missing": nêu ngắn gọn thông tin còn thiếu nếu coverage khác "full", ngược lại để chuỗi rỗng.

Định dạng bắt buộc:
{{"docs": [{{"id": 1, "label": "relevant"}}, {{"id": 2, "label": "irrelevant"}}], "coverage": "full", "missing": ""}}"""


def parse_grader_output(raw: str, n_docs: int) -> Optional[Tuple[List[str], str, str]]:
    """(nhãn theo thứ tự ứng viên, coverage, missing), hoặc None khi JSON hỏng / không có nhãn hợp lệ nào.
    Đoạn LLM bỏ sót được coi là irrelevant."""
    data = _json_object(raw)
    if data is None or not isinstance(data.get("docs"), list):
        return None
    labels = ["irrelevant"] * n_docs
    valid = 0
    for entry in data["docs"]:
        if not isinstance(entry, dict):
            continue
        try:
            idx = int(entry.get("id")) - 1
        except (TypeError, ValueError):
            continue
        label = str(entry.get("label", "")).strip().lower()
        if 0 <= idx < n_docs and label in ("relevant", "partial", "irrelevant"):
            labels[idx] = label
            valid += 1
    if valid == 0:
        return None
    coverage = str(data.get("coverage", "")).strip().lower()
    if coverage not in ("full", "partial", "none"):
        coverage = "full" if "relevant" in labels else ("partial" if "partial" in labels else "none")
    return labels, coverage, str(data.get("missing", "") or "").strip()


def decide_verdict(labels: List[str], coverage: str) -> Tuple[str, List[int]]:
    """Quy tắc bằng code: CORRECT khi có đoạn relevant và LLM xác nhận đủ; AMBIGUOUS khi chỉ có một phần;
    INCORRECT khi không có gì. Thứ tự giữ: relevant rồi partial, mỗi nhóm theo thứ hạng truy xuất."""
    rel = [i for i, l in enumerate(labels) if l == "relevant"]
    par = [i for i, l in enumerate(labels) if l == "partial"]
    if rel and coverage == "full":
        verdict = "CORRECT"
    elif rel or (par and coverage != "none"):
        verdict = "AMBIGUOUS"
    else:
        verdict = "INCORRECT"
    return verdict, rel + par


def select_contexts(candidates: List[Dict], keep_idx: List[int], max_keep: int = GRADER_MAX_KEEP,
                    budget_chars: int = GRADER_MAX_CONTEXT_CHARS) -> List[Dict]:
    """Giữ các đoạn được chọn trong giới hạn số đoạn / tổng ký tự; luôn giữ ít nhất 1 đoạn (đoạn hạng đầu nếu không chọn được gì)."""
    kept, total = [], 0
    for i in keep_idx:
        if len(kept) >= max_keep:
            break
        n = len(candidates[i].get("text", ""))
        if kept and total + n > budget_chars:
            continue
        kept.append(candidates[i])
        total += n
    if not kept and candidates:
        kept = [candidates[0]]
    return kept


@dataclass
class GradeResult:
    verdict: str                       # CORRECT / AMBIGUOUS / INCORRECT / UNVERIFIED (LLM lỗi)
    contexts: List[Dict]               # các đoạn giữ lại để sinh câu trả lời
    candidates: List[str] = field(default_factory=list)    # chunk_id các ứng viên đã chấm
    labels: List[str] = field(default_factory=list)
    coverage: str = ""
    missing: str = ""

    def log(self) -> Dict:
        return {"verdict": self.verdict, "coverage": self.coverage, "missing": self.missing,
                "candidates": self.candidates, "labels": self.labels, "kept": [_chunk_id(c) for c in self.contexts]}


def grade_documents(question: str, candidates: List[Dict], llm: LLM, max_keep: int = GRADER_MAX_KEEP) -> GradeResult:
    ids = [_chunk_id(c) for c in candidates]
    if not candidates:
        return GradeResult("INCORRECT", [], ids)
    budget = max(GRADER_MAX_CONTEXT_CHARS, max_keep * 1800)
    parsed = parse_grader_output(llm(GRADER_SYSTEM, build_grader_user(question, candidates), 600), len(candidates))
    if parsed is None:
        return GradeResult("UNVERIFIED", select_contexts(candidates, list(range(len(candidates))), max_keep, budget), ids)
    labels, coverage, missing = parsed
    verdict, keep_idx = decide_verdict(labels, coverage)
    anchor = list(range(min(GRADER_ANCHOR, len(candidates))))
    keep_idx = anchor + [i for i in keep_idx if i not in anchor]
    return GradeResult(verdict, select_contexts(candidates, keep_idx, max_keep, budget), ids, labels, coverage,
                       missing if verdict != "CORRECT" else "")


def needs_rewrite(grade: GradeResult) -> bool:
    """Chỉ viết lại khi không đoạn nào liên quan; AMBIGUOUS chiếm gần hết câu nên viết lại cả AMBIGUOUS chỉ tăng độ trễ."""
    return grade.verdict == "INCORRECT"


REWRITE_SYSTEM = ("Bạn là chuyên gia tra cứu quy chế đào tạo và công tác sinh viên Trường Đại học Tôn Đức Thắng. "
                  "Viết lại câu hỏi đời thường của sinh viên thành MỘT câu truy vấn ngắn (5–15 từ) dùng đúng thuật ngữ "
                  "trong quy chế (ví dụ: điểm trung bình tích lũy, cảnh báo học tập, buộc thôi học, hạ mức xếp loại tốt nghiệp, "
                  "nghỉ học tạm thời). Giữ nguyên các con số trong câu hỏi. Chỉ xuất câu truy vấn, không giải thích.")


def rewrite_query(question: str, missing: str, llm: LLM) -> Optional[str]:
    """Câu truy vấn mới, hoặc None nếu LLM lỗi / trả về không dùng được."""
    user = f"Câu hỏi: {question}"
    if missing:
        user += f"\nThông tin tài liệu hiện có còn thiếu (ưu tiên tìm phần này): {missing[:300]}"
    raw = llm(REWRITE_SYSTEM, user, 80)
    line = next((l for l in (raw or "").splitlines() if l.strip()), "")
    line = re.sub(r"^(câu truy vấn|truy vấn)\s*:\s*", "", line.strip(), flags=re.IGNORECASE).strip(" \"'*`")
    if not (4 <= len(line) <= 300) or line.lower() == question.strip().lower():
        return None
    return line


def best_grade(a: GradeResult, b: GradeResult) -> GradeResult:
    """Kết quả tốt hơn giữa hai vòng; hòa thì giữ vòng đầu (truy xuất theo đúng câu hỏi gốc)."""
    return b if VERDICT_RANK[b.verdict] > VERDICT_RANK[a.verdict] else a


# ---------------------------------------------------------------- Tự kiểm tra (câu tra cứu)

REFLECTION_PLACEHOLDER = "<khẳng định sai cụ thể> — tài liệu ghi: <nội dung đúng>"

REFLECTION_SYSTEM = f"""Bạn là người thẩm định câu trả lời của trợ lý giải đáp quy chế sinh viên TDTU.
Đối chiếu BẢN NHÁP với TÀI LIỆU, chỉ tìm lỗi SAI SỰ THẬT:
1. Con số, tỷ lệ, mốc thời gian, Điều/Khoản trong bản nháp không khớp tài liệu.
2. Khẳng định trong bản nháp không có trong tài liệu (bịa).
3. Bản nháp lấy quy định của chủ đề khác (học bổng, thư khen...) làm căn cứ sai.
KHÔNG yêu cầu bổ sung ý, KHÔNG yêu cầu trả lời thay cho câu "không có thông tin", không bắt lỗi diễn đạt.
Không tìm thấy lỗi nào thuộc 3 loại trên thì phải trả passed = true.

Trả về đúng một khối JSON:
{{"passed": true, "critique": "Hợp lệ"}}
hoặc
{{"passed": false, "critique": "{REFLECTION_PLACEHOLDER}"}}"""


def build_reflection_user(question: str, contexts: List[Dict], draft: str) -> str:
    docs = "\n\n".join(f"[{_title(c)}]\n{c.get('text', '').strip()}" for c in contexts)
    return f"--- CÂU HỎI ---\n{question}\n\n--- TÀI LIỆU ---\n{docs or '(Không có)'}\n\n--- BẢN NHÁP CÂU TRẢ LỜI ---\n{draft}"


def reflect(question: str, contexts: List[Dict], draft: str, llm: LLM) -> Dict:
    """{"passed", "critique", "error"}; JSON hỏng hoặc LLM lỗi → passed=True kèm error=True (giữ bản nháp)."""
    data = _json_object(llm(REFLECTION_SYSTEM, build_reflection_user(question, contexts, draft), 300))
    if data is None or "passed" not in data:
        return {"passed": True, "critique": "", "error": True}
    passed = data.get("passed")
    if isinstance(passed, str):
        passed = passed.strip().lower() not in ("false", "0", "no")
    critique = str(data.get("critique", "") or "").strip()
    if not passed and (not critique or critique.startswith("<") or REFLECTION_PLACEHOLDER in critique):
        passed = True   # chép lại câu mẫu, không chỉ ra lỗi cụ thể nào → giữ bản nháp
    return {"passed": bool(passed), "critique": critique, "error": False}


def correction_messages(messages: List[Dict], draft: str, critique: str) -> List[Dict]:
    """Prompt viết lại: giữ nguyên prompt sinh (có tài liệu và quy tắc), thêm bản nháp và nhận xét thẩm định."""
    return list(messages) + [
        {"role": "assistant", "content": draft},
        {"role": "user", "content": f"Bản trả lời trên có sai sót: {critique}\n"
                                    "Hãy viết lại câu trả lời hoàn chỉnh, chỉ dựa trên NGỮ CẢNH đã cho, theo đúng các quy tắc."},
    ]
