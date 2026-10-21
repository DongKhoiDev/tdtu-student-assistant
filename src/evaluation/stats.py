"""Thống kê cho so sánh cấu hình trên bộ test nhỏ: khoảng tin cậy bootstrap, so sánh cặp, McNemar chính xác.

Các cấu hình trả lời CÙNG một bộ câu hỏi nên phải so sánh theo cặp (theo id câu), không so hai tỉ lệ độc lập.
Không phụ thuộc numpy; seed cố định để bảng số lặp lại được.
"""

from __future__ import annotations

import math
import random
from typing import Dict, List, Optional, Sequence, Tuple

N_BOOT = 5000


def _percentile(sorted_vals: Sequence[float], q: float) -> float:
    idx = q * (len(sorted_vals) - 1)
    lo, hi = int(math.floor(idx)), int(math.ceil(idx))
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (idx - lo)


def bootstrap_ci(values: Sequence[float], alpha: float = 0.05, n_boot: int = N_BOOT, seed: int = 0) -> Optional[Tuple[float, float, float]]:
    """(trung bình, cận dưới, cận trên) bằng bootstrap phân vị. None nếu không có dữ liệu."""
    vals = [float(v) for v in values]
    if not vals:
        return None
    rng = random.Random(seed)
    n = len(vals)
    means = sorted(sum(vals[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    return sum(vals) / n, _percentile(means, alpha / 2), _percentile(means, 1 - alpha / 2)


def paired_values(a: Dict[str, float], b: Dict[str, float]) -> Tuple[List[str], List[float], List[float]]:
    ids = sorted(set(a) & set(b))
    return ids, [a[i] for i in ids], [b[i] for i in ids]


def paired_bootstrap_diff(a: Dict[str, float], b: Dict[str, float], alpha: float = 0.05, n_boot: int = N_BOOT, seed: int = 0) -> Optional[Dict]:
    """So sánh cặp b − a trên các câu có kết quả ở cả hai cấu hình.

    Trả về hiệu trung bình, khoảng tin cậy bootstrap và p-value hai phía (tỉ lệ mẫu bootstrap có dấu ngược/bằng 0).
    """
    ids, xa, xb = paired_values(a, b)
    n = len(ids)
    if n == 0:
        return None
    d = [y - x for x, y in zip(xa, xb)]
    rng = random.Random(seed)
    means = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    mean = sum(d) / n
    below = sum(1 for m in means if m <= 0) / n_boot
    above = sum(1 for m in means if m >= 0) / n_boot
    p = min(1.0, 2 * min(below, above))
    return {"n": n, "mean_diff": mean, "ci_low": _percentile(means, alpha / 2), "ci_high": _percentile(means, 1 - alpha / 2), "p_value": p}


def mcnemar_exact(a_correct: Dict[str, bool], b_correct: Dict[str, bool]) -> Optional[Dict]:
    """Kiểm định McNemar chính xác (nhị thức) cho hai cấu hình trên các câu chung.

    b = số câu chỉ A đúng, c = số câu chỉ B đúng; p-value hai phía từ phân phối nhị thức với p = 0,5.
    """
    ids = sorted(set(a_correct) & set(b_correct))
    if not ids:
        return None
    only_a = sum(1 for i in ids if a_correct[i] and not b_correct[i])
    only_b = sum(1 for i in ids if b_correct[i] and not a_correct[i])
    n = only_a + only_b
    if n == 0:
        return {"n": len(ids), "only_a": 0, "only_b": 0, "p_value": 1.0}
    k = min(only_a, only_b)
    p = 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return {"n": len(ids), "only_a": only_a, "only_b": only_b, "p_value": min(1.0, p)}


def fmt_ci(ci: Optional[Tuple[float, float, float]], pct: bool = True) -> str:
    if ci is None:
        return "–"
    m, lo, hi = ci
    return f"{m * 100:.1f}% [{lo * 100:.1f}; {hi * 100:.1f}]" if pct else f"{m:.2f} [{lo:.2f}; {hi:.2f}]"
