# -*- coding: utf-8 -*-
"""CLI mỏng: sinh mọi bảng đánh giá v2 từ kết quả thô. Xem src/evaluation/make_tables.py."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.evaluation.make_tables import main  # noqa: E402

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
