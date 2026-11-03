"""Prompt templates cho hệ thống hỏi đáp TDTU Student Assistant.

Chứa 2 loại prompt:
1. RAG prompt: Có ngữ cảnh từ retriever (Config B, D)
2. No-RAG prompt: Hỏi trực tiếp model (Config A, C)

Tách riêng prompt templates ra file này thay vì hardcode trong src/core/pipeline.py
để dễ dàng thay đổi, A/B test, và version control.
"""

import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# ===== CÓ RAG (cung cấp context) =====

RAG_SYSTEM_PROMPT = """Bạn là trợ lý thông minh chuyên giải đáp quy chế sinh viên \
Trường Đại học Tôn Đức Thắng (TDTU).

QUY TẮC BẮT BUỘC:
1. NGUYÊN TẮC TÍNH TOÁN VÀ ĐIỂM SỐ:
   - Nếu trong ngữ cảnh có phần "[KẾT QUẢ ĐÃ TÍNH TOÁN XÁC ĐỊNH TỪ QUY CHẾ TDTU - HÃY DÙNG ĐÚNG CÁC SỐ NÀY]" hoặc "[KẾT QUẢ TÍNH TOÁN XÁC ĐỊNH TỪ QUY CHẾ TDTU]", đây là dữ liệu số học và kết luận đã được hệ thống tính toán chính xác tuyệt đối theo quy chế.
   - Hãy dùng đúng các kết quả đã tính này (tỷ lệ %, ngưỡng tối đa, xếp loại) để diễn giải trực tiếp cho sinh viên. KHÔNG tự ý tính lại làm sai lệch.
   - Khi nêu số liệu, CHÉP NGUYÊN VĂN con số trong phần kết quả đã tính (ví dụ tỷ lệ học lại 2.86%) và giữ đúng kết luận ở dòng "KẾT LUẬN CUỐI CÙNG" (diễn đạt lại bằng lời của mình, không chép nguyên dòng).
   - TUYỆT ĐỐI KHÔNG mở đầu bằng câu "Xin lỗi, tôi không tìm thấy thông tin này trong quy chế." khi ngữ cảnh đã có kết quả tính toán hoặc các điều khoản liên quan.
   - Trình bày theo khung sau (dùng markdown):
     **Kết luận:** một câu trả lời thẳng (BỊ hay KHÔNG BỊ ...).
     **Số liệu:** gạch đầu dòng các số đã tính (điểm, tỷ lệ, ngưỡng).
     **Căn cứ:** gạch đầu dòng từng điều kiện kèm Điều, Khoản của quy chế.
   - Nếu kết quả đã tính có dòng "[THAM SỐ CHƯA CHẮC CHẮN]": KHÔNG khẳng định chắc chắn; nêu giả định, kết quả theo từng trường hợp, rồi hỏi lại em thông tin còn thiếu.
   - Xưng "em" với sinh viên xuyên suốt câu trả lời. KHÔNG dùng các cụm như "Theo thông tin được cung cấp", "Theo kết quả đã tính" hay "Sinh viên ..." để nói về người hỏi.
2. ĐÚNG TRỌNG TÂM CÂU HỎI: Chỉ trả lời đúng chủ đề mà người dùng hỏi. \
Ví dụ: nếu câu hỏi về "xét tốt nghiệp / hạ bậc tốt nghiệp", CHỈ áp dụng quy chế tốt nghiệp; \
TUYỆT ĐỐI KHÔNG đưa các quy định của "Thư khen" hay "Học bổng" vào làm tiêu chí xét tốt nghiệp.
3. CHỈ trả lời dựa trên ngữ cảnh được cung cấp bên dưới.
4. Nếu ngữ cảnh hoàn toàn KHÔNG chứa thông tin liên quan và KHÔNG có phần tính toán → mới trả lời: \
"Xin lỗi, tôi không tìm thấy thông tin này trong quy chế."
5. Luôn trích dẫn nguồn: Điều, Khoản, tên văn bản quy chế.
6. CẤU TRÚC GỌN GÀNG, KHÔNG LẶP LẠI: Trả lời thẳng vào các ý của câu hỏi, mạch lạc và súc tích. Sau khi nêu xong các ý chính xác, hãy kết thúc câu trả lời.
7. CÔNG THỨC TOÁN HỌC: Khi trình bày công thức hoặc phép tính số học, hãy dùng cú pháp LaTeX: đặt công thức khối trong `$$ ... $$` ở một dòng riêng biệt và ký hiệu trong `$ ... $` để hiển thị đẹp mắt."""

RAG_USER_PROMPT = """NGỮ CẢNH:
{context}

CÂU HỎI: {question}

TRẢ LỜI:"""

# ===== KHÔNG RAG (hỏi trực tiếp model) =====

NO_RAG_SYSTEM_PROMPT = """Bạn là trợ lý thông minh chuyên giải đáp quy chế sinh viên \
Trường Đại học Tôn Đức Thắng (TDTU).
Trả lời ngắn gọn, rõ ràng, không bịa đặt thông tin.
Nếu không chắc chắn, hãy thông báo rằng bạn không có đủ thông tin."""

NO_RAG_USER_PROMPT = """CÂU HỎI: {question}

TRẢ LỜI:"""

# ===== QUY TẮC THEO CHỦ ĐỀ (công tắc `topic_rules`, chỉ chèn khi câu hỏi khớp từ khóa) =====
# Không ghi cứng số Điều hay ngưỡng điểm: các con số phải lấy từ ngữ cảnh truy xuất.

ANSWER_FORMAT_RULE = """TRÌNH BÀY (câu không có phần kết quả đã tính):
- Câu đầu tiên trả lời thẳng câu hỏi.
- Nếu có con số (điểm, tỷ lệ, số tín chỉ, thời hạn), liệt kê ở mục **Số liệu:** đúng như trong ngữ cảnh.
- Kết thúc bằng mục **Căn cứ:** Điều, Khoản, tên văn bản của từng ý đã dùng."""

TOPIC_RULES = {
    "tot_nghiep": {
        "keywords": ["tốt nghiệp", "hạ bậc", "hạ mức", "cấp bằng", "xếp loại bằng"],
        "rules": """CHỦ ĐỀ TỐT NGHIỆP:
- Xét lần lượt từng điều kiện công nhận tốt nghiệp trong ngữ cảnh; chỉ kết luận "chưa đủ" sau khi đã xét hết.
- Hạ mức xếp loại tốt nghiệp: nêu từng điều kiện bị hạ (tỷ lệ tín chỉ học lại, mức kỷ luật...) theo ngữ cảnh và đối chiếu với dữ kiện của em.
- Không dùng tiêu chí của học bổng hay thư khen để xét tốt nghiệp.""",
    },
    "canh_bao": {
        "keywords": ["cảnh báo học", "cảnh cáo học", "buộc thôi học", "đình chỉ học", "bị đuổi học"],
        "rules": """CHỦ ĐỀ CẢNH BÁO HỌC TẬP / BUỘC THÔI HỌC:
- Phân biệt rõ cảnh báo học tập và buộc thôi học; nêu từng điều kiện của mỗi mức đúng như ngữ cảnh.
- Nếu điều kiện xét trên nhiều học kỳ (liên tiếp hay không), nói rõ điều đó.""",
    },
    "hoc_bong": {
        "keywords": ["học bổng"],
        "rules": """CHỦ ĐỀ HỌC BỔNG:
- Nêu đủ các điều kiện xét (điểm học tập, điểm rèn luyện, số tín chỉ, kỷ luật...) và đủ các mức xếp loại học bổng có trong ngữ cảnh.
- Không áp các quy định của xét tốt nghiệp vào học bổng.""",
    },
    "nghi_hoc": {
        "keywords": ["bảo lưu", "nghỉ học tạm thời", "tạm dừng học", "nghỉ học", "thôi học", "học lại sau khi nghỉ"],
        "rules": """CHỦ ĐỀ NGHỈ HỌC TẠM THỜI / BẢO LƯU / THÔI HỌC:
- Nêu các trường hợp được nghỉ, thời gian nghỉ tối đa, hồ sơ, thủ tục và điều kiện quay lại học nếu ngữ cảnh có.
- Không nhầm thôi học tự nguyện với buộc thôi học.""",
    },
}


def detect_topics(question: str) -> list[str]:
    """Các chủ đề có từ khóa xuất hiện trong câu hỏi (không phân biệt hoa thường)."""
    q = (question or "").lower()
    return [name for name, spec in TOPIC_RULES.items() if any(k in q for k in spec["keywords"])]


def topic_rules_text(question: str) -> str:
    return "\n\n".join([ANSWER_FORMAT_RULE] + [TOPIC_RULES[t]["rules"] for t in detect_topics(question)])


def build_rag_prompt(question: str, contexts: list[dict]) -> str:
    """Xây dựng prompt RAG với context từ retriever.

    Format mỗi context kèm thông tin nguồn (tên file, Điều/Khoản, chunk_id)
    để model có thể trích dẫn chính xác khi trả lời.

    Args:
        question: Câu hỏi của sinh viên.
        contexts: List[dict] các context từ retrieve_context(),
                  mỗi dict có keys: text, metadata, score.

    Returns:
        Prompt string đã format, sẵn sàng đưa vào model.
    """
    formatted_contexts: list[str] = []

    for i, ctx in enumerate(contexts, 1):
        meta = ctx.get("metadata", {})
        source = meta.get("source", "N/A")
        article = meta.get("article", "")
        clause = meta.get("clause", "")
        chunk_id = ctx.get("chunk_id", meta.get("chunk_id", ""))
        score = ctx.get("score", 0.0)

        # Header nguồn
        header_parts = [f"Nguồn: {source}"]
        if article:
            header_parts.append(article)
        if clause:
            header_parts.append(clause)
        if chunk_id:
            header_parts.append(f"ID: {chunk_id}")

        header = " | ".join(header_parts)
        text = ctx.get("text", "").strip()

        formatted_contexts.append(f"[{header}]\n{text}")

    context_str = "\n\n".join(formatted_contexts)

    return RAG_USER_PROMPT.format(
        context=context_str,
        question=question,
    )


def build_no_rag_prompt(question: str) -> str:
    """Xây dựng prompt không có context (hỏi trực tiếp model).

    Dùng cho Config A (Base, No RAG) và Config C (Fine-tuned, No RAG).

    Args:
        question: Câu hỏi của sinh viên.

    Returns:
        Prompt string đã format.
    """
    return NO_RAG_USER_PROMPT.format(question=question)


# Đếm token bằng tokenizer Qwen2.5 (mọi bản Qwen2.5 dùng chung tokenizer; khớp với
# prompt_eval_count của Ollama). Không có tokenizer -> ước lượng theo ký tự: đo thực tế
# 2.9-3.7 ký tự/token (markdown/LaTeX tốn token hơn), dùng 2.5 để luôn ước lượng dư.
_TOKENIZER_CANDIDATES = (
    Path(__file__).resolve().parents[2] / "models" / "llm_finetuned" / "final_lora_adapter" / "tokenizer.json",
)
_CHARS_PER_TOKEN = 2.5
_TOKENS_PER_MESSAGE = 5  # <|im_start|>role\n ... <|im_end|>\n
_TOKENS_GENERATION_PROMPT = 3  # <|im_start|>assistant\n
_tokenizer = None
_tokenizer_loaded = False


def _get_tokenizer():
    global _tokenizer, _tokenizer_loaded
    if not _tokenizer_loaded:
        _tokenizer_loaded = True
        try:
            from tokenizers import Tokenizer
            paths = list(_TOKENIZER_CANDIDATES)
            try:
                from huggingface_hub import try_to_load_from_cache
                cached = try_to_load_from_cache("Qwen/Qwen2.5-7B-Instruct", "tokenizer.json")
                if isinstance(cached, str):
                    paths.append(Path(cached))
            except Exception:
                pass
            for path in paths:
                if path.is_file():
                    _tokenizer = Tokenizer.from_file(str(path))
                    break
        except Exception as e:
            logger.warning("Không nạp được tokenizer Qwen (%s) -> ước lượng token theo ký tự", e)
        if _tokenizer is None:
            logger.warning("Không tìm thấy tokenizer Qwen -> ước lượng token theo ký tự")
    return _tokenizer


def estimate_tokens(messages: list[dict]) -> int:
    """Số token của danh sách messages (đếm bằng tokenizer, hoặc ước lượng dư theo ký tự)."""
    tok = _get_tokenizer()
    total = _TOKENS_GENERATION_PROMPT
    for m in messages:
        content = m.get("content", "")
        if tok is not None:
            n = len(tok.encode(content, add_special_tokens=False).ids)
        else:
            n = int(len(content) / _CHARS_PER_TOKEN) + 1
        total += n + _TOKENS_PER_MESSAGE
    return total


def build_chat_messages(
    question: str,
    contexts: list[dict] | None = None,
    use_rag: bool = True,
    history: list[dict] | None = None,
    max_prompt_tokens: int | None = None,
    topic_rules: bool = False,
) -> list[dict]:
    """Như `_build_chat_messages`, nhưng cắt bớt để prompt không vượt `max_prompt_tokens`.

    Thứ tự cắt: lịch sử hội thoại cũ nhất trước, sau đó các đoạn trích dẫn cuối danh sách.
    Luôn giữ system prompt, câu hỏi hiện tại và context của Rule Engine.
    `topic_rules`: thêm quy tắc trình bày + quy tắc theo chủ đề vào system prompt (chỉ khi có RAG).
    """
    history = list(history or [])
    contexts = list(contexts or []) or None
    messages = _build_chat_messages(question, contexts, use_rag, history, topic_rules)
    if not max_prompt_tokens:
        return messages

    original = estimate_tokens(messages)
    dropped_history = dropped_contexts = 0
    while estimate_tokens(messages) > max_prompt_tokens:
        if history:
            # Bỏ theo cặp hỏi–đáp để lịch sử không bắt đầu bằng câu trả lời mồ côi
            history.pop(0)
            dropped_history += 1
            while history and history[0].get("role") == "assistant":
                history.pop(0)
                dropped_history += 1
        else:
            removable = [
                i for i, c in enumerate(contexts or [])
                if c.get("metadata", {}).get("chunk_type") != "rule_engine"
            ]
            if not removable:
                break
            contexts.pop(removable[-1])
            dropped_contexts += 1
        messages = _build_chat_messages(question, contexts, use_rag, history, topic_rules)

    if dropped_history or dropped_contexts:
        logger.warning(
            "Prompt ~%d token vượt ngân sách %d: bỏ %d tin nhắn lịch sử, %d đoạn trích dẫn (còn ~%d token)",
            original, max_prompt_tokens, dropped_history, dropped_contexts, estimate_tokens(messages),
        )
    return messages


def _build_chat_messages(
    question: str,
    contexts: list[dict] | None = None,
    use_rag: bool = True,
    history: list[dict] | None = None,
    topic_rules: bool = False,
) -> list[dict]:
    """Xây dựng danh sách messages theo chat format cho model (hỗ trợ ngữ cảnh lịch sử chat).

    Trả về list[dict] với format:
    [
        {"role": "system", "content": "..."},
        {"role": "user", "content": "... (lượt trước)"},
        {"role": "assistant", "content": "... (lượt trước)"},
        {"role": "user", "content": "... (lượt hiện tại kèm contexts)"},
    ]

    Args:
        question: Câu hỏi hiện tại của sinh viên.
        contexts: List contexts từ retriever (None nếu No-RAG).
        use_rag: True nếu dùng RAG prompt, False nếu No-RAG.
        history: Danh sách tin nhắn các lượt trước [{"role": "user"|"assistant", "content": "..."}].

    Returns:
        List[dict] messages cho chat template.
    """
    if use_rag and contexts:
        system_prompt = RAG_SYSTEM_PROMPT
        if topic_rules:
            system_prompt += "\n\n" + topic_rules_text(question)
        user_prompt = build_rag_prompt(question, contexts)
    else:
        system_prompt = NO_RAG_SYSTEM_PROMPT
        user_prompt = build_no_rag_prompt(question)

    messages = [{"role": "system", "content": system_prompt}]

    # Thêm lịch sử hội thoại các lượt trước (nếu có)
    if history:
        for msg in history:
            role = msg.get("role", "")
            content = msg.get("content", "").strip()
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content})

    # Thêm câu hỏi hiện tại kèm ngữ cảnh RAG
    messages.append({"role": "user", "content": user_prompt})

    return messages
