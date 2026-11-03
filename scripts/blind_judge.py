# -*- coding: utf-8 -*-
"""CLI mỏng: xuất gói chấm mù / ghép kết quả chấm. Xem src/evaluation/blind_judge.py."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.evaluation.blind_judge import main  # noqa: E402

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
