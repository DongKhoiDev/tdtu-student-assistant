"""Tiện ích chuẩn hóa văn bản câu trả lời."""

import re

_DISPLAY = re.compile(r"\\\[(.*?)\\\]", re.DOTALL)
_INLINE = re.compile(r"\\\((.*?)\\\)", re.DOTALL)
# Nhãn Rule Guard đặt trong ngữ cảnh để dặn model (src/rules/rule_guard.py); model hay chép nguyên văn ra câu trả lời
_MARKER = "[THAM SỐ CHƯA CHẮC CHẮN]"
_MARKER_AS_VALUE = re.compile(re.escape(_MARKER) + r"[ \t]*(?=\n|$)")
_MARKER_PREFIX = re.compile(re.escape(_MARKER) + r"[ \t]*:?[ \t]*")
# Chữ Hán và dấu câu toàn khổ (，。): Qwen2.5 thỉnh thoảng đổi sang tiếng Trung giữa câu
_CJK = re.compile(r"[　-〿一-鿿＀-￯]+")


def normalize_math_delimiters(text: str) -> str:
    """Đổi ký hiệu LaTeX `\\[ ... \\]` và `\\( ... \\)` sang `$$ ... $$` và `$ ... $`.

    Mô hình ngôn ngữ nhỏ hay trộn lẫn các kiểu ký hiệu; bộ hiển thị (remark-math) và bộ chấm điểm chỉ xử lý dạng `$`.
    Frontend có hàm tương đương `formatMathDelimiters` (App.tsx) để áp dụng trên văn bản đang stream.
    """
    if not text:
        return text
    text = _DISPLAY.sub(lambda m: f"\n\n$$\n{m.group(1).strip()}\n$$\n\n", text)
    text = _INLINE.sub(lambda m: f"${m.group(1).strip()}$", text)
    return text


def has_cjk(text: str) -> bool:
    return bool(text and _CJK.search(text))


def clean_answer(text: str) -> str:
    """Bỏ nhãn nội bộ `[THAM SỐ CHƯA CHẮC CHẮN]` (đứng thay giá trị thì đổi thành "chưa rõ") và chữ Trung Quốc lẫn vào."""
    if not text:
        return text
    text = _MARKER_AS_VALUE.sub("chưa rõ", text)
    text = _MARKER_PREFIX.sub("", text)
    if _CJK.search(text):
        text = _CJK.sub(" ", text)
        text = re.sub(r"[ \t]{2,}", " ", text)
        text = re.sub(r" +([,.;:!?])", r"\1", text)
    return text
