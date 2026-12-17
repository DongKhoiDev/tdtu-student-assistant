"""Pipeline RAG hợp nhất: Rule Engine → Truy xuất → [Doc Grader] → Prompt → Sinh câu trả lời → Rule Guard / [tự kiểm tra].

MỘT generator `_run()` thực hiện toàn bộ luồng; hai điểm vào chỉ khác cách dùng:
- `rag_pipeline()`        : chạy hết rồi trả về dict kết quả (endpoint /api/ask).
- `rag_pipeline_stream()` : phát từng sự kiện (endpoint /api/ask/stream):
    {"type": "meta",    "config", "sources", "understood"}
    {"type": "delta",   "content"}
    {"type": "replace", "content"}   # Rule Guard thay toàn bộ câu trả lời khi LLM sai kết luận
    {"type": "done",    "processing_time_ms", "timings_ms", "model_used"}
    {"type": "step",    "id", "status": "start"|"done", "label", "detail", "ms"}   # vết xử lý cho giao diện
Sự kiện `step` chỉ thông báo tiến trình, không làm đổi câu trả lời hay kết quả của `rag_pipeline()`.

Hỗ trợ 4 cấu hình thí nghiệm A/B/C/D:
    A: Base model, No RAG | B: Base model, RAG | C: Fine-tuned, No RAG | D: Fine-tuned, RAG
"""

import logging
import time
from typing import Dict, Generator, List, Optional

from src.core.prompts import build_chat_messages, estimate_tokens
from src.rules.rule_guard import apply_rule_guard, build_rule_context, should_bypass_llm
from src.common.io_utils import load_config
from src.core import agentic, generation
from src.core.config import resolve_config_path
from src.core.conversation import check_conversational_intent
from src.core.query import contextualize_query, filter_irrelevant_contexts
from src.core.retrieval import retrieve_context
from src.core.sources import _build_rule_engine_sources, build_sources
from src.core.text_utils import clean_answer, normalize_math_delimiters
from src.evaluation.metrics import is_refusal   # cùng định nghĩa "từ chối" với thước đo

logger = logging.getLogger(__name__)

CONFIG_MATRIX = {
    (False, False): "A",  # Base, No RAG
    (True, False):  "B",  # Base, RAG
    (False, True):  "C",  # Fine-tuned, No RAG
    (True, True):   "D",  # Fine-tuned, RAG (Full system)
}

# Công tắc ablation (None = theo configs/config.yaml). Các bước agentic (grader, reflection, topic_rules) mặc định tắt
# vì mỗi bước thêm một lượt gọi LLM (demo trên GTX 1650 đã mất 1,5–2,5 phút/câu); run_eval bật ở mức L6/L7.
ABLATION_DEFAULTS = {"hybrid": None, "rerank": None, "rule_engine": True, "guard": True,
                     "grader": False, "reflection": False, "topic_rules": False}

# Nhịp stream giả lập cho câu trả lời tất định (không qua LLM) để giao diện hiện chữ mượt
_SMALLTALK_DELAY_S = 0.015
_RULE_ANSWER_DELAY_S = 0.012


def _ms_since(t0: float) -> int:
    return int((time.perf_counter() - t0) * 1000)


def _step(step_id: str, status: str, label: str, detail: str = "", ms: Optional[int] = None) -> Dict:
    """Sự kiện vết xử lý (chỉ phát khi stream)."""
    event = {"type": "step", "id": step_id, "status": status, "label": label, "detail": detail}
    if ms is not None:
        event["ms"] = ms
    return event


_VERDICT_VI = {"CORRECT": "đủ căn cứ", "AMBIGUOUS": "chưa chắc chắn", "INCORRECT": "không đủ căn cứ",
               "UNVERIFIED": "không đọc được đầu ra, giữ theo thứ hạng"}
_GUARD_VI = {"keep": "kết luận khớp, giữ nguyên", "append": "bổ sung số liệu còn thiếu", "replace": "kết luận sai, thay bằng kết quả tính"}


def _retrieval_detail(contexts: List[Dict], grader_log: Optional[Dict]) -> str:
    n = sum(1 for c in contexts if c)
    if not grader_log:
        return f"{n} đoạn văn bản"
    parts = [_VERDICT_VI.get(grader_log.get("verdict", ""), grader_log.get("verdict", "")),
             f"giữ {len(grader_log.get('kept') or [])}/{len(grader_log.get('candidates') or [])} đoạn"]
    if grader_log.get("rewritten_query"):
        parts.append(f"đã viết lại truy vấn: “{grader_log['rewritten_query']}”")
    return "; ".join(parts)


def _guard_log(guard, raw_answer: str) -> Dict:
    """Thông tin Rule Guard ghi vào debug log."""
    return {
        "action": guard.action,
        "verified": not guard.problems,
        "problems": guard.problems,
        "raw_answer": raw_answer,
    }


def _log_interaction(**kwargs) -> None:
    """Ghi debug log toàn bộ input/output của AI; không bao giờ làm hỏng luồng trả lời."""
    try:
        from src.core.debug_logger import log_interaction
        log_interaction(**kwargs)
    except Exception as e_log:
        logger.warning("Debug logger error: %s", e_log)


def _drain(gen: Generator) -> Dict:
    """Chạy hết generator và lấy giá trị `return` (dict kết quả)."""
    try:
        while True:
            next(gen)
    except StopIteration as stop:
        return stop.value


def _detect_rule(question: str):
    """Rule Engine: tính toán tất định cho câu hỏi có số liệu. Returns (calc_intent, rule_fact)."""
    try:
        from src.rules.rule_engine import detect_calculation_intent, evaluate
        calc_intent = detect_calculation_intent(question)
        if calc_intent:
            rule_fact = evaluate(calc_intent)
            if rule_fact:
                logger.info(
                    "Rule Engine activated: type=%s, result=%s",
                    calc_intent["rule_type"], rule_fact.get("explanation", "")[:100],
                )
            return calc_intent, rule_fact
    except Exception as e_rule:
        logger.warning("Rule Engine error (non-fatal, fallback to RAG): %s", e_rule)
    return None, None


def _grade_and_rewrite(question: str, retrieve, max_keep: int, config_path: str) -> tuple:
    """Doc Grader trên GRADER_DEPTH đoạn; thiếu căn cứ thì viết lại truy vấn, truy xuất và chấm lại một lần,
    giữ vòng tốt hơn. Returns (contexts, grader_log)."""
    llm = agentic.make_llm(config_path)
    grade = agentic.grade_documents(question, retrieve(question, agentic.GRADER_DEPTH), llm, max_keep)
    log: Dict = {"rounds": 1}
    if agentic.needs_rewrite(grade):
        new_query = agentic.rewrite_query(question, grade.missing, llm)
        if new_query:
            second = agentic.grade_documents(question, retrieve(new_query, agentic.GRADER_DEPTH), llm, max_keep)
            log.update({"rounds": 2, "rewritten_query": new_query, "first_verdict": grade.verdict})
            grade = agentic.best_grade(grade, second)
    log.update(grade.log())
    return grade.contexts, log


def _regenerate(cfg: Dict, use_finetuned: bool, messages: List[Dict], temperature: float, max_new_tokens: int) -> str:
    """Sinh lại (bước sửa của tự kiểm tra) bằng đúng model sinh câu trả lời; "" nếu không gọi được Ollama."""
    if cfg.get("model", {}).get("llm_provider", "ollama") != "ollama":
        return ""
    target = generation.resolve_ollama_target(cfg, use_finetuned)
    if not target["available"]:
        return ""
    try:
        return generation._generate_with_ollama(
            messages=messages, model=target["model"], base_url=target["base_url"], temperature=temperature,
            max_new_tokens=max_new_tokens, timeout=target["timeout"], num_ctx=target["num_ctx"],
        )
    except Exception as e:
        logger.warning("Sinh lại sau tự kiểm tra lỗi: %s", e)
        return ""


def _run(
    question: str,
    use_rag: bool,
    use_finetuned: bool,
    top_k: Optional[int],
    temperature: float,
    config_path: str,
    history: Optional[List[Dict]],
    streaming: bool,
    options: Optional[Dict] = None,
) -> Generator[Dict, None, Dict]:
    """Luồng xử lý duy nhất. Khi `streaming` thì phát sự kiện; luôn `return` dict kết quả đầy đủ.

    `options` dùng cho ablation study: hybrid / rerank (None = theo config),
    rule_engine (False = bỏ Rule Engine), guard (False = có Rule Engine nhưng không đối chiếu kết luận),
    grader (Doc Grader + viết lại truy vấn), reflection (tự kiểm tra câu tra cứu), topic_rules (quy tắc theo chủ đề).
    """
    opts = {**ABLATION_DEFAULTS, **(options or {})}
    start = time.time()
    config_label = CONFIG_MATRIX.get((use_rag, use_finetuned), "?")
    endpoint = "/api/ask/stream" if streaming else "/api/ask"

    # Bước 0: hội thoại xã giao (chào hỏi, cảm ơn...) — không qua RAG/LLM
    direct_reply = check_conversational_intent(question)
    if direct_reply:
        if streaming:
            yield {"type": "meta", "config": config_label, "sources": []}
            for word in direct_reply.split(" "):
                yield {"type": "delta", "content": word + " "}
                time.sleep(_SMALLTALK_DELAY_S)
        elapsed_ms = int((time.time() - start) * 1000)
        if streaming:
            yield {"type": "done", "processing_time_ms": elapsed_ms}
        return {
            "answer": direct_reply,
            "sources": [],
            "contexts": [],
            "config": config_label,
            "use_rag": use_rag,
            "use_finetuned": use_finetuned,
            "processing_time_ms": elapsed_ms,
        }

    # Bước 0.5: Rule Engine
    timings: Dict[str, int] = {}
    t_step = time.perf_counter()
    calc_intent, rule_fact = _detect_rule(question) if opts["rule_engine"] else (None, None)
    timings["rule_engine_ms"] = _ms_since(t_step)
    if streaming and opts["rule_engine"]:
        topic = ((rule_fact or {}).get("understood") or {}).get("topic") or (rule_fact or {}).get("rule_type", "")
        detail = f"kích hoạt: {topic.lower()}" if rule_fact else "không kích hoạt (câu tra cứu)"
        yield _step("rule_engine", "done", "Mô-đun suy luận dựa trên luật", detail, timings["rule_engine_ms"])

    # Dữ liệu đầu vào phi lý (is_anomaly): từ chối tất định NGAY, bỏ qua Retrieval / Rerank / Grader / LLM
    rule_context: Optional[Dict] = None
    if rule_fact and rule_fact.get("explanation"):
        rule_context = build_rule_context(rule_fact)
        if should_bypass_llm(rule_fact):
            rule_answer = rule_fact["explanation"]
            rule_sources = _build_rule_engine_sources(rule_fact)
            understood = rule_fact.get("understood")
            if streaming:
                yield {"type": "meta", "config": config_label, "sources": rule_sources, "understood": understood}
                words = rule_answer.split(" ")
                for i, word in enumerate(words):
                    yield {"type": "delta", "content": word + (" " if i < len(words) - 1 else "")}
                    time.sleep(_RULE_ANSWER_DELAY_S)
            elapsed_ms = int((time.time() - start) * 1000)
            _log_interaction(
                question=question,
                ai_input_messages=[{"role": "user", "content": question}],
                ai_output_text=rule_answer,
                endpoint=endpoint,
                config_label=config_label,
                model_name="rule_engine (input rejected)",
                use_rag=use_rag,
                use_finetuned=use_finetuned,
                rule_fact=rule_fact,
                contexts=[rule_context],
                history=history,
                elapsed_ms=elapsed_ms,
            )
            if streaming:
                yield {"type": "done", "processing_time_ms": elapsed_ms}
            return {
                "answer": rule_answer,
                "understood": understood,
                "sources": rule_sources,
                "contexts": [rule_context],
                "config": config_label,
                "use_rag": use_rag,
                "use_finetuned": use_finetuned,
                "processing_time_ms": elapsed_ms,
            }

    # Bước 1: truy xuất (nếu bật RAG)
    t_step = time.perf_counter()
    contexts: List[Dict] = []
    grader_log: Optional[Dict] = None
    retrieval_label = "Truy xuất và đánh giá truy xuất" if opts["grader"] else "Truy xuất đoạn văn bản"
    if use_rag and streaming:
        yield _step("retrieval", "start", retrieval_label)
    if use_rag:
        search_query = contextualize_query(question, history)
        rule_type_val = calc_intent.get("rule_type") if (rule_fact and calc_intent) else None
        effective_k = min(max(top_k or 5, 1), 8)
        max_retrieved = max(1, effective_k - 1) if rule_fact else effective_k

        def _retrieve(query: str, k: Optional[int], keep: Optional[int] = None) -> List[Dict]:
            raw_contexts = retrieve_context(
                query=query, top_k=k, config_path=config_path,
                use_hybrid=opts["hybrid"], use_rerank=opts["rerank"],
            )
            return filter_irrelevant_contexts(
                question=question,
                contexts=raw_contexts,
                rule_type=rule_type_val,
                max_retrieved=keep or k,
            )

        if opts["grader"]:
            contexts, grader_log = _grade_and_rewrite(search_query, _retrieve, max_retrieved, config_path)
        else:
            contexts = _retrieve(search_query, top_k, max_retrieved)
    timings["retrieval_ms"] = _ms_since(t_step)   # có Doc Grader: gồm cả lượt chấm, viết lại và truy xuất lại
    if use_rag and streaming:
        yield _step("retrieval", "done", retrieval_label, _retrieval_detail(contexts, grader_log), timings["retrieval_ms"])

    # Bước 1.5: ghép facts của Rule Engine vào đầu ngữ cảnh để LLM diễn giải; Rule Guard đối chiếu sau khi sinh.
    if rule_context is not None:
        contexts = [rule_context] + contexts

    sources = build_sources(contexts)
    understood = rule_fact.get("understood") if rule_fact else None
    if streaming:
        # Gửi sớm citations + config để giao diện hiển thị trước khi LLM sinh xong
        yield {"type": "meta", "config": config_label, "sources": sources, "understood": understood}

    # Bước 2: dựng prompt (kèm lịch sử, tự cắt để không vượt cửa sổ ngữ cảnh)
    cfg = load_config(str(resolve_config_path(config_path)))
    provider = cfg.get("model", {}).get("llm_provider", "ollama")
    effective_use_rag = use_rag or (rule_fact is not None)
    max_new_tokens = int(cfg.get("model", {}).get("max_new_tokens", 1024))
    messages = build_chat_messages(
        question=question,
        contexts=contexts if effective_use_rag else None,
        use_rag=effective_use_rag,
        history=history,
        max_prompt_tokens=generation._prompt_token_budget(cfg, max_new_tokens),
        topic_rules=opts["topic_rules"],
    )

    answer: Optional[str] = None
    log_endpoint = endpoint
    gen_info: Dict = {}   # model THỰC SỰ đã dùng (có thể khác cấu hình nếu Ollama chuyển model dự phòng)
    if streaming:
        yield _step("generation", "start", "Sinh câu trả lời")

    # Bước 3a: stream qua Ollama
    if streaming and provider == "ollama":
        target = generation.resolve_ollama_target(cfg, use_finetuned, default_timeout=180.0)
        if target["available"]:
            streamed_tokens: List[str] = []
            try:
                t_step = time.perf_counter()
                for token in generation._stream_with_ollama(
                    messages=messages,
                    model=target["model"],
                    base_url=target["base_url"],
                    temperature=temperature,
                    top_p=0.9,
                    max_new_tokens=max_new_tokens,
                    timeout=target["timeout"],
                    info=gen_info,
                    num_ctx=target["num_ctx"],
                ):
                    if not streamed_tokens:
                        timings["first_token_ms"] = _ms_since(t_step)
                    streamed_tokens.append(token)
                    yield {"type": "delta", "content": token}
                timings["generation_ms"] = _ms_since(t_step)
            except Exception as e:
                if not streamed_tokens:
                    logger.warning("Streaming with Ollama failed (%s), falling back to static generation", e)
                else:
                    # Đã gửi một phần cho UI: KHÔNG sinh lại từ đầu (tránh câu trả lời bị lặp đôi)
                    logger.warning("Streaming with Ollama interrupted after %d tokens (%s)", len(streamed_tokens), e)

            if streamed_tokens:
                gen_info.setdefault("model", target["model"])
                if target["model"] != target["requested"]:
                    gen_info.setdefault("fallback_from", target["requested"])
                answer = "".join(streamed_tokens)
                cleaned = clean_answer(answer)
                if cleaned != answer:
                    yield {"type": "replace", "content": cleaned}
                    answer = cleaned
                if rule_fact and rule_context and opts["guard"]:
                    t_step = time.perf_counter()
                    guard = apply_rule_guard(answer, rule_fact)
                    rule_fact = {**rule_fact, "llm_guard": _guard_log(guard, answer)}
                    if guard.action == "append":
                        yield {"type": "delta", "content": guard.addition}
                    elif guard.action == "replace":
                        yield {"type": "replace", "content": guard.answer}
                    answer = guard.answer
                    timings["guard_ms"] = _ms_since(t_step)

    # Bước 3b: sinh một lần (chế độ thường, hoặc khi không stream được qua Ollama)
    if answer is None:
        if streaming:
            log_endpoint = "/api/ask/stream (fallback)"
        t_step = time.perf_counter()
        gen_info = {}
        raw_answer = generation.generate_answer(
            question=question,
            contexts=contexts,
            use_rag=effective_use_rag,
            use_finetuned=use_finetuned,
            max_new_tokens=max_new_tokens,
            temperature=temperature,
            config_path=config_path,
            history=history,
            info=gen_info,
            topic_rules=opts["topic_rules"],
        )
        timings["generation_ms"] = _ms_since(t_step)
        raw_answer = normalize_math_delimiters(raw_answer)   # \( \) \[ \] -> $ $$ (khớp bộ hiển thị và bộ chấm điểm)
        raw_answer = clean_answer(raw_answer)
        answer = raw_answer
        if rule_fact and rule_context and opts["guard"]:
            t_step = time.perf_counter()
            guard = apply_rule_guard(raw_answer, rule_fact)
            rule_fact = {**rule_fact, "llm_guard": _guard_log(guard, raw_answer)}
            answer = guard.answer
            timings["guard_ms"] = _ms_since(t_step)
        if streaming:
            yield {"type": "delta", "content": answer}

    if streaming:
        yield _step("generation", "done", "Sinh câu trả lời", gen_info.get("model", ""), timings.get("generation_ms"))
        if rule_fact and rule_fact.get("llm_guard"):
            action = rule_fact["llm_guard"]["action"]
            yield _step("guard", "done", "Kiểm chứng kết luận bằng luật", _GUARD_VI.get(action, action), timings.get("guard_ms"))

    # Bước 4: tự kiểm tra cho câu tra cứu (câu tính toán đã có Rule Guard đối chiếu bằng code)
    reflection_log: Optional[Dict] = None
    if streaming and opts["reflection"] and contexts and answer and (rule_fact is not None or is_refusal(answer)):
        reason = "câu tính toán đã được kiểm chứng bằng luật" if rule_fact is not None else "câu trả lời là từ chối hoặc báo thiếu thông tin"
        yield _step("reflection", "done", "Tự kiểm chứng câu trả lời", f"bỏ qua: {reason}")
    # Bỏ qua bản nháp từ chối: đo trên tập phát triển, sửa lại câu từ chối biến câu ngoài phạm vi thành câu bịa
    if opts["reflection"] and rule_fact is None and contexts and answer and not is_refusal(answer):
        t_step = time.perf_counter()
        if streaming:
            yield _step("reflection", "start", "Tự kiểm chứng câu trả lời")
        check = agentic.reflect(question, contexts, answer, agentic.make_llm(config_path))
        reflection_log = {**check, "rewritten": False}
        if not check["passed"] and check["critique"]:
            tail = agentic.correction_messages([], answer, check["critique"])
            base = build_chat_messages(
                question=question, contexts=contexts, use_rag=True, history=history,
                max_prompt_tokens=max(512, generation._prompt_token_budget(cfg, max_new_tokens) - estimate_tokens(tail)),
                topic_rules=opts["topic_rules"],
            )
            corrected = _regenerate(cfg, use_finetuned, base + tail, temperature, max_new_tokens)
            if corrected.strip():
                reflection_log.update({"rewritten": True, "draft": answer})
                answer = clean_answer(normalize_math_delimiters(corrected))
                if streaming:
                    yield {"type": "replace", "content": answer}
        timings["reflection_ms"] = _ms_since(t_step)
        if streaming:
            if check.get("error"):
                detail = "không đọc được đầu ra, giữ bản nháp"
            elif reflection_log["rewritten"]:
                detail = f"phát hiện vấn đề, đã sinh lại: {check['critique'][:160]}"
            elif not check["passed"]:
                detail = "phát hiện vấn đề nhưng không sinh lại được, giữ bản nháp"
            else:
                detail = "đạt, giữ nguyên"
            yield _step("reflection", "done", "Tự kiểm chứng câu trả lời", detail, timings["reflection_ms"])

    elapsed_ms = int((time.time() - start) * 1000)
    configured_model = (
        cfg.get("model", {}).get("ollama_finetuned_model", "qwen2.5-tdtu")
        if use_finetuned else cfg.get("model", {}).get("ollama_model", "qwen2.5:7b")
    )
    model_used = gen_info.get("model") or configured_model
    _log_interaction(
        question=question,
        ai_input_messages=messages,
        ai_output_text=answer,
        endpoint=log_endpoint,
        config_label=config_label,
        model_name=model_used,
        use_rag=use_rag,
        use_finetuned=use_finetuned,
        rule_fact=rule_fact,
        contexts=contexts,
        history=history,
        elapsed_ms=elapsed_ms,
    )
    logger.info(
        "rag_pipeline%s: config=%s, model=%s, sources=%d, time=%dms, timings=%s",
        "_stream" if streaming else "", config_label, model_used, len(sources), elapsed_ms, timings,
    )

    result = {
        "answer": answer,
        "sources": sources,
        "contexts": contexts,
        "config": config_label,
        "use_rag": use_rag,
        "use_finetuned": use_finetuned,
        "processing_time_ms": elapsed_ms,
        "timings_ms": timings,
        "understood": understood,
        "model_used": model_used,
        "options": opts,
        "rule_type": rule_fact.get("rule_type") if rule_fact else None,
        "guard": rule_fact.get("llm_guard") if rule_fact else None,   # {action, verified, problems, raw_answer} hoặc None
        "grader": grader_log,           # {verdict, coverage, missing, candidates, labels, kept, rounds, rewritten_query?} hoặc None
        "reflection": reflection_log,   # {passed, critique, error, rewritten, draft?} hoặc None
    }
    if gen_info.get("fallback_from"):
        result["model_fallback_from"] = gen_info["fallback_from"]
    if streaming:
        done = {"type": "done", "processing_time_ms": elapsed_ms, "timings_ms": timings, "model_used": model_used}
        if gen_info.get("fallback_from"):
            done["model_fallback_from"] = gen_info["fallback_from"]
        yield done
    return result


def rag_pipeline(
    question: str,
    use_rag: bool = True,
    use_finetuned: bool = False,
    top_k: Optional[int] = None,
    temperature: float = 0.3,
    config_path: str = "configs/config.yaml",
    history: Optional[List[Dict]] = None,
    options: Optional[Dict] = None,
) -> Dict:
    """Pipeline tổng hợp: Rule Engine → Retrieval → Prompt → Generation → Rule Guard (hỗ trợ chat history).

    Args:
        question: Câu hỏi của sinh viên.
        use_rag: True để bật retrieval.
        use_finetuned: True để dùng fine-tuned model.
        top_k: Số chunks truy xuất (None = lấy từ config).
        temperature: Nhiệt độ generation.
        config_path: Đường dẫn config.yaml.
        history: Lịch sử hội thoại các lượt trước.
        options: Công tắc ablation (hybrid, rerank, rule_engine, guard); None = hệ thống đầy đủ.

    Returns:
        Dict kết quả: answer, sources, contexts, config, processing_time_ms, timings_ms, understood, model_used...
    """
    return _drain(_run(question, use_rag, use_finetuned, top_k, temperature, config_path, history, streaming=False, options=options))


def rag_pipeline_stream(
    question: str,
    use_rag: bool = True,
    use_finetuned: bool = False,
    top_k: Optional[int] = None,
    temperature: float = 0.3,
    config_path: str = "configs/config.yaml",
    history: Optional[List[Dict]] = None,
    options: Optional[Dict] = None,
):
    """Generator streaming của pipeline (xem sự kiện `meta`/`delta`/`replace`/`done` ở docstring module)."""
    yield from _run(question, use_rag, use_finetuned, top_k, temperature, config_path, history, streaming=True, options=options)
