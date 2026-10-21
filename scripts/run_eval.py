# -*- coding: utf-8 -*-
"""CLI mỏng: chạy bộ test_v2 qua các cấu hình A/B/C/D. Xem src/evaluation/run_eval.py."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.evaluation.run_eval import main  # noqa: E402

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
