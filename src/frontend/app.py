"""Giao diện Chat — TDTU Student Assistant.

Streamlit Chat UI kết nối với FastAPI backend.
Hỗ trợ:
- Chat interface với lịch sử hội thoại
- Sidebar: chọn config A/B/C/D, tuỳ chỉnh top_k & temperature
- Hiển thị nguồn trích dẫn expandable
- Câu hỏi mẫu gợi ý
- Đánh giá câu trả lời (👍👎)

Khởi chạy:
    streamlit run src/frontend/app.py
"""

import sys
from pathlib import Path

# Đảm bảo root directory của repository luôn có trong sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

try:
    from src.frontend.utils import (
        SAMPLE_QUESTIONS,
        call_api,
        check_api_health,
        display_config_badge,
        display_sources,
        get_documents,
        send_feedback,
    )
except ModuleNotFoundError:
    from utils import (
        SAMPLE_QUESTIONS,
        call_api,
        check_api_health,
        display_config_badge,
        display_sources,
        get_documents,
        send_feedback,
    )


# ============================================================
# Page Config
# ============================================================

st.set_page_config(
    page_title="TDTU Student Assistant",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# Custom CSS
# ============================================================

st.markdown("""
<style>
    /* Main header */
    .main-header {
        text-align: center;
        padding: 1rem 0;
        margin-bottom: 1rem;
        border-bottom: 2px solid rgba(49, 131, 207, 0.3);
    }
    .main-header h1 {
        color: #1a73e8;
        margin-bottom: 0.25rem;
    }
    .main-header p {
        color: #666;
        font-size: 0.95rem;
    }

    /* Chat messages */
    .stChatMessage {
        border-radius: 12px;
    }

    /* Config badge */
    .config-badge {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 12px;
        font-size: 0.75rem;
        font-weight: 600;
    }

    /* Sidebar styling */
    .sidebar-section {
        background: rgba(49, 131, 207, 0.05);
        border-radius: 8px;
        padding: 0.75rem;
        margin-bottom: 0.75rem;
    }

    /* Processing time */
    .processing-time {
        color: #888;
        font-size: 0.8rem;
        font-style: italic;
    }

    /* Sample questions */
    div.stButton > button {
        text-align: left;
        font-size: 0.85rem;
    }
</style>
""", unsafe_allow_html=True)


# ============================================================
# Session State
# ============================================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_question" not in st.session_state:
    st.session_state.pending_question = None


# ============================================================
# Sidebar
# ============================================================

with st.sidebar:
    st.markdown("## 🎓 TDTU Student Assistant")
    st.caption("Trợ lý giải đáp quy chế sinh viên")

    st.divider()

    # --- Config Selection ---
    st.markdown("### ⚙️ Cấu hình thí nghiệm")

    config_option = st.radio(
        "Chọn config:",
        options=["B: Base + RAG", "A: Base, No RAG", "C: Fine-tuned, No RAG", "D: Fine-tuned + RAG"],
        index=0,
        help="Ma trận 2×2 so sánh hiệu quả RAG và Fine-tuning",
    )

    # Parse config
    config_map = {
        "A: Base, No RAG": (False, False),
        "B: Base + RAG": (True, False),
        "C: Fine-tuned, No RAG": (False, True),
        "D: Fine-tuned + RAG": (True, True),
    }
    use_rag, use_finetuned = config_map[config_option]

    st.divider()

    # --- Parameters ---
    st.markdown("### 🔧 Tham số")

    top_k = st.slider(
        "Top-K (số chunks truy xuất)",
        min_value=1,
        max_value=15,
        value=10,
        disabled=not use_rag,
        help="Số đoạn văn bản liên quan nhất sẽ được truy xuất từ vector store",
    )

    temperature = st.slider(
        "Temperature",
        min_value=0.0,
        max_value=1.5,
        value=0.3,
        step=0.1,
        help="Giá trị thấp = trả lời chính xác hơn, giá trị cao = sáng tạo hơn",
    )

    st.divider()

    # --- System Status ---
    st.markdown("### 📡 Trạng thái hệ thống")
    health = check_api_health()
    if health:
        st.success("🟢 API Server đang chạy")
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Chunks", health.get("total_chunks", 0))
        with col2:
            llm_status = "✅" if health.get("llm_loaded") else "❌"
            st.metric("LLM", llm_status)
    else:
        st.error("🔴 API Server không phản hồi")
        st.caption("Chạy: `uvicorn src.backend.main:app --reload`")

    st.divider()

    # --- Documents ---
    st.markdown("### 📚 Tài liệu đã index")
    docs = get_documents()
    if docs:
        for doc in docs[:10]:
            name = doc.get("name", "N/A")
            chunks = doc.get("chunks", 0)
            # Truncate long names
            display_name = name[:40] + "..." if len(name) > 40 else name
            st.caption(f"• {display_name} ({chunks} chunks)")
        if len(docs) > 10:
            st.caption(f"... và {len(docs) - 10} tài liệu khác")
    else:
        st.caption("Chưa có tài liệu nào")

    st.divider()

    # --- Sample Questions ---
    st.markdown("### ❓ Câu hỏi mẫu")
    for q in SAMPLE_QUESTIONS[:5]:
        if st.button(q, key=f"sample_{hash(q)}", use_container_width=True):
            st.session_state.pending_question = q
            st.rerun()

    st.divider()

    # --- Clear chat ---
    if st.button("🗑️ Xoá lịch sử chat", use_container_width=True, type="secondary"):
        st.session_state.messages = []
        st.rerun()


# ============================================================
# Main Chat Area
# ============================================================

# Header
st.markdown(
    '<div class="main-header">'
    "<h1>🎓 TDTU Student Assistant</h1>"
    "<p>Hệ thống hỏi đáp thông minh về quy chế sinh viên Trường Đại học Tôn Đức Thắng</p>"
    "</div>",
    unsafe_allow_html=True,
)

# Welcome message
if not st.session_state.messages:
    with st.chat_message("assistant", avatar="🤖"):
        st.markdown(
            "Xin chào! 👋 Tôi là **trợ lý TDTU**.\n\n"
            "Tôi có thể giúp bạn giải đáp các câu hỏi về:\n"
            "- 📋 Quy chế công tác sinh viên\n"
            "- 📊 Đánh giá kết quả rèn luyện\n"
            "- 🎓 Quy chế đào tạo, thi cử\n"
            "- 💰 Học phí, học bổng, miễn giảm\n"
            "- 🏠 Nội quy ký túc xá\n"
            "- ... và nhiều nội dung khác\n\n"
            "Hãy đặt câu hỏi hoặc chọn một câu hỏi mẫu ở sidebar! ←"
        )

# Display chat history
for msg in st.session_state.messages:
    avatar = "👤" if msg["role"] == "user" else "🤖"
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["content"])

        # Show sources for assistant messages
        if msg["role"] == "assistant" and msg.get("sources"):
            display_sources(msg["sources"])

        # Show config and processing time
        if msg["role"] == "assistant" and msg.get("config"):
            col1, col2 = st.columns([1, 3])
            with col1:
                display_config_badge(msg["config"])
            with col2:
                if msg.get("processing_time_ms"):
                    st.caption(f"⏱️ {msg['processing_time_ms']}ms")


# ============================================================
# Chat Input
# ============================================================

# Handle pending question from sample buttons
user_input = st.chat_input("Nhập câu hỏi của bạn về quy chế sinh viên TDTU...")

if st.session_state.pending_question:
    user_input = st.session_state.pending_question
    st.session_state.pending_question = None

if user_input:
    # Add user message
    st.session_state.messages.append({"role": "user", "content": user_input})

    with st.chat_message("user", avatar="👤"):
        st.markdown(user_input)

    # Get response from API
    with st.chat_message("assistant", avatar="🤖"):
        with st.spinner("🔍 Đang tìm kiếm và phân tích..."):
            response = call_api(
                question=user_input,
                use_rag=use_rag,
                use_finetuned=use_finetuned,
                top_k=top_k,
                temperature=temperature,
            )

        if response:
            answer = response.get("answer", "Không có câu trả lời.")
            sources = response.get("sources", [])
            config = response.get("config", "?")
            proc_time = response.get("processing_time_ms", 0)

            st.markdown(answer)

            # Show sources
            display_sources(sources)

            # Config + time
            col1, col2 = st.columns([1, 3])
            with col1:
                display_config_badge(config)
            with col2:
                if proc_time:
                    st.caption(f"⏱️ {proc_time}ms")

            # Save to history
            st.session_state.messages.append({
                "role": "assistant",
                "content": answer,
                "sources": sources,
                "config": config,
                "processing_time_ms": proc_time,
            })
        else:
            error_msg = "Xin lỗi, không thể lấy câu trả lời. Vui lòng thử lại."
            st.markdown(error_msg)
            st.session_state.messages.append({
                "role": "assistant",
                "content": error_msg,
            })
