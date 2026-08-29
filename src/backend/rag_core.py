"""RAG core: retrieval from ChromaDB + simple generation wrapper.

This module provides two main functions used by the API and notebooks:
- `retrieve_context(query, top_k)` -> list[dict]: returns passages + metadata + score
- `generate_answer(question, contexts)` -> dict: returns {'answer', 'sources'}

Note: `generate_answer` contains a lightweight, deterministic fallback generator
that extracts short text snippets from top contexts. Replace the `call_llm`
section with a real model call (transformers/unsloth/Qwen client) when available.
"""

from typing import List, Dict, Optional
import logging

from src.common.io_utils import load_config
from pathlib import Path
import os
import difflib
import os

logger = logging.getLogger(__name__)

# Global cached instances to avoid reloading on each request
_EMBED_MODEL = None
_COLLECTION = None


def _ensure_models(config_path: str = "configs/config.yaml"):
    global _EMBED_MODEL, _COLLECTION
    # Resolve config_path: allow relative paths by resolving against project root
    cfg_path = Path(config_path)
    if not cfg_path.exists():
        project_root = Path(__file__).resolve().parents[2]
        alt = (project_root / config_path).resolve()
        if alt.exists():
            cfg_path = alt
    cfg = load_config(str(cfg_path))
    emb_name = cfg.get("model", {}).get("embedding_name")
    vector_store_dir = cfg.get("data", {}).get("vector_store_dir", "data/vector_store")
    # Resolve vector_store_dir against project root to avoid CWD issues in notebooks
    project_root = Path(__file__).resolve().parents[2]
    abs_vector_store_dir = str((project_root / vector_store_dir).resolve())
    collection_name = cfg.get("data", {}).get("collection_name", "tdtu_regulations")
    # Allow forcing embedding-disabled mode via environment variable for fast notebook/dev runs
    disable_embed = os.environ.get("TD_DISABLE_EMBEDDING", "0") == "1"
    # Lazy-import heavy embedder functions to avoid import-time failures in notebooks
    try:
        from src.data_pipeline.embedder import load_embedding_model, load_vector_store
    except Exception as e:
        # If import fails, log and proceed; specific errors will surface when functions are used
        logger.warning("Could not import embedder utilities: %s", e)
        load_embedding_model = None
        load_vector_store = None

    if _EMBED_MODEL is None and not disable_embed and load_embedding_model is not None:
        try:
            _EMBED_MODEL = load_embedding_model(emb_name)
        except Exception as e:
            logger.warning(
                "Embedding model failed to load (%s). Falling back to collection text-query. %s",
                emb_name,
                e,
            )
            _EMBED_MODEL = None
    elif disable_embed:
        logger.info("TD_DISABLE_EMBEDDING=1 detected — skipping embedding model load and using text-query fallback")
        _EMBED_MODEL = None
    if _COLLECTION is None and load_vector_store is not None:
        try:
            _COLLECTION = load_vector_store(vector_store_dir=abs_vector_store_dir, collection_name=collection_name)
        except Exception as e:
            logger.warning("load_vector_store raised %s; will try chromadb fallback. %s", type(e).__name__, e)
            _COLLECTION = None
    # Fallback: if embedder utilities couldn't be imported, try creating a Chroma client directly
    if _COLLECTION is None:
        try:
            import chromadb

            client = chromadb.PersistentClient(path=abs_vector_store_dir)
            existing = [c.name for c in client.list_collections()]
            if collection_name in existing:
                _COLLECTION = client.get_collection(name=collection_name)
                logger.info("Loaded collection '%s' via chromadb fallback (%d docs).", collection_name, _COLLECTION.count())
            else:
                logger.warning("Collection '%s' not found in '%s' (chromadb fallback). Available: %s", collection_name, abs_vector_store_dir, existing)
        except Exception as e:
            logger.warning("Could not initialize chromadb client fallback: %s", e)

    return _EMBED_MODEL, _COLLECTION


def retrieve_context(query: str, top_k: Optional[int] = None, config_path: str = "configs/config.yaml") -> List[Dict]:
    """Return list of contexts with metadata and similarity score.

    Each context dict contains: { 'text', 'metadata', 'score' }
    """
    # Resolve config_path relative to project root if needed (notebook CWD may differ)
    cfg_path = Path(config_path)
    if not cfg_path.exists():
        project_root = Path(__file__).resolve().parents[2]
        alt = (project_root / config_path).resolve()
        if alt.exists():
            cfg_path = alt
    config = load_config(str(cfg_path))
    k = top_k or config.get("rag", {}).get("k_retrieval", 4)
    threshold = config.get("rag", {}).get("similarity_threshold", 0.0)

    embed_model, collection = _ensure_models(config_path)

    # If embedding model is available, encode; otherwise try Chroma's text-query fallback
    if embed_model is not None:
        q_emb = embed_model.encode([query], convert_to_numpy=True).tolist()
        results = collection.query(query_embeddings=q_emb, n_results=k)
        docs = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]
    else:
        # Try Chroma's internal text->embedding path (may fail if collection embedding dim differs)
        try:
            results = collection.query(query_texts=[query], n_results=k)
            docs = results.get("documents", [[]])[0]
            metadatas = results.get("metadatas", [[]])[0]
            distances = results.get("distances", [[]])[0]
        except Exception as e:
            logger.warning("Chroma text-query failed (%s). Falling back to naive in-memory text search.", e)
            # Naive fallback: fetch all documents and compute a simple similarity score using difflib
            try:
                # Request only the fields Chroma accepts for get(); some chroma builds
                # reject unknown include keys like 'ids' so prefer the minimal set.
                all_data = collection.get(include=["documents", "metadatas"]) or {}
            except Exception:
                # If the filtered get() fails (various chroma versions), try an unfiltered get()
                try:
                    all_data = collection.get() or {}
                except Exception as e_get:
                    logger.error("collection.get() failed during fallback: %s", e_get)
                    raise
            all_docs = all_data.get("documents", [])
            all_metas = all_data.get("metadatas", [])
            # Normalize shapes: flatten if nested lists
            if all_docs and isinstance(all_docs[0], list):
                docs_flat = [d for sub in all_docs for d in sub]
            else:
                docs_flat = list(all_docs)
            if all_metas and isinstance(all_metas[0], list):
                metas_flat = [m for sub in all_metas for m in sub]
            else:
                metas_flat = list(all_metas)

            scores = []
            q_lower = query.lower()
            for i, doc_text in enumerate(docs_flat):
                txt = (doc_text or "").lower()
                score = difflib.SequenceMatcher(None, q_lower, txt).ratio()
                scores.append((score, doc_text, metas_flat[i] if i < len(metas_flat) else {}))

            # Sort by score desc and take top-k
            scores.sort(key=lambda x: x[0], reverse=True)
            top = scores[:k]

            docs = [t[1] for t in top]
            metadatas = [t[2] for t in top]
            # Use 1.0 - score as a pseudo-distance to keep downstream code compatible
            distances = [1.0 - float(t[0]) for t in top]
        except Exception as e2:
            logger.error("Fallback in-memory search failed: %s", e2)
            return []

    contexts: List[Dict] = []
    for doc, meta, dist in zip(docs, metadatas, distances):
        # Convert distance to similarity where possible (Chroma often returns distance)
        try:
            similarity = 1.0 - float(dist)
        except Exception:
            similarity = float(dist)

        if similarity < threshold:
            continue

        contexts.append({
            "text": doc,
            "metadata": meta,
            "score": similarity,
        })

    logger.info(f"retrieve_context: found {len(contexts)} passages for query")
    return contexts


def _build_prompt(question: str, contexts: List[Dict], max_chars: int = 3000) -> str:
    header = "Bạn là trợ lý trả lời dựa trên các đoạn văn sau. Trả lời ngắn gọn, dẫn nguồn (tên file/Điều) khi cần.\n\n"
    parts = [header]
    total = 0
    for i, c in enumerate(contexts, 1):
        snippet = c["text"].strip().replace("\n", " ")
        block = f"[Nguồn {i}] {c.get('metadata',{}).get('source','')}; {c.get('metadata',{}).get('article','')}\n{snippet}\n\n"
        if total + len(block) > max_chars:
            break
        parts.append(block)
        total += len(block)
    parts.append(f"Câu hỏi: {question}\nTrả lời:")
    return "\n".join(parts)


def generate_answer(question: str, contexts: List[Dict], config_path: str = "configs/config.yaml") -> Dict:
    """Build prompt from contexts and produce an answer + sources.

    Current implementation uses a deterministic, lightweight extractor as a
    fallback so the RAG engine can be evaluated without a heavy LLM. Replace
    `call_llm` below with your inference logic when available.
    """
    # Resolve config path like in retrieve_context to avoid FileNotFoundError
    cfg_path = Path(config_path)
    if not cfg_path.exists():
        project_root = Path(__file__).resolve().parents[2]
        alt = (project_root / config_path).resolve()
        if alt.exists():
            cfg_path = alt
    config = load_config(str(cfg_path))
    prompt = _build_prompt(question, contexts)

    # ---- Lightweight deterministic generator (fallback) ----
    def call_llm_stub(p: str) -> str:
        # Extract first 1-2 sentences from top contexts and join them.
        sentences = []
        for c in contexts[:3]:
            text = c["text"].strip().replace("\n", " ")
            # Split into sentence-like pieces
            parts = [s.strip() for s in text.split('.') if s.strip()]
            if parts:
                sentences.append(parts[0] + '.')
            if len(sentences) >= 3:
                break
        if not sentences:
            return "Xin lỗi, tôi không tìm thấy thông tin phù hợp trong tài liệu." 
        return " ".join(sentences)

    # Replace this with real LLM call when ready.
    answer_text = call_llm_stub(prompt)

    sources = []
    for c in contexts:
        sources.append({
            "source": c.get("metadata", {}).get("source"),
            "article": c.get("metadata", {}).get("article"),
            "score": c.get("score"),
        })

    return {"answer": answer_text, "sources": sources}

