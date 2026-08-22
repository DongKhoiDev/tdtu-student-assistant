"""Utility functions cho xử lý văn bản tiếng Việt.

Bao gồm:
- Chuẩn hóa Unicode NFC
- Gộp khoảng trắng dư thừa
- Hash ổn định cho deduplication
"""

import hashlib
import re
import sys
import unicodedata


# === Windows Encoding Fix ===
# Đảm bảo stdout hỗ trợ UTF-8 (quan trọng cho tiếng Việt trên Windows)
if hasattr(sys.stdout, "reconfigure") and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")


def normalize_space(text: str) -> str:
    """Chuẩn hóa Unicode NFC và gộp khoảng trắng dư thừa.

    - NFC normalization: đảm bảo các ký tự tiếng Việt có dấu được
      biểu diễn nhất quán (precomposed form).
    - Gộp nhiều space/tab liên tiếp thành 1 space.
    - Gộp 3+ dòng trống liên tiếp thành 2 dòng trống.

    Args:
        text: Chuỗi văn bản cần chuẩn hóa.

    Returns:
        Chuỗi đã chuẩn hóa, đã strip đầu/cuối.
    """
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def stable_text_hash(text: str) -> str:
    """Tạo hash SHA-1 ổn định từ text đã normalize, dùng cho deduplication.

    Text được lowercase và gộp tất cả whitespace thành 1 space trước khi hash,
    để đảm bảo 2 đoạn text cùng nội dung nhưng khác formatting vẫn cho cùng hash.

    Args:
        text: Chuỗi văn bản cần hash.

    Returns:
        Chuỗi hexadecimal SHA-1 (40 ký tự).
    """
    normalized = re.sub(r"\s+", " ", normalize_space(text).lower())
    return hashlib.sha1(normalized.encode("utf-8")).hexdigest()


def clean_pdf_text(text: str) -> str:
    """Làm sạch text trích xuất từ PDF.

    Xử lý các vấn đề thường gặp khi extract text từ PDF tiếng Việt:
    - Ký tự null, control characters
    - Hyphenation (từ bị ngắt dòng): "sinh vi-\\nên" → "sinh viên"
    - Header/footer lặp lại (số trang, tên trường...)
    - Khoảng trắng dư thừa

    Args:
        text: Raw text từ PDF reader.

    Returns:
        Text đã làm sạch.
    """
    # Bỏ ký tự null và control characters (trừ newline, tab)
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)

    # Xử lý từ bị ngắt dòng (hyphenation): "sinh vi-\nên" → "sinh viên"
    text = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", text)

    # Bỏ header/footer dạng số trang đứng một mình trên dòng
    text = re.sub(r"^\s*\d{1,3}\s*$", "", text, flags=re.MULTILINE)

    # Chuẩn hóa khoảng trắng
    text = normalize_space(text)

    return text
