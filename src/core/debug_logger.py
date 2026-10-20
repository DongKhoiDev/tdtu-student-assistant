"""Debug Logger: Ghi nhận chi tiết toàn bộ Input và Output của AI để phục vụ debug & audit.

Lưu trữ:
  1. `logs/llm_interactions.jsonl`: Lịch sử tất cả các lượt gọi (mỗi dòng 1 JSON event).
  2. `logs/last_interaction.json`: Chi tiết lượt hỏi đáp gần nhất (pretty-printed JSON).
  3. `logs/last_interaction.md`: Báo cáo Markdown trực quan, dễ đọc ngay lập tức.
"""

import json
import logging
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Thư mục logs tại thư mục gốc dự án
PROJECT_ROOT = Path(__file__).resolve().parents[2]
LOGS_DIR = PROJECT_ROOT / "logs"


def _ensure_logs_dir() -> Path:
    """Tạo thư mục logs nếu chưa tồn tại."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    return LOGS_DIR


def log_interaction(
    question: str,
    ai_input_messages: List[Dict[str, str]],
    ai_output_text: str,
    endpoint: str = "/api/ask",
    config_label: str = "B",
    model_name: str = "qwen2.5:7b",
    use_rag: bool = True,
    use_finetuned: bool = False,
    rule_fact: Optional[Dict[str, Any]] = None,
    contexts: Optional[List[Dict[str, Any]]] = None,
    history: Optional[List[Dict[str, Any]]] = None,
    elapsed_ms: int = 0,
    error: Optional[str] = None,
) -> Dict[str, Any]:
    """Ghi nhận toàn bộ thông tin input, prompt, contexts, và output thực tế vào log file.

    Returns:
        Dict record đầy đủ vừa được ghi.
    """
    logs_dir = _ensure_logs_dir()
    now = datetime.now()
    timestamp_iso = now.isoformat()
    timestamp_str = now.strftime("%Y-%m-%d %H:%M:%S")

    # Bóc tách system prompt và user prompt từ ai_input_messages
    system_prompt = ""
    user_prompt = ""
    for msg in ai_input_messages:
        role = msg.get("role", "")
        if role == "system":
            system_prompt = msg.get("content", "")
        elif role == "user":
            user_prompt = msg.get("content", "")

    # Chuẩn hóa contexts
    formatted_contexts = []
    if contexts:
        for idx, c in enumerate(contexts, 1):
            meta = c.get("metadata", {})
            formatted_contexts.append({
                "index": idx,
                "score": c.get("score"),
                "source": meta.get("source", "N/A"),
                "article": meta.get("article", ""),
                "clause": meta.get("clause", ""),
                "chunk_id": c.get("chunk_id", meta.get("chunk_id", "")),
                "text": c.get("text", ""),
            })

    # Cấu trúc record chi tiết
    record = {
        "timestamp": timestamp_iso,
        "timestamp_display": timestamp_str,
        "endpoint": endpoint,
        "config": {
            "label": config_label,
            "use_rag": use_rag,
            "use_finetuned": use_finetuned,
            "model_name": model_name,
        },
        "user_query": {
            "question": question,
            "history_turns": len(history) if history else 0,
            "history": history or [],
        },
        "rule_engine": {
            "activated": rule_fact is not None,
            "rule_type": rule_fact.get("rule_type") if rule_fact else None,
            "input_params": rule_fact.get("input_params") if rule_fact else None,
            "explanation": rule_fact.get("explanation") if rule_fact else None,
            "reference": rule_fact.get("reference") if rule_fact else None,
            "llm_guard": rule_fact.get("llm_guard") if rule_fact else None,
        },
        "rag_retrieval": {
            "num_contexts": len(formatted_contexts),
            "contexts": formatted_contexts,
        },
        "ai_input": {
            "system_prompt": system_prompt,
            "user_prompt": user_prompt,
            "full_messages": ai_input_messages,
        },
        "ai_output": {
            "raw_answer": ai_output_text,
            "processing_time_ms": elapsed_ms,
            "error": error,
        },
    }

    try:
        # 1. Ghi vào JSONL history
        jsonl_path = logs_dir / "llm_interactions.jsonl"
        with open(jsonl_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

        # 2. Ghi đè vào logs/last_interaction.json (pretty JSON)
        last_json_path = logs_dir / "last_interaction.json"
        with open(last_json_path, "w", encoding="utf-8") as f:
            json.dump(record, f, ensure_ascii=False, indent=2)

        # 3. Ghi đè vào logs/last_interaction.md (Markdown dễ đọc)
        last_md_path = logs_dir / "last_interaction.md"
        _write_markdown_summary(last_md_path, record)

        logger.info(
            "📝 [DEBUG_LOGGER] Đã ghi log tương tác (Config %s, Model: %s, %dms) -> logs/last_interaction.json",
            config_label, model_name, elapsed_ms,
        )

    except Exception as e:
        logger.error("Lỗi khi ghi debug log: %s", e, exc_info=True)

    return record


def _write_markdown_summary(file_path: Path, rec: Dict[str, Any]) -> None:
    """Tạo file markdown trực quan tóm tắt toàn bộ input/output."""
    rule = rec.get("rule_engine", {})
    ai_in = rec.get("ai_input", {})
    ai_out = rec.get("ai_output", {})
    contexts = rec.get("rag_retrieval", {}).get("contexts", [])

    md_lines = [
        f"# 🔍 LLM Interaction Debug Log",
        f"- **Thời gian**: `{rec.get('timestamp_display')}`",
        f"- **Endpoint**: `{rec.get('endpoint')}`",
        f"- **Config**: `Config {rec.get('config', {}).get('label')}` (RAG={rec.get('config', {}).get('use_rag')}, Finetuned={rec.get('config', {}).get('use_finetuned')})",
        f"- **Model thực tế**: `{rec.get('config', {}).get('model_name')}`",
        f"- **Thời gian sinh**: `{ai_out.get('processing_time_ms', 0)} ms`",
        "",
        "---",
        "## 👤 1. Câu hỏi của người dùng (Question)",
        f"> {rec.get('user_query', {}).get('question', '')}",
        "",
    ]

    # Rule Engine
    if rule.get("activated"):
        md_lines.extend([
            "---",
            "## ⚡ 2. Rule Engine Interception (Tính toán xác định)",
            f"- **Rule Type**: `{rule.get('rule_type')}`",
            f"- **Params trích xuất**: `{rule.get('input_params')}`",
            f"- **Nguồn quy chế**: `{rule.get('reference')}`",
            "",
            "**Nội dung fact inject vào context:**",
            "```markdown",
            str(rule.get("explanation", "")),
            "```",
            "",
        ])
    else:
        md_lines.extend([
            "---",
            "## ⚡ 2. Rule Engine",
            "*Không kích hoạt (câu hỏi không chứa số liệu khớp rule tính toán)*",
            "",
        ])

    # Contexts
    md_lines.extend([
        "---",
        f"## 📚 3. Ngữ cảnh truy xuất (RAG Contexts - {len(contexts)} chunks)",
    ])
    for c in contexts:
        md_lines.extend([
            f"### [#{c.get('index')}] Nguồn: {c.get('source')} (Score: {c.get('score')})",
            f"```text",
            c.get("text", "").strip()[:500] + ("..." if len(c.get("text", "")) > 500 else ""),
            "```",
            "",
        ])

    # Full Input to AI
    md_lines.extend([
        "---",
        "## 🤖 4. CHÍNH XÁC NHỮNG GÌ GỬI VÀO AI (AI Input)",
        "### A. System Prompt:",
        "```text",
        ai_in.get("system_prompt", ""),
        "```",
        "",
        "### B. User Prompt (Gồm toàn bộ Ngữ cảnh + Câu hỏi):",
        "```text",
        ai_in.get("user_prompt", ""),
        "```",
        "",
    ])

    # AI Output
    md_lines.extend([
        "---",
        "## 🎯 5. KẾT QUẢ THỰC TẾ AI SINH RA (AI Output)",
        ai_out.get("raw_answer", ""),
        "",
    ])

    if ai_out.get("error"):
        md_lines.extend([
            f"**LỖI**: `{ai_out.get('error')}`",
            "",
        ])

    with open(file_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))


def get_last_interaction() -> Optional[Dict[str, Any]]:
    """Đọc dữ liệu lượt tương tác gần nhất từ file last_interaction.json."""
    last_json_path = LOGS_DIR / "last_interaction.json"
    if not last_json_path.exists():
        return None
    try:
        with open(last_json_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error("Lỗi khi đọc last_interaction.json: %s", e)
        return None


def get_interaction_history(limit: int = 10) -> List[Dict[str, Any]]:
    """Đọc N lượt tương tác gần nhất từ file llm_interactions.jsonl."""
    jsonl_path = LOGS_DIR / "llm_interactions.jsonl"
    if not jsonl_path.exists():
        return []
    records = []
    try:
        with open(jsonl_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        records.append(json.loads(line))
                    except Exception:
                        pass
        return records[-limit:]
    except Exception as e:
        logger.error("Lỗi khi đọc llm_interactions.jsonl: %s", e)
        return []
