# -*- coding: utf-8 -*-
"""CLI mỏng: phân tích lỗi đánh giá v2 từ kết quả thô. Xem src/evaluation/error_analysis.py."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.evaluation.error_analysis import main  # noqa: E402

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
