"""BM25 Sparse Retriever & Reciprocal Rank Fusion (RRF) cho Hybrid Search.

Module này cung cấp:
- Tokenizer tiếng Việt tối ưu cho từ khóa, từ ghép n-gram và mã quy chế
- BM25Retriever: Lập chỉ mục và truy xuất từ chunks.json bằng thuật toán BM25Okapi
- reciprocal_rank_fusion: Hợp nhất thứ hạng giữa Dense (Vector) và Sparse (BM25)
"""

import json
import logging
import math
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# Cache toàn cục cho BM25 retriever
_GLOBAL_BM25_RETRIEVER = None


def tokenize_vietnamese(text: str, include_bigrams: bool = True) -> List[str]:
    """Tokenizer chuẩn hóa cho tiếng Việt và mã văn bản pháp quy.
    
    Tách từ đơn, giữ lại số hiệu quy chế (VD: 22/QĐ-TDTU, 2793, 2025-2026),
    mã chứng chỉ (TOEIC, IELTS, MOS, B1, B2) và tự động sinh bigram từ ghép
    (học bổng -> học_bổng, rèn luyện -> rèn_luyện).
    """
    if not text:
        return []

    # Lowercase & thay thế ký tự đặc biệt không phải chữ/số/dấu gạch nối
    text_clean = text.lower().strip()
    
    # Tìm tất cả từ/mã hợp lệ (hỗ trợ chữ cái unicode, số, dấu chấm/gạch ngang trong số hiệu)
    tokens = re.findall(r"[a-zà-ỹ0-9]+(?:[-/.][a-zà-ỹ0-9]+)*", text_clean)
    
    if not include_bigrams or len(tokens) < 2:
        return tokens

    # Sinh bigram cho các từ liền kề để nắm bắt từ ghép tiếng Việt
    bigrams = [f"{tokens[i]}_{tokens[i+1]}" for i in range(len(tokens) - 1)]
    return tokens + bigrams


class BM25Retriever:
    """Retriever sử dụng thuật toán BM25Okapi trên tập chunks quy chế."""

    def __init__(self, chunks_path: Optional[str] = None):
        self.chunks_path = chunks_path or "data/processed/chunks.json"
        self.chunks: List[Dict] = []
        self.corpus_tokens: List[List[str]] = []
        self.bm25 = None
        self._init_bm25()

    def _init_bm25(self):
        """Đọc chunks.json và khởi tạo BM25 index."""
        try:
            from rank_bm25 import BM25Okapi
        except ImportError:
            logger.error("rank_bm25 chưa được cài đặt. Chạy: pip install rank-bm25")
            return

        # Xác định đường dẫn file chunks.json
        p = Path(self.chunks_path)
        if not p.exists():
            # Thử tìm theo root project
            root = Path(__file__).resolve().parents[2]
            p = root / self.chunks_path
            if not p.exists():
                logger.warning("Không tìm thấy file chunks tại '%s'. BM25 không khả dụng.", self.chunks_path)
                return

        try:
            with open(p, "r", encoding="utf-8") as f:
                self.chunks = json.load(f)
        except Exception as e:
            logger.error("Lỗi khi đọc file chunks '%s': %s", p, e)
            return

        if not self.chunks:
            logger.warning("Tập chunks rỗng. BM25 không khả dụng.")
            return

        # Chuẩn bị dữ liệu và tokenize toàn bộ văn bản chunks
        self.corpus_tokens = []
        for c in self.chunks:
            # Kết hợp text + thông tin Điều/Khoản/Nguồn để BM25 bắt dính số hiệu
            source = c.get("source", "")
            meta = c.get("metadata", {}) or {}
            article = meta.get("article", "")
            clause = meta.get("clause", "")
            full_text = f"{source} {article} {clause} {c.get('text', '')}"
            self.corpus_tokens.append(tokenize_vietnamese(full_text))

        self.bm25 = BM25Okapi(self.corpus_tokens)
        logger.info("✅ Khởi tạo thành công BM25Retriever với %d chunks", len(self.chunks))

    def retrieve(self, query: str, top_k: int = 10) -> List[Dict]:
        """Truy xuất top-k chunks liên quan nhất theo BM25.
        
        Returns:
            List[dict] với keys: text, metadata, score, chunk_id
        """
        if not self.bm25 or not self.chunks:
            return []

        q_tokens = tokenize_vietnamese(query)
        if not q_tokens:
            return []

        scores = self.bm25.get_scores(q_tokens)
        
        # Lấy top-k indices có điểm cao nhất
        top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]

        results = []
        for idx in top_indices:
            score = float(scores[idx])
            if score <= 0:
                continue

            c = self.chunks[idx]
            meta = dict(c.get("metadata", {}) or {})
            meta["source"] = c.get("source", meta.get("source", "N/A"))
            meta["chunk_id"] = c.get("chunk_id", f"chunk_{idx}")
            if "page" in c:
                meta["page"] = c["page"]

            results.append({
                "text": c.get("text", ""),
                "metadata": meta,
                "score": score,
                "chunk_id": meta["chunk_id"],
            })

        return results


def get_bm25_retriever(chunks_path: Optional[str] = None) -> Optional[BM25Retriever]:
    """Lazy-load singleton instance của BM25Retriever."""
    global _GLOBAL_BM25_RETRIEVER
    if _GLOBAL_BM25_RETRIEVER is None:
        try:
            _GLOBAL_BM25_RETRIEVER = BM25Retriever(chunks_path=chunks_path)
            if not _GLOBAL_BM25_RETRIEVER.bm25:
                _GLOBAL_BM25_RETRIEVER = None
        except Exception as e:
            logger.warning("Không thể khởi tạo BM25Retriever: %s", e)
            _GLOBAL_BM25_RETRIEVER = None
    return _GLOBAL_BM25_RETRIEVER


def reciprocal_rank_fusion(
    dense_results: List[Dict],
    sparse_results: List[Dict],
    top_k: int = 10,
    rrf_k: int = 60,
    w_dense: float = 0.5,
    w_sparse: float = 0.5,
) -> List[Dict]:
    """Hợp nhất thứ hạng kết quả từ Dense (ChromaDB) và Sparse (BM25) bằng thuật toán RRF.
    
    Công thức RRF chuẩn quốc tế:
        RRF_Score(d) = w_dense / (k + rank_dense) + w_sparse / (k + rank_sparse)
        
    Args:
        dense_results: Danh sách kết quả từ ChromaDB (đã sắp xếp theo score giảm dần)
        sparse_results: Danh sách kết quả từ BM25 (đã sắp xếp theo score giảm dần)
        top_k: Số lượng kết quả cuối cùng cần lấy
        rrf_k: Hằng số làm mượt RRF (mặc định 60 theo thông lệ IR chuẩn)
        w_dense: Trọng số Dense
        w_sparse: Trọng số Sparse (BM25)
        
    Returns:
        Danh sách top_k tài liệu đã hợp nhất và chuẩn hóa điểm số
    """
    scores: Dict[str, float] = {}
    doc_map: Dict[str, Dict] = {}

    # Hàm tạo key định danh cho document
    def get_doc_id(doc: Dict) -> str:
        meta = doc.get("metadata", {}) or {}
        chunk_id = doc.get("chunk_id") or meta.get("chunk_id")
        if chunk_id:
            return str(chunk_id)
        # Fallback hash ngắn của text
        txt = doc.get("text", "")
        return str(hash(txt[:100]))

    # 1. Tính điểm từ Dense Ranking
    for rank, doc in enumerate(dense_results, start=1):
        doc_id = get_doc_id(doc)
        doc_map[doc_id] = doc
        scores[doc_id] = scores.get(doc_id, 0.0) + (w_dense / (rrf_k + rank))

    # 2. Tính điểm từ Sparse (BM25) Ranking
    for rank, doc in enumerate(sparse_results, start=1):
        doc_id = get_doc_id(doc)
        if doc_id not in doc_map:
            doc_map[doc_id] = doc
        scores[doc_id] = scores.get(doc_id, 0.0) + (w_sparse / (rrf_k + rank))

    if not scores:
        return []

    # Sắp xếp theo điểm RRF giảm dần
    sorted_doc_ids = sorted(scores.keys(), key=lambda did: scores[did], reverse=True)[:top_k]

    # Điểm RRF tối đa lý thuyết (khi 1 doc đứng rank 1 ở cả dense và sparse)
    max_theoretical_rrf = (w_dense / (rrf_k + 1)) + (w_sparse / (rrf_k + 1))

    fused_results: List[Dict] = []
    for did in sorted_doc_ids:
        raw_score = scores[did]
        # Chuẩn hóa về thang [0, 1] để giao diện UI hiển thị đẹp
        normalized_score = min(round(raw_score / max_theoretical_rrf, 4), 1.0)
        
        item = dict(doc_map[did])
        item["score"] = normalized_score
        fused_results.append(item)

    return fused_results
