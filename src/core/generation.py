"""Sinh câu trả lời: Ollama (ưu tiên, có streaming), HuggingFace transformers, hoặc stub trích xuất."""

import logging
import time
from pathlib import Path
from typing import Dict, List, Optional

from src.core.prompts import build_chat_messages
from src.common.io_utils import load_config
from src.core import local_llm
from src.core.config import resolve_config_path
from src.core.text_utils import has_cjk

logger = logging.getLogger(__name__)

# Cache nạp lười
_OLLAMA_AVAILABLE = None  # Track whether Ollama is responsive


def _note_model(info: Optional[Dict], model: str, fallback_from: Optional[str] = None) -> None:
    """Ghi model THỰC SỰ đã sinh câu trả lời vào `info` (khác model cấu hình khi Ollama chuyển sang model dự phòng)."""
    if info is None:
        return
    info["model"] = model
    if fallback_from and fallback_from != model:
        info["fallback_from"] = fallback_from
        logger.warning("Câu trả lời được sinh bởi model dự phòng '%s' thay vì '%s'", model, fallback_from)


def resolve_ollama_target(cfg: Dict, use_finetuned: bool, default_timeout: float = 90.0) -> Dict:
    """Chọn model Ollama sẽ dùng.

    Nếu model fine-tuned chưa được kéo/tạo trong Ollama thì dùng model nền có sẵn.

    Returns:
        {"model", "requested", "base_url", "timeout", "available"}; `requested` là model theo cấu hình,
        `model` là model sẽ dùng (khác nhau khi đã chuyển sang model nền).
    """
    model_cfg = cfg.get("model", {})
    requested = (
        model_cfg.get("ollama_finetuned_model", "qwen2.5-tdtu")
        if use_finetuned else
        model_cfg.get("ollama_model", "qwen2.5:7b")
    )
    base_url = model_cfg.get("ollama_base_url", "http://localhost:11434")
    timeout = float(model_cfg.get("ollama_timeout", default_timeout))
    # Cửa sổ ngữ cảnh truyền cho Ollama ở mỗi lời gọi. Không truyền thì Ollama tự chọn theo VRAM
    # (4k khi GPU dưới 24 GB) và cắt bỏ phần đầu prompt dài, ví dụ prompt của bộ đánh giá truy xuất.
    num_ctx = model_cfg.get("ollama_runtime_num_ctx")

    model = requested
    if not _is_ollama_available(base_url, model):
        base_model_name = model_cfg.get("ollama_model", "qwen2.5:7b")
        if _is_ollama_available(base_url, base_model_name):
            logger.info("Model '%s' không có trong Ollama. Tự động chuyển sang model nền '%s'", model, base_model_name)
            model = base_model_name

    return {
        "model": model,
        "requested": requested,
        "base_url": base_url,
        "timeout": timeout,
        "num_ctx": int(num_ctx) if num_ctx else None,
        "available": _is_ollama_available(base_url, model),
    }


def _is_ollama_available(
    base_url: str = "http://localhost:11434",
    model: Optional[str] = None,
    timeout: float = 3.0,
) -> bool:
    """Kiểm tra xem Ollama server có đang chạy và model có sẵn không."""
    global _OLLAMA_AVAILABLE
    endpoint = f"{base_url.rstrip('/')}/api/tags"
    try:
        import httpx
        resp = httpx.get(endpoint, timeout=timeout)
        if resp.status_code == 200:
            if model:
                data = resp.json()
                models = [m.get("name", "") for m in data.get("models", [])]
                model_base = model.split(":")[0]
                has_model = any(model in m or m.startswith(model_base) for m in models)
                _OLLAMA_AVAILABLE = has_model
                return has_model
            _OLLAMA_AVAILABLE = True
            return True
    except Exception:
        # Fallback to urllib
        try:
            import json
            import urllib.request
            with urllib.request.urlopen(endpoint, timeout=timeout) as res:
                if res.status == 200:
                    if model:
                        data = json.loads(res.read().decode("utf-8"))
                        models = [m.get("name", "") for m in data.get("models", [])]
                        model_base = model.split(":")[0]
                        has_model = any(model in m or m.startswith(model_base) for m in models)
                        _OLLAMA_AVAILABLE = has_model
                        return has_model
                    _OLLAMA_AVAILABLE = True
                    return True
        except Exception:
            pass

    _OLLAMA_AVAILABLE = False
    return False


def deduplicate_repetitive_text(text: str) -> str:
    """Loại bỏ các dòng hoặc câu bị lặp lại liên tục do LLM degeneration."""
    if not text:
        return text
    lines = text.split("\n")
    cleaned_lines = []
    prev_line = None
    repeat_count = 0
    for line in lines:
        s = line.strip()
        if s and s == prev_line:
            repeat_count += 1
            if repeat_count < 2:
                cleaned_lines.append(line)
        else:
            prev_line = s if s else None
            repeat_count = 0
            cleaned_lines.append(line)
    return "\n".join(cleaned_lines)


def _generate_with_ollama(
    messages: List[Dict],
    model: str = "qwen2.5:7b",
    base_url: str = "http://localhost:11434",
    temperature: float = 0.3,
    top_p: float = 0.9,
    max_new_tokens: int = 1024,
    timeout: float = 180.0,
    info: Optional[Dict] = None,
    num_ctx: Optional[int] = None,
) -> str:
    """Sinh câu trả lời qua Ollama API (/api/chat).

    Args:
        messages: Danh sách messages theo format [{"role": "...", "content": "..."}].
        model: Tên model trong Ollama (ví dụ: "qwen2.5:7b").
        base_url: URL của Ollama service.
        temperature: Nhiệt độ sinh văn bản.
        top_p: Top-p sampling.
        max_new_tokens: Số token tối đa sinh ra.
        timeout: Thời gian chờ response (giây).
        info: dict (tùy chọn) được điền model thực sự đã dùng: {"model", "fallback_from"}.
    """
    endpoint = f"{base_url.rstrip('/')}/api/chat"

    def _call_model(target_model: str) -> str:
        payload = {
            "model": target_model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "top_p": top_p,
                "repeat_penalty": 1.18,
                "repeat_last_n": 128,
                "num_predict": max_new_tokens,
            },
        }
        if num_ctx:
            payload["options"]["num_ctx"] = num_ctx
        try:
            import httpx
            with httpx.Client(timeout=timeout) as client:
                resp = client.post(endpoint, json=payload)
                resp.raise_for_status()
                data = resp.json()
                raw_ans = data.get("message", {}).get("content", "").strip()
                return deduplicate_repetitive_text(raw_ans)
        except Exception as e_httpx:
            # Nếu Ollama đã trả về mã lỗi HTTP (như 500 OOM hoặc 404), urllib cũng sẽ bị lỗi y hệt.
            # Ném lỗi ngay để vòng lặp fallback chuyển sang model khác lập tức.
            if hasattr(e_httpx, "response") and e_httpx.response is not None and e_httpx.response.status_code >= 400:
                raise e_httpx
            logger.warning("httpx request to Ollama failed (%s), trying urllib fallback...", e_httpx)
            import json
            import urllib.request
            req = urllib.request.Request(
                endpoint,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=timeout) as res:
                data = json.loads(res.read().decode("utf-8"))
                raw_ans = data.get("message", {}).get("content", "").strip()
                return deduplicate_repetitive_text(raw_ans)

    try:
        text = _call_model(model)
        _note_model(info, model)
        return text
    except Exception as e_orig:
        fallbacks = [m for m in ["qwen2.5:1.5b", "qwen2.5:7b", "qwen2.5-tdtu", "qwen:latest"] if m != model]
        for fb_model in fallbacks:
            logger.warning("Ollama error with '%s': %s. Retrying with fallback '%s'...", model, e_orig, fb_model)
            try:
                text = _call_model(fb_model)
                _note_model(info, fb_model, fallback_from=model)
                return text
            except Exception as e_fallback:
                logger.error("Fallback to '%s' failed: %s", fb_model, e_fallback)
        raise e_orig


def _stream_with_ollama(
    messages: List[Dict],
    model: str = "qwen2.5:7b",
    base_url: str = "http://localhost:11434",
    temperature: float = 0.3,
    top_p: float = 0.9,
    max_new_tokens: int = 1024,
    timeout: float = 240.0,
    info: Optional[Dict] = None,
    num_ctx: Optional[int] = None,
):
    """Generator sinh câu trả lời qua Ollama API (/api/chat) ở chế độ streaming.

    `info` (tùy chọn) được điền model thực sự đã stream: {"model", "fallback_from"}.
    """
    import json
    import re
    import httpx

    endpoint = f"{base_url.rstrip('/')}/api/chat"

    def _stream_target(target_model: str):
        payload = {
            "model": target_model,
            "messages": messages,
            "stream": True,
            "options": {
                "temperature": temperature,
                "top_p": top_p,
                "repeat_penalty": 1.18,
                "repeat_last_n": 128,
                "num_predict": max_new_tokens,
            },
        }
        if num_ctx:
            payload["options"]["num_ctx"] = num_ctx
        with httpx.Client(timeout=timeout) as client:
            with client.stream("POST", endpoint, json=payload) as resp:
                resp.raise_for_status()
                recent_phrases = []
                buf = ""
                for line in resp.iter_lines():
                    if line:
                        try:
                            data = json.loads(line)
                            content = data.get("message", {}).get("content", "")
                            if content:
                                buf += content
                                # Kiểm tra vòng lặp lặp lại (repetition degeneration guard)
                                while True:
                                    m = re.search(r"[\n\.\?\!]", buf)
                                    if not m:
                                        break
                                    idx = m.end()
                                    segment = buf[:idx].strip().lower()
                                    buf = buf[idx:]
                                    if len(segment) >= 20:
                                        if recent_phrases.count(segment) >= 2:
                                            logger.warning(
                                                "Stream repetition guard triggered: '%s'. Halting stream.",
                                                segment[:60]
                                            )
                                            return
                                        recent_phrases.append(segment)
                                        if len(recent_phrases) > 40:
                                            recent_phrases.pop(0)
                                yield content
                        except Exception:
                            pass

    yielded = False
    try:
        for chunk in _stream_target(model):
            if not yielded:
                _note_model(info, model)
            yielded = True
            yield chunk
    except Exception as e_stream:
        if yielded:
            # Đã gửi một phần: stream lại bằng model khác sẽ làm câu trả lời bị lặp đôi
            raise
        fallbacks = [m for m in ["qwen2.5:1.5b", "qwen2.5:7b", "qwen2.5-tdtu", "qwen:latest"] if m != model]
        success = False
        for fb_model in fallbacks:
            logger.warning("Stream error with '%s': %s. Retrying with fallback '%s'...", model, e_stream, fb_model)
            fb_yielded = False
            try:
                for chunk in _stream_target(fb_model):
                    if not fb_yielded:
                        _note_model(info, fb_model, fallback_from=model)
                    fb_yielded = True
                    yield chunk
                success = True
                break
            except Exception as e_fb:
                if fb_yielded:
                    raise  # đã gửi một phần: thử model khác sẽ làm câu trả lời bị lặp đôi
                logger.error("Stream fallback to '%s' failed: %s", fb_model, e_fb)
        if not success:
            raise e_stream


_LLM_READY_CACHE = {"timestamp": 0.0, "ready": False}


def is_llm_ready(config_path: str = "configs/config.yaml") -> bool:
    """Kiểm tra LLM có sẵn sàng phục vụ không (Ollama hoặc Transformers) với cache 10s."""
    now = time.time()
    if now - _LLM_READY_CACHE["timestamp"] < 10.0:
        return _LLM_READY_CACHE["ready"]

    global _OLLAMA_AVAILABLE

    cfg_path = resolve_config_path(config_path)
    cfg = load_config(str(cfg_path))
    provider = cfg.get("model", {}).get("llm_provider", "ollama")

    ready = False
    if provider == "ollama":
        base_url = cfg.get("model", {}).get("ollama_base_url", "http://localhost:11434")
        model = cfg.get("model", {}).get("ollama_model", "qwen2.5:7b")
        finetuned_model = cfg.get("model", {}).get("ollama_finetuned_model", "qwen2.5-tdtu")
        if _is_ollama_available(base_url, model) or _is_ollama_available(base_url, finetuned_model):
            ready = True

    if not ready and local_llm.is_loaded():
        ready = True

    _LLM_READY_CACHE["timestamp"] = now
    _LLM_READY_CACHE["ready"] = ready
    return ready


def _prompt_token_budget(cfg: Dict, max_new_tokens: int) -> int:
    """Số token tối đa cho prompt để prompt + câu trả lời vừa cửa sổ ngữ cảnh (num_ctx) của Ollama."""
    num_ctx = int(cfg.get("model", {}).get("ollama_num_ctx", 4096))
    return max(512, num_ctx - max_new_tokens - 64)


def generate_answer(
    question: str,
    contexts: List[Dict],
    use_rag: bool = True,
    use_finetuned: bool = False,
    max_new_tokens: int = 1024,
    temperature: float = 0.3,
    top_p: float = 0.9,
    config_path: str = "configs/config.yaml",
    history: Optional[List[Dict]] = None,
    info: Optional[Dict] = None,
    topic_rules: bool = False,
) -> str:
    """Sinh câu trả lời bằng LLM (ưu tiên Ollama qwen2.5:7b / qwen2.5-tdtu, fallback transformers/stub).

    Args:
        question: Câu hỏi của người dùng.
        contexts: Danh sách context từ retriever.
        use_rag: True để dùng RAG prompt với context.
        use_finetuned: True để dùng fine-tuned model.
        max_new_tokens: Số token tối đa sinh ra.
        temperature: Nhiệt độ sampling (0 = deterministic).
        top_p: Top-p (nucleus) sampling.
        config_path: Đường dẫn config.yaml.
        history: Lịch sử hội thoại các lượt trước.

        info: dict (tùy chọn) được điền model thực sự đã dùng: {"model", "fallback_from"}.
        topic_rules: thêm quy tắc trình bày + quy tắc theo chủ đề vào system prompt.

    Returns:
        Câu trả lời dạng string.
    """
    cfg_path = resolve_config_path(config_path)
    cfg = load_config(str(cfg_path))
    provider = cfg.get("model", {}).get("llm_provider", "ollama")

    # Build chat messages (cắt bớt nếu vượt cửa sổ ngữ cảnh)
    messages = build_chat_messages(
        question=question,
        contexts=contexts if use_rag else None,
        use_rag=use_rag,
        history=history,
        max_prompt_tokens=_prompt_token_budget(cfg, max_new_tokens),
        topic_rules=topic_rules,
    )

    # 1. Thử Ollama nếu được cấu hình
    if provider == "ollama":
        target = resolve_ollama_target(cfg, use_finetuned, default_timeout=90.0)
        ollama_model = target["model"]

        if target["available"]:
            try:
                logger.info("Generating answer with Ollama (%s)...", ollama_model)
                answer = _generate_with_ollama(
                    messages=messages,
                    model=ollama_model,
                    base_url=target["base_url"],
                    temperature=temperature,
                    top_p=top_p,
                    max_new_tokens=max_new_tokens,
                    timeout=target["timeout"],
                    info=info,
                    num_ctx=target["num_ctx"],
                )
                if has_cjk(answer) and temperature > 0:
                    # Lẫn tiếng Trung: sinh lại một lần ở nhiệt độ 0; còn sót thì pipeline lọc bằng clean_answer
                    logger.warning("Answer contains CJK characters, regenerating with temperature 0")
                    retry = _generate_with_ollama(
                        messages=messages, model=ollama_model, base_url=target["base_url"], temperature=0.0,
                        top_p=top_p, max_new_tokens=max_new_tokens, timeout=target["timeout"], info=info,
                        num_ctx=target["num_ctx"],
                    )
                    if retry and not has_cjk(retry):
                        answer = retry
                _note_model(info, (info or {}).get("model", ollama_model), fallback_from=target["requested"])
                return answer
            except Exception as e:
                logger.warning("Ollama generation error: %s. Falling back to transformers/stub...", e)
        else:
            logger.warning(
                "Ollama server not accessible at %s or model '%s' not found.",
                target["base_url"],
                ollama_model,
            )

    # 2. Thử HuggingFace transformers (hỗ trợ LoRA fine-tuning)
    model, tokenizer = local_llm._ensure_llm(
        use_finetuned=use_finetuned,
        config_path=config_path,
    )

    if model is not None and tokenizer is not None:
        if info is not None:
            info["model"] = cfg.get("model", {}).get("llm_name", "transformers")
        return local_llm._generate_with_llm(
            model=model,
            tokenizer=tokenizer,
            messages=messages,
            max_new_tokens=max_new_tokens,
            temperature=temperature,
            top_p=top_p,
        )
    else:
        logger.warning("LLM not available — using extractive stub fallback")
        if info is not None:
            info["model"] = "extractive-stub"
        return _generate_stub(contexts)


def _generate_stub(contexts: List[Dict]) -> str:
    """Fallback thông báo lỗi khi LLM không khả dụng (thay vì in thô chunk văn bản)."""
    return (
        "⚠️ **Không thể kết nối đến mô hình ngôn ngữ (Ollama/LLM).**\n\n"
        "Mô hình đang không thể phản hồi (có thể do dịch vụ Ollama chưa được bật, hoặc máy tính bị đầy bộ nhớ RAM/VRAM khi nạp mô hình 7B).\n\n"
        "**Cách khắc phục:**\n"
        "1. Đảm bảo dịch vụ Ollama đang chạy (`ollama serve` trong terminal).\n"
        "2. Sử dụng mô hình nhẹ hơn `qwen2.5:1.5b` trong `configs/config.yaml` để phù hợp với card đồ họa 4GB."
    )
