"""Utility functions cho Streamlit frontend.

Bao gồm:
- Gọi API backend
- Format hiển thị messages
- Hiển thị nguồn trích dẫn
- Câu hỏi mẫu gợi ý
"""

import httpx
import streamlit as st


# ============================================================
# API Client
# ============================================================

DEFAULT_API_URL = "http://127.0.0.1:8000"


def call_api(
    question: str,
    use_rag: bool = True,
    use_finetuned: bool = False,
    top_k: int = 10,
    temperature: float = 0.3,
    api_url: str = DEFAULT_API_URL,
) -> dict | None:
    """Gọi API backend để lấy câu trả lời.

    Args:
        question: Câu hỏi cần hỏi.
        use_rag: Bật/tắt RAG.
        use_finetuned: Dùng fine-tuned model.
        top_k: Số chunks truy xuất.
        temperature: Nhiệt độ generation.
        api_url: URL của API server.

    Returns:
        Dict response hoặc None nếu lỗi.
    """
    try:
        response = httpx.post(
            f"{api_url}/api/ask",
            json={
                "question": question,
                "use_rag": use_rag,
                "use_finetuned": use_finetuned,
                "top_k": top_k,
                "temperature": temperature,
            },
            timeout=120.0,  # LLM inference có thể mất thời gian
        )
        response.raise_for_status()
        return response.json()
    except httpx.ConnectError:
        st.error(
            "⚠️ Không thể kết nối đến API server. "
            "Hãy chạy: `uvicorn src.backend.main:app --reload`"
        )
        return None
    except httpx.TimeoutException:
        st.error("⏱️ API server phản hồi quá lâu. Thử lại sau.")
        return None
    except Exception as e:
        st.error(f"❌ Lỗi khi gọi API: {e}")
        return None


def send_feedback(
    question: str,
    answer: str,
    rating: int,
    comment: str = "",
    api_url: str = DEFAULT_API_URL,
) -> bool:
    """Gửi feedback đánh giá về API server."""
    try:
        response = httpx.post(
            f"{api_url}/api/feedback",
            json={
                "question": question,
                "answer": answer,
                "rating": rating,
                "comment": comment,
            },
            timeout=10.0,
        )
        return response.status_code == 200
    except Exception:
        return False


def check_api_health(api_url: str = DEFAULT_API_URL) -> dict | None:
    """Kiểm tra trạng thái API server."""
    try:
        response = httpx.get(f"{api_url}/api/health", timeout=5.0)
        response.raise_for_status()
        return response.json()
    except Exception:
        return None


def get_documents(api_url: str = DEFAULT_API_URL) -> list[dict]:
    """Lấy danh sách tài liệu đã index."""
    try:
        response = httpx.get(f"{api_url}/api/documents", timeout=10.0)
        response.raise_for_status()
        return response.json()
    except Exception:
        return []


# ============================================================
# Display Helpers
# ============================================================

def display_sources(sources: list[dict]):
    """Hiển thị nguồn trích dẫn trong expander."""
    if not sources:
        return

    with st.expander(f"📎 Nguồn trích dẫn ({len(sources)} tài liệu)", expanded=False):
        for i, src in enumerate(sources, 1):
            doc = src.get("document", "N/A")
            article = src.get("article", "")
            clause = src.get("clause", "")
            score = src.get("relevance_score", 0)

            # Build citation line
            parts = [f"**{doc}**"]
            if article:
                parts.append(f"📜 {article}")
            if clause:
                parts.append(f"§ {clause}")

            st.markdown(
                f"{i}. {' — '.join(parts)}  \n"
                f"   Độ phù hợp: `{score:.1%}`"
            )


def display_config_badge(config: str):
    """Hiển thị badge config thí nghiệm."""
    config_info = {
        "A": ("🅰️ Base Model, No RAG", "gray"),
        "B": ("🅱️ Base Model + RAG", "blue"),
        "C": ("©️ Fine-tuned, No RAG", "orange"),
        "D": ("🅳 Fine-tuned + RAG (Full)", "green"),
    }
    label, _color = config_info.get(config, (f"Config {config}", "gray"))
    st.caption(label)


# ============================================================
# Sample Questions
# ============================================================

SAMPLE_QUESTIONS = [
    "Sinh viên bị buộc thôi học trong những trường hợp nào?",
    "Điều kiện để được xét cấp học bổng khuyến khích học tập?",
    "Quy định về việc đánh giá kết quả rèn luyện sinh viên?",
    "Sinh viên vi phạm nội quy phòng thi bị xử lý như thế nào?",
    "Quy trình công nhận kết quả học tập và chuyển đổi tín chỉ?",
    "Quy định về hoàn phí và miễn giảm học phí cho sinh viên?",
    "Những điều sinh viên không được làm theo quy chế?",
    "Điều kiện tốt nghiệp đại học tại TDTU?",
]
