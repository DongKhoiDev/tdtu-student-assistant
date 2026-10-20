"""Nạp và cache `configs/academic_rules.yaml` (singleton): ngưỡng, bảng điểm, điều kiện theo quy chế."""

import logging
from pathlib import Path
from typing import Dict, Optional


logger = logging.getLogger(__name__)
logger = logging.getLogger(__name__)

# Cache singleton
_RULES: Optional[Dict] = None

def _load_rules(rules_path: Optional[str] = None) -> Dict:
    """Load academic_rules.yaml (singleton cache)."""
    global _RULES
    if _RULES is not None:
        return _RULES

    if rules_path is None:
        rules_path = str(Path(__file__).resolve().parents[2] / "configs" / "academic_rules.yaml")

    try:
        from src.common.io_utils import load_config
        _RULES = load_config(rules_path) or {}
    except Exception as e:
        logger.warning("Không thể load academic_rules.yaml: %s", e)
        _RULES = {}

    return _RULES
