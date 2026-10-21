"""Tiện ích chuẩn hóa văn bản câu trả lời."""

import re

_DISPLAY = re.compile(r"\\\[(.*?)\\\]", re.DOTALL)
_INLINE = re.compile(r"\\\((.*?)\\\)", re.DOTALL)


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
