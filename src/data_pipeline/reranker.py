"""Cross-Encoder Reranker: chấm điểm lại các ứng viên sau bước Hybrid RRF.

Lazy-load model, nếu lỗi (thiếu thư viện/model) thì trả về danh sách gốc để
pipeline tự động quay về hành vi RRF cũ.
"""

import logging
from typing import Dict, List

logger = logging.getLogger(__name__)

_RERANKERS: Dict[str, object] = {}


def get_reranker(model_name: str):
    """Trả về CrossEncoder (cache theo tên model), None nếu không nạp được."""
    if model_name in _RERANKERS:
        return _RERANKERS[model_name]
    try:
        from sentence_transformers import CrossEncoder
        _RERANKERS[model_name] = CrossEncoder(model_name, max_length=512)
        logger.info("Đã nạp reranker: %s", model_name)
    except Exception as e:
        logger.warning("Không nạp được reranker %s: %s", model_name, e)
        _RERANKERS[model_name] = None
    return _RERANKERS[model_name]


def rerank(query: str, contexts: List[Dict], top_k: int, model_name: str) -> List[Dict]:
    """Sắp xếp lại contexts theo điểm cross-encoder, giữ top_k.

    Điểm gốc được lưu ở `rrf_score`, `score` được thay bằng điểm rerank.
    """
    if not contexts:
        return contexts
    model = get_reranker(model_name)
    if model is None:
        return contexts[:top_k]
    try:
        pairs = [(query, c.get("text", "")) for c in contexts]
        scores = model.predict(pairs)
        ranked = []
        for c, s in zip(contexts, scores):
            item = dict(c)
            item["rrf_score"] = c.get("score")
            item["score"] = round(float(s), 4)
            ranked.append(item)
        ranked.sort(key=lambda x: x["score"], reverse=True)
        return ranked[:top_k]
    except Exception as e:
        logger.warning("Rerank lỗi (%s), dùng thứ tự RRF.", e)
        return contexts[:top_k]
