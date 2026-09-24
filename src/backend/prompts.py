"""Prompt templates cho hệ thống hỏi đáp TDTU Student Assistant.

Chứa 2 loại prompt:
1. RAG prompt: Có ngữ cảnh từ retriever (Config B, D)
2. No-RAG prompt: Hỏi trực tiếp model (Config A, C)

Tách riêng prompt templates ra file này thay vì hardcode trong rag_core.py
để dễ dàng thay đổi, A/B test, và version control.
"""

# ===== CÓ RAG (cung cấp context) =====

RAG_SYSTEM_PROMPT = """Bạn là trợ lý thông minh chuyên giải đáp quy chế sinh viên \
Trường Đại học Tôn Đức Thắng (TDTU).

QUY TẮC BẮT BUỘC:
1. CHỈ trả lời dựa trên ngữ cảnh được cung cấp bên dưới.
2. Nếu ngữ cảnh KHÔNG chứa thông tin liên quan → trả lời: \
"Xin lỗi, tôi không tìm thấy thông tin này trong quy chế."
3. Luôn trích dẫn nguồn: Điều, Khoản, tên văn bản quy chế.
4. Trả lời bằng tiếng Việt, rõ ràng, dễ hiểu.
5. KHÔNG bịa thông tin không có trong ngữ cảnh."""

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


def build_chat_messages(
    question: str,
    contexts: list[dict] | None = None,
    use_rag: bool = True,
    history: list[dict] | None = None,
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
