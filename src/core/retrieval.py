"""Truy xuất: nạp embedding + ChromaDB (lazy) và `retrieve_context` (hybrid BM25 + dense, rerank)."""

import logging
import os
from pathlib import Path
from typing import Dict, List, Optional

from src.common.io_utils import load_config
from src.core.config import resolve_config_path
from src.core.query import expand_academic_query

logger = logging.getLogger(__name__)

# Cache nạp lười: tránh nạp lại model / vector store ở mỗi câu hỏi
_EMBED_MODEL = None
_COLLECTION = None


def _ensure_retrieval(config_path: str = "configs/config.yaml"):
    """Lazy-load embedding model và ChromaDB collection."""
    global _EMBED_MODEL, _COLLECTION

    cfg_path = resolve_config_path(config_path)
    cfg = load_config(str(cfg_path))

    emb_name = cfg.get("model", {}).get("embedding_name")
    vector_store_dir = cfg.get("data", {}).get("vector_store_dir", "data/vector_store")
    project_root = Path(__file__).resolve().parents[2]
    abs_vector_store_dir = str((project_root / vector_store_dir).resolve())
    collection_name = cfg.get("data", {}).get("collection_name", "tdtu_regulations")

    disable_embed = os.environ.get("TD_DISABLE_EMBEDDING", "0") == "1"

    # Import embedder utilities
    try:
        from src.data_pipeline.embedder import load_embedding_model, load_vector_store
    except Exception as e:
        logger.warning("Could not import embedder utilities: %s", e)
        load_embedding_model = None
        load_vector_store = None

    # Load embedding model
    if _EMBED_MODEL is None and not disable_embed and load_embedding_model is not None:
        try:
            _EMBED_MODEL = load_embedding_model(emb_name)
        except Exception as e:
            logger.warning("Embedding model failed to load (%s): %s", emb_name, e)
            _EMBED_MODEL = None
    elif disable_embed:
        logger.info("TD_DISABLE_EMBEDDING=1 — skipping embedding model")
        _EMBED_MODEL = None

    # Load ChromaDB collection
    if _COLLECTION is None and load_vector_store is not None:
        try:
            _COLLECTION = load_vector_store(
                vector_store_dir=abs_vector_store_dir,
                collection_name=collection_name,
            )
        except Exception as e:
            logger.warning("load_vector_store failed: %s", e)
            _COLLECTION = None

    # Fallback: direct chromadb client
    if _COLLECTION is None:
        try:
            import chromadb
            client = chromadb.PersistentClient(path=abs_vector_store_dir)
            existing = [c.name for c in client.list_collections()]
            if collection_name in existing:
                _COLLECTION = client.get_collection(name=collection_name)
                logger.info(
                    "Loaded collection '%s' via chromadb fallback (%d docs).",
                    collection_name, _COLLECTION.count(),
                )
            else:
                logger.warning(
                    "Collection '%s' not found. Available: %s",
                    collection_name, existing,
                )
        except Exception as e:
            logger.warning("ChromaDB fallback failed: %s", e)

    return _EMBED_MODEL, _COLLECTION


def retrieve_context(
    query: str,
    top_k: Optional[int] = None,
    config_path: str = "configs/config.yaml",
    use_hybrid: Optional[bool] = None,
    use_rerank: Optional[bool] = None,
    reranker_name: Optional[str] = None,
) -> List[Dict]:
    """Truy xuất top-k passages liên quan nhất từ ChromaDB và BM25.

    Fallback & Hybrid:
    1. Hybrid RRF: Dense (bkai-bi-encoder) + Sparse (BM25Okapi)
    2. Fallback thuần Dense nếu không bật Hybrid Search hoặc BM25 lỗi

    Args:
        query: Câu hỏi của người dùng.
        top_k: Số kết quả trả về (mặc định lấy từ config).
        config_path: Đường dẫn config.yaml.
        use_hybrid: Bật/tắt Hybrid search (None: dùng giá trị từ config).
        use_rerank: Bật/tắt Cross-Encoder rerank sau RRF (None: dùng config).
        reranker_name: Ghi đè tên model reranker (None: dùng config).

    Returns:
        List[dict] với keys: text, metadata, score.
    """
    import difflib

    cfg_path = resolve_config_path(config_path)
    config = load_config(str(cfg_path))
    k = top_k or config.get("rag", {}).get("k_retrieval", 4)
    threshold = config.get("rag", {}).get("similarity_threshold", 0.0)
    if use_hybrid is None:
        use_hybrid = config.get("rag", {}).get("hybrid_search", True)
    rrf_k = config.get("rag", {}).get("rrf_k", 60)
    if use_rerank is None:
        use_rerank = config.get("rag", {}).get("rerank", False)
    reranker_name = reranker_name or config.get("rag", {}).get("reranker_name", "BAAI/bge-reranker-v2-m3")
    rerank_candidates = config.get("rag", {}).get("rerank_candidates", 20)
    w_dense = config.get("rag", {}).get("hybrid_weight_dense", 0.5)
    w_sparse = config.get("rag", {}).get("hybrid_weight_sparse", 0.5)

    # Mở rộng từ vựng học vụ để bắt chính xác Điều/Khoản trong quy chế
    search_query = expand_academic_query(query)

    embed_model, collection = _ensure_retrieval(config_path)

    # Số lượng ứng viên lấy trước khi thực hiện hợp nhất RRF
    n_candidates = max(k * 2, 10) if use_hybrid else k
    if use_hybrid and use_rerank:
        n_candidates = max(n_candidates, rerank_candidates)

    docs, metadatas, distances, doc_ids = [], [], [], []

    if collection is not None:
        # Layer 1: Embedding search (Dense)
        if embed_model is not None:
            try:
                q_emb = embed_model.encode([search_query], convert_to_numpy=True).tolist()
                results = collection.query(query_embeddings=q_emb, n_results=n_candidates)
                docs = results.get("documents", [[]])[0]
                metadatas = results.get("metadatas", [[]])[0]
                distances = results.get("distances", [[]])[0]
                doc_ids = results.get("ids", [[]])[0]
            except Exception as e:
                logger.warning("Embedding search failed: %s. Trying text-query.", e)
                embed_model = None  # Fall through to layer 2

        # Layer 2: ChromaDB text-query
        if embed_model is None:
            try:
                results = collection.query(query_texts=[search_query], n_results=n_candidates)
                docs = results.get("documents", [[]])[0]
                metadatas = results.get("metadatas", [[]])[0]
                distances = results.get("distances", [[]])[0]
                doc_ids = results.get("ids", [[]])[0]
            except Exception as e:
                logger.warning("Text-query failed: %s. Falling back to string match.", e)

                # Layer 3: Naive string similarity
                try:
                    all_data = collection.get(include=["documents", "metadatas"]) or {}
                except Exception:
                    try:
                        all_data = collection.get() or {}
                    except Exception as e_get:
                        logger.error("collection.get() failed: %s", e_get)
                        all_data = {}

                all_docs = all_data.get("documents", [])
                all_metas = all_data.get("metadatas", [])
                all_ids = all_data.get("ids", [])

                if all_docs and isinstance(all_docs[0], list):
                    docs_flat = [d for sub in all_docs for d in sub]
                else:
                    docs_flat = list(all_docs)
                if all_metas and isinstance(all_metas[0], list):
                    metas_flat = [m for sub in all_metas for m in sub]
                else:
                    metas_flat = list(all_metas)
                if all_ids and isinstance(all_ids[0], list):
                    ids_flat = [i for sub in all_ids for i in sub]
                else:
                    ids_flat = list(all_ids)

                scores = []
                q_lower = search_query.lower()
                for i, doc_text in enumerate(docs_flat):
                    txt = (doc_text or "").lower()
                    score = difflib.SequenceMatcher(None, q_lower, txt).ratio()
                    cid = ids_flat[i] if i < len(ids_flat) else ""
                    scores.append((score, doc_text, metas_flat[i] if i < len(metas_flat) else {}, cid))

                scores.sort(key=lambda x: x[0], reverse=True)
                top = scores[:n_candidates]

                docs = [t[1] for t in top]
                metadatas = [t[2] for t in top]
                distances = [1.0 - float(t[0]) for t in top]
                doc_ids = [t[3] for t in top]

    # Chuẩn bị danh sách ứng viên Dense
    dense_contexts: List[Dict] = []
    for i, (doc, meta, dist) in enumerate(zip(docs, metadatas, distances)):
        try:
            similarity = 1.0 - float(dist)
        except Exception:
            similarity = float(dist)

        meta_dict = dict(meta or {})
        cid = doc_ids[i] if i < len(doc_ids) else meta_dict.get("chunk_id", "")
        meta_dict["chunk_id"] = cid
        dense_contexts.append({
            "text": doc,
            "metadata": meta_dict,
            "score": round(similarity, 4),
            "chunk_id": cid,
        })

    # ============================================================
    # Hybrid Search: Hợp nhất Dense (ChromaDB) + Sparse (BM25) qua RRF
    # ============================================================
    if use_hybrid:
        try:
            from src.data_pipeline.bm25_retriever import get_bm25_retriever, reciprocal_rank_fusion
            bm25_retriever = get_bm25_retriever()
            if bm25_retriever is not None:
                sparse_contexts = bm25_retriever.retrieve(search_query, top_k=n_candidates)
                fused_contexts = reciprocal_rank_fusion(
                    dense_results=dense_contexts,
                    sparse_results=sparse_contexts,
                    top_k=rerank_candidates if use_rerank else k,
                    rrf_k=rrf_k,
                    w_dense=w_dense,
                    w_sparse=w_sparse,
                )
                if use_rerank:
                    from src.data_pipeline.reranker import rerank as _rerank
                    fused_contexts = _rerank(search_query, fused_contexts, k, reranker_name)
                logger.info(
                    "retrieve_context (Hybrid RRF%s): Hợp nhất %d Dense + %d Sparse -> %d chunks (query: '%s' | expanded: '%s')",
                    " + Rerank" if use_rerank else "",
                    len(dense_contexts), len(sparse_contexts), len(fused_contexts), query, search_query
                )
                return fused_contexts
        except Exception as e_hybrid:
            logger.warning("Hybrid BM25 search gặp sự cố (%s). Tự động dùng Dense search.", e_hybrid)

    # Fallback thuần Dense nếu không bật Hybrid Search hoặc BM25 lỗi
    filtered_dense: List[Dict] = []
    for c in dense_contexts:
        if c["score"] >= threshold:
            filtered_dense.append(c)

    logger.info("retrieve_context (Dense-only): tìm thấy %d chunks cho query", len(filtered_dense[:k]))
    return filtered_dense[:k]


def get_collection():
    """Collection ChromaDB đang nạp (None nếu chưa nạp). Dùng hàm này thay vì import biến `_COLLECTION`."""
    return _COLLECTION


def get_embed_model():
    """Embedding model đang nạp (None nếu chưa nạp hoặc bị tắt bằng TD_DISABLE_EMBEDDING)."""
    return _EMBED_MODEL
