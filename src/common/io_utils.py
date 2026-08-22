"""Utility functions cho đọc/ghi dữ liệu.

Bao gồm:
- Đọc/ghi file JSONL (dùng cho train/valid/test data)
- Load chunks với auto-deduplication
- Load config YAML
"""

import json
from pathlib import Path

import yaml

from src.common.text_utils import normalize_space, stable_text_hash


def read_jsonl(path: str) -> list[dict]:
    """Đọc file JSONL → list[dict].

    Mỗi dòng trong file là một JSON object. Dòng trống sẽ bị bỏ qua.

    Args:
        path: Đường dẫn tới file JSONL.

    Returns:
        List các dict, mỗi dict là một record.
    """
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path: str, rows: list[dict]) -> None:
    """Ghi list[dict] → file JSONL.

    Tự động tạo thư mục cha nếu chưa tồn tại.

    Args:
        path: Đường dẫn tới file JSONL cần ghi.
        rows: List các dict cần ghi.
    """
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def load_chunks(
    path: str,
    deduplicate: bool = True,
    min_length: int = 80,
) -> list[dict]:
    """Load chunks từ JSON file, tùy chọn dedup và filter ngắn.

    Args:
        path: Đường dẫn tới file chunks.json.
        deduplicate: Nếu True, loại bỏ các chunk trùng nội dung (dựa trên hash).
        min_length: Bỏ qua chunk có text ngắn hơn số ký tự này.

    Returns:
        List các chunk dict đã được xử lý.
    """
    chunks = json.loads(Path(path).read_text(encoding="utf-8"))

    if not deduplicate:
        return chunks

    seen: set[str] = set()
    result: list[dict] = []

    for chunk in chunks:
        text = normalize_space(str(chunk.get("text", "")))
        if len(text) < min_length:
            continue

        key = stable_text_hash(text)
        if key in seen:
            continue

        seen.add(key)
        result.append({**chunk, "text": text})

    return result


def load_config(config_path: str = "configs/config.yaml") -> dict:
    """Load file cấu hình YAML.

    Args:
        config_path: Đường dẫn tới file config.yaml.

    Returns:
        Dict chứa cấu hình hệ thống.
    """
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)
