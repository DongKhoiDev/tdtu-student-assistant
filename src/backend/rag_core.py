"""RAG Core: Retrieval + Generation pipeline cho TDTU Student Assistant.

Module này cung cấp:
- `retrieve_context(query, top_k)` → list[dict]: Truy xuất passages từ ChromaDB
- `generate_answer(question, contexts)` → str: Sinh câu trả lời bằng LLM
- `rag_pipeline(question, use_rag, use_finetuned)` → dict: Pipeline tổng hợp A/B/C/D

Hỗ trợ 4 configs thí nghiệm:
    A: Base model, No RAG    | B: Base model, RAG
    C: Fine-tuned, No RAG    | D: Fine-tuned, RAG
"""

import logging
import os
import time
from pathlib import Path
from typing import Dict, List, Optional

from src.common.io_utils import load_config
from src.backend.prompts import build_chat_messages
from src.backend.rule_guard import (
    apply_rule_guard,
    build_rule_context,
    check_boolean_verdict,
    should_bypass_llm,
)


logger = logging.getLogger(__name__)

# ============================================================
# Global cached instances — lazy loaded, avoid reloading
# ============================================================
_EMBED_MODEL = None
_COLLECTION = None
_LLM_MODEL = None
_LLM_TOKENIZER = None
_LLM_IS_FINETUNED = None  # Track whether current loaded model is fine-tuned
_OLLAMA_AVAILABLE = None  # Track whether Ollama is responsive
_PDF_PAGE_CACHE: dict[str, list[str]] = {}  # Cache page texts: filename -> [clean_text_p1, clean_text_p2...]


BOILERPLATE_PATTERNS = (
    "văn bản lưu hành nội bộ",
    "trường đại học tôn đức thắng",
    "cộng hòa xã hội chủ nghĩa việt nam",
    "độc lập - tự do - hạnh phúc",
    "độc lập – tự do – hạnh phúc",
    "phòng đại học",
    "phòng công tác sinh viên",
    "bộ giáo dục và đào tạo",
    "quy định về",
)


def find_page_in_pdf(doc_name: str, snippet: str) -> int:
    """Xác định số trang (1-based) chứa đoạn trích dẫn snippet trong file PDF gốc một cách chính xác.

    Thuật toán:
    1. Lọc bỏ các dòng boilerplate / header lặp lại giữa các trang (như 'văn bản lưu hành nội bộ').
    2. Trích xuất các cụm từ đặc trưng (candidate phrases 4-8 từ) từ các dòng đầu có ý nghĩa của snippet.
       Nếu có cụm từ xuất hiện DUY NHẤT ở đúng 1 trang -> trả về ngay trang đó.
    3. Trích xuất các cụm từ đặc trưng từ phần thân snippet để định vị trang chứa nội dung.
       Nếu tìm thấy trang duy nhất và chunk bắt đầu từ trang trước đó, ưu tiên trang bắt đầu.
    4. Dự phòng: Tính điểm trùng khớp từ vựng (Word Overlap Scoring) trên toàn bộ trang.
    """
    global _PDF_PAGE_CACHE
    if not doc_name or not snippet or doc_name == "N/A":
        return 0

    import re
    project_root = Path(__file__).resolve().parents[2]
    raw_dir = project_root / "data" / "raw"
    doc_path = raw_dir / doc_name
    if not doc_path.exists():
        matches = list(raw_dir.glob(f"*{Path(doc_name).stem[:12]}*.pdf"))
        if matches:
            doc_path = matches[0]
        else:
            return 0

    fname = doc_path.name
    if fname not in _PDF_PAGE_CACHE:
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(doc_path))
            _PDF_PAGE_CACHE[fname] = [
                re.sub(r"\s+", " ", (page.extract_text() or "")).lower().strip()
                for page in reader.pages
            ]
        except Exception as e:
            logger.warning("Không thể đọc trang PDF %s: %s", fname, e)
            return 0

    pages = _PDF_PAGE_CACHE.get(fname, [])
    if not pages:
        return 0

    clean_snippet = re.sub(r"\s+", " ", snippet).lower().strip()
    raw_lines = [re.sub(r"\s+", " ", l).lower().strip() for l in snippet.split("\n")]

    # 1. Lọc các dòng boilerplate ngắn hoặc tiêu đề lặp lại giữa các trang
    meaningful_lines = []
    for l in raw_lines:
        if len(l) < 10:
            continue
        if any(bp in l for bp in BOILERPLATE_PATTERNS) and len(l) < 55:
            continue
        meaningful_lines.append(l)

    # 2. Thử các cụm từ 4-8 từ từ những dòng đầu có ý nghĩa (xác định trang bắt đầu của chunk)
    candidate_phrases = []
    for line in meaningful_lines[:6]:
        words = [w for w in line.split() if len(w) > 1]
        for win_size in (8, 7, 6, 5, 4):
            if len(words) >= win_size:
                for i in range(min(3, len(words) - win_size + 1)):
                    candidate_phrases.append(" ".join(words[i : i + win_size]))

    for phrase in candidate_phrases:
        matches = [idx + 1 for idx, p_text in enumerate(pages) if phrase in p_text]
        if len(matches) == 1:
            return matches[0]

    # 3. Thử các cụm từ từ phần thân của snippet nếu đầu trang bị trôi dạt do định dạng
    for line in meaningful_lines[6:15]:
        words = [w for w in line.split() if len(w) > 1]
        for win_size in (7, 6, 5):
            if len(words) >= win_size:
                for i in range(min(2, len(words) - win_size + 1)):
                    phrase = " ".join(words[i : i + win_size])
                    matches = [idx + 1 for idx, p_text in enumerate(pages) if phrase in p_text]
                    if len(matches) == 1:
                        p = matches[0]
                        # Nếu chunk bắt đầu ở trang trước đó, kiểm tra cụm từ đầu có thuộc trang trước không
                        if p > 1:
                            for ep in candidate_phrases[:3]:
                                if ep in pages[p - 2]:
                                    return p - 1
                        return p

    # 4. Dự phòng: Tính điểm trùng khớp từ vựng (Word overlap)
    snippet_words = set(re.findall(r"\w+", clean_snippet))
    snippet_words = {w for w in snippet_words if len(w) > 2}
    for bp in BOILERPLATE_PATTERNS:
        for bw in bp.split():
            snippet_words.discard(bw)

    if not snippet_words:
        return 1

    page_scores = []
    for idx, p_text in enumerate(pages):
        p_words = set(re.findall(r"\w+", p_text))
        overlap = len(snippet_words.intersection(p_words))
        page_scores.append((idx + 1, overlap))

    page_scores.sort(key=lambda x: x[1], reverse=True)
    best_page, best_score = page_scores[0]
    if best_score > 3:
        if best_page > 1 and len(candidate_phrases) > 0:
            for phrase in candidate_phrases[:3]:
                if phrase in pages[best_page - 2]:
                    return best_page - 1
        return best_page

    return 0


def _resolve_config_path(config_path: str) -> Path:
    """Resolve config path, trying project root if relative path doesn't exist."""
    cfg_path = Path(config_path)
    if not cfg_path.exists():
        project_root = Path(__file__).resolve().parents[2]
        alt = (project_root / config_path).resolve()
        if alt.exists():
            return alt
    return cfg_path


# ============================================================
# 1. Embedding Model & Vector Store Loading
# ============================================================

def _ensure_retrieval(config_path: str = "configs/config.yaml"):
    """Lazy-load embedding model và ChromaDB collection."""
    global _EMBED_MODEL, _COLLECTION

    cfg_path = _resolve_config_path(config_path)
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


# ============================================================
# 2. LLM Loading
# ============================================================

def _ensure_llm(
    use_finetuned: bool = False,
    config_path: str = "configs/config.yaml",
):
    """Lazy-load LLM model và tokenizer.

    Hỗ trợ:
    - Base model: Qwen2.5-7B-Instruct (hoặc model khác trong config)
    - Fine-tuned model: Base + LoRA adapter từ models/llm_finetuned/

    Chiến lược loading cho GPU VRAM thấp (GTX 1650 4GB):
    1. Thử 4-bit quantization (bitsandbytes) — ~5GB RAM tổng
    2. Nếu không có bitsandbytes → device_map="auto" (CPU offloading)
    3. Fallback thuần CPU nếu không có CUDA

    Args:
        use_finetuned: True để load LoRA adapter trên base model.
        config_path: Đường dẫn config.yaml.
    """
    global _LLM_MODEL, _LLM_TOKENIZER, _LLM_IS_FINETUNED

    # Nếu model đã load đúng loại, skip
    if _LLM_MODEL is not None and _LLM_IS_FINETUNED == use_finetuned:
        return _LLM_MODEL, _LLM_TOKENIZER

    cfg_path = _resolve_config_path(config_path)
    cfg = load_config(str(cfg_path))

    model_name = cfg.get("model", {}).get("llm_name", "Qwen/Qwen2.5-7B-Instruct")
    finetuned_path = cfg.get("model", {}).get("finetuned_path", "models/llm_finetuned")

    project_root = Path(__file__).resolve().parents[2]
    abs_finetuned_path = str((project_root / finetuned_path).resolve())

    logger.info("Loading LLM: %s (fine-tuned=%s)", model_name, use_finetuned)

    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        # Load tokenizer
        _LLM_TOKENIZER = AutoTokenizer.from_pretrained(
            model_name,
            trust_remote_code=True,
        )

        # Xác định chiến lược loading
        load_kwargs = {
            "trust_remote_code": True,
        }

        if torch.cuda.is_available():
            vram_gb = torch.cuda.get_device_properties(0).total_mem / (1024**3)
            logger.info("CUDA available — GPU: %s, VRAM: %.1f GB",
                        torch.cuda.get_device_name(0), vram_gb)

            # Chiến lược 1: 4-bit quantization (tốt nhất cho VRAM thấp)
            try:
                from transformers import BitsAndBytesConfig
                quantization_config = BitsAndBytesConfig(
                    load_in_4bit=True,
                    bnb_4bit_compute_dtype=torch.float16,
                    bnb_4bit_quant_type="nf4",
                    bnb_4bit_use_double_quant=True,
                )
                load_kwargs["quantization_config"] = quantization_config
                load_kwargs["device_map"] = "auto"
                logger.info("Using 4-bit quantization (NF4) for memory efficiency")
            except (ImportError, Exception) as e:
                logger.info("4-bit quantization not available (%s). Using auto device_map with FP16.", e)
                load_kwargs["torch_dtype"] = torch.float16
                load_kwargs["device_map"] = "auto"
        else:
            logger.info("No CUDA — using CPU with float32 (inference will be slower)")
            load_kwargs["torch_dtype"] = torch.float32
            load_kwargs["device_map"] = "cpu"

        # Load base model
        _LLM_MODEL = AutoModelForCausalLM.from_pretrained(
            model_name,
            **load_kwargs,
        )

        # Load LoRA adapter nếu fine-tuned
        if use_finetuned and Path(abs_finetuned_path).exists():
            try:
                from peft import PeftModel
                _LLM_MODEL = PeftModel.from_pretrained(
                    _LLM_MODEL,
                    abs_finetuned_path,
                )
                logger.info("✅ Loaded LoRA adapter from '%s'", abs_finetuned_path)
            except ImportError:
                logger.warning("peft not installed — cannot load fine-tuned adapter")
            except Exception as e:
                logger.warning("Failed to load LoRA adapter: %s", e)
        elif use_finetuned:
            logger.warning(
                "Fine-tuned path '%s' not found. Using base model.",
                abs_finetuned_path,
            )

        _LLM_MODEL.eval()
        _LLM_IS_FINETUNED = use_finetuned

        logger.info("✅ LLM loaded successfully: %s", model_name)
        return _LLM_MODEL, _LLM_TOKENIZER

    except ImportError as e:
        logger.error(
            "transformers/torch not installed. Install: pip install torch transformers. Error: %s", e
        )
        _LLM_MODEL = None
        _LLM_TOKENIZER = None
        return None, None
    except Exception as e:
        logger.error("Failed to load LLM: %s", e)
        _LLM_MODEL = None
        _LLM_TOKENIZER = None
        return None, None


# ============================================================
# 3. Retrieval
# ============================================================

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

    cfg_path = _resolve_config_path(config_path)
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


# ============================================================
# 3.5 Ollama Integration
# ============================================================

def _is_ollama_available(
    base_url: str = "http://localhost:11434",
    model: Optional[str] = None,
    timeout: float = 3.0,
) -> bool:
    """Kiểm tra xem Ollama server có đang chạy và model có sẵn không."""
    global _OLLAMA_AVAILABLE
    endpoint = f"{base_url.rstrip('/')}/api/tags"
    try:
        import httpx
        resp = httpx.get(endpoint, timeout=timeout)
        if resp.status_code == 200:
            if model:
                data = resp.json()
                models = [m.get("name", "") for m in data.get("models", [])]
                model_base = model.split(":")[0]
                has_model = any(model in m or m.startswith(model_base) for m in models)
                _OLLAMA_AVAILABLE = has_model
                return has_model
            _OLLAMA_AVAILABLE = True
            return True
    except Exception:
        # Fallback to urllib
        try:
            import json
            import urllib.request
            with urllib.request.urlopen(endpoint, timeout=timeout) as res:
                if res.status == 200:
                    if model:
                        data = json.loads(res.read().decode("utf-8"))
                        models = [m.get("name", "") for m in data.get("models", [])]
                        model_base = model.split(":")[0]
                        has_model = any(model in m or m.startswith(model_base) for m in models)
                        _OLLAMA_AVAILABLE = has_model
                        return has_model
                    _OLLAMA_AVAILABLE = True
                    return True
        except Exception:
            pass

    _OLLAMA_AVAILABLE = False
    return False


def deduplicate_repetitive_text(text: str) -> str:
    """Loại bỏ các dòng hoặc câu bị lặp lại liên tục do LLM degeneration."""
    if not text:
        return text
    lines = text.split("\n")
    cleaned_lines = []
    prev_line = None
    repeat_count = 0
    for line in lines:
        s = line.strip()
        if s and s == prev_line:
            repeat_count += 1
            if repeat_count < 2:
                cleaned_lines.append(line)
        else:
            prev_line = s if s else None
            repeat_count = 0
            cleaned_lines.append(line)
    return "\n".join(cleaned_lines)


def _generate_with_ollama(
    messages: List[Dict],
    model: str = "qwen2.5:7b",
    base_url: str = "http://localhost:11434",
    temperature: float = 0.3,
    top_p: float = 0.9,
    max_new_tokens: int = 1024,
    timeout: float = 180.0,
) -> str:
    """Sinh câu trả lời qua Ollama API (/api/chat).

    Args:
        messages: Danh sách messages theo format [{"role": "...", "content": "..."}].
        model: Tên model trong Ollama (ví dụ: "qwen2.5:7b").
        base_url: URL của Ollama service.
        temperature: Nhiệt độ sinh văn bản.
        top_p: Top-p sampling.
        max_new_tokens: Số token tối đa sinh ra.
        timeout: Thời gian chờ response (giây).
    """
    endpoint = f"{base_url.rstrip('/')}/api/chat"

    def _call_model(target_model: str) -> str:
        payload = {
            "model": target_model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "top_p": top_p,
                "repeat_penalty": 1.18,
                "repeat_last_n": 128,
                "num_predict": max_new_tokens,
            },
        }
        try:
            import httpx
            with httpx.Client(timeout=timeout) as client:
                resp = client.post(endpoint, json=payload)
                resp.raise_for_status()
                data = resp.json()
                raw_ans = data.get("message", {}).get("content", "").strip()
                return deduplicate_repetitive_text(raw_ans)
        except Exception as e_httpx:
            # Nếu Ollama đã trả về mã lỗi HTTP (như 500 OOM hoặc 404), urllib cũng sẽ bị lỗi y hệt.
            # Ném lỗi ngay để vòng lặp fallback chuyển sang model khác lập tức.
            if hasattr(e_httpx, "response") and e_httpx.response is not None and e_httpx.response.status_code >= 400:
                raise e_httpx
            logger.warning("httpx request to Ollama failed (%s), trying urllib fallback...", e_httpx)
            import json
            import urllib.request
            req = urllib.request.Request(
                endpoint,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=timeout) as res:
                data = json.loads(res.read().decode("utf-8"))
                raw_ans = data.get("message", {}).get("content", "").strip()
                return deduplicate_repetitive_text(raw_ans)

    try:
        return _call_model(model)
    except Exception as e_orig:
        fallbacks = [m for m in ["qwen2.5:1.5b", "qwen2.5:7b", "qwen2.5-tdtu", "qwen:latest"] if m != model]
        for fb_model in fallbacks:
            logger.warning("Ollama error with '%s': %s. Retrying with fallback '%s'...", model, e_orig, fb_model)
            try:
                return _call_model(fb_model)
            except Exception as e_fallback:
                logger.error("Fallback to '%s' failed: %s", fb_model, e_fallback)
        raise e_orig


def _stream_with_ollama(
    messages: List[Dict],
    model: str = "qwen2.5:7b",
    base_url: str = "http://localhost:11434",
    temperature: float = 0.3,
    top_p: float = 0.9,
    max_new_tokens: int = 1024,
    timeout: float = 240.0,
):
    """Generator sinh câu trả lời qua Ollama API (/api/chat) ở chế độ streaming."""
    import json
    import re
    import httpx

    endpoint = f"{base_url.rstrip('/')}/api/chat"

    def _stream_target(target_model: str):
        payload = {
            "model": target_model,
            "messages": messages,
            "stream": True,
            "options": {
                "temperature": temperature,
                "top_p": top_p,
                "repeat_penalty": 1.18,
                "repeat_last_n": 128,
                "num_predict": max_new_tokens,
            },
        }
        with httpx.Client(timeout=timeout) as client:
            with client.stream("POST", endpoint, json=payload) as resp:
                resp.raise_for_status()
                recent_phrases = []
                buf = ""
                for line in resp.iter_lines():
                    if line:
                        try:
                            data = json.loads(line)
                            content = data.get("message", {}).get("content", "")
                            if content:
                                buf += content
                                # Kiểm tra vòng lặp lặp lại (repetition degeneration guard)
                                while True:
                                    m = re.search(r"[\n\.\?\!]", buf)
                                    if not m:
                                        break
                                    idx = m.end()
                                    segment = buf[:idx].strip().lower()
                                    buf = buf[idx:]
                                    if len(segment) >= 20:
                                        if recent_phrases.count(segment) >= 2:
                                            logger.warning(
                                                "Stream repetition guard triggered: '%s'. Halting stream.",
                                                segment[:60]
                                            )
                                            return
                                        recent_phrases.append(segment)
                                        if len(recent_phrases) > 40:
                                            recent_phrases.pop(0)
                                yield content
                        except Exception:
                            pass

    yielded = False
    try:
        for chunk in _stream_target(model):
            yielded = True
            yield chunk
    except Exception as e_stream:
        if yielded:
            # Đã gửi một phần: stream lại bằng model khác sẽ làm câu trả lời bị lặp đôi
            raise
        fallbacks = [m for m in ["qwen2.5:1.5b", "qwen2.5:7b", "qwen2.5-tdtu", "qwen:latest"] if m != model]
        success = False
        for fb_model in fallbacks:
            logger.warning("Stream error with '%s': %s. Retrying with fallback '%s'...", model, e_stream, fb_model)
            try:
                yield from _stream_target(fb_model)
                success = True
                break
            except Exception as e_fb:
                logger.error("Stream fallback to '%s' failed: %s", fb_model, e_fb)
        if not success:
            raise e_stream


_LLM_READY_CACHE = {"timestamp": 0.0, "ready": False}


def is_llm_ready(config_path: str = "configs/config.yaml") -> bool:
    """Kiểm tra LLM có sẵn sàng phục vụ không (Ollama hoặc Transformers) với cache 10s."""
    now = time.time()
    if now - _LLM_READY_CACHE["timestamp"] < 10.0:
        return _LLM_READY_CACHE["ready"]

    global _OLLAMA_AVAILABLE, _LLM_MODEL

    cfg_path = _resolve_config_path(config_path)
    cfg = load_config(str(cfg_path))
    provider = cfg.get("model", {}).get("llm_provider", "ollama")

    ready = False
    if provider == "ollama":
        base_url = cfg.get("model", {}).get("ollama_base_url", "http://localhost:11434")
        model = cfg.get("model", {}).get("ollama_model", "qwen2.5:7b")
        finetuned_model = cfg.get("model", {}).get("ollama_finetuned_model", "qwen2.5-tdtu")
        if _is_ollama_available(base_url, model) or _is_ollama_available(base_url, finetuned_model):
            ready = True

    if not ready and _LLM_MODEL is not None:
        ready = True

    _LLM_READY_CACHE["timestamp"] = now
    _LLM_READY_CACHE["ready"] = ready
    return ready


# ============================================================
# 4. Generation
# ============================================================

def _prompt_token_budget(cfg: Dict, max_new_tokens: int) -> int:
    """Số token tối đa cho prompt để prompt + câu trả lời vừa cửa sổ ngữ cảnh (num_ctx) của Ollama."""
    num_ctx = int(cfg.get("model", {}).get("ollama_num_ctx", 4096))
    return max(512, num_ctx - max_new_tokens - 64)


def generate_answer(
    question: str,
    contexts: List[Dict],
    use_rag: bool = True,
    use_finetuned: bool = False,
    max_new_tokens: int = 1024,
    temperature: float = 0.3,
    top_p: float = 0.9,
    config_path: str = "configs/config.yaml",
    history: Optional[List[Dict]] = None,
) -> str:
    """Sinh câu trả lời bằng LLM (ưu tiên Ollama qwen2.5:7b / qwen2.5-tdtu, fallback transformers/stub).

    Args:
        question: Câu hỏi của người dùng.
        contexts: Danh sách context từ retriever.
        use_rag: True để dùng RAG prompt với context.
        use_finetuned: True để dùng fine-tuned model.
        max_new_tokens: Số token tối đa sinh ra.
        temperature: Nhiệt độ sampling (0 = deterministic).
        top_p: Top-p (nucleus) sampling.
        config_path: Đường dẫn config.yaml.
        history: Lịch sử hội thoại các lượt trước.

    Returns:
        Câu trả lời dạng string.
    """
    cfg_path = _resolve_config_path(config_path)
    cfg = load_config(str(cfg_path))
    provider = cfg.get("model", {}).get("llm_provider", "ollama")

    # Build chat messages (cắt bớt nếu vượt cửa sổ ngữ cảnh)
    messages = build_chat_messages(
        question=question,
        contexts=contexts if use_rag else None,
        use_rag=use_rag,
        history=history,
        max_prompt_tokens=_prompt_token_budget(cfg, max_new_tokens),
    )

    # 1. Thử Ollama nếu được cấu hình
    if provider == "ollama":
        if use_finetuned:
            ollama_model = cfg.get("model", {}).get("ollama_finetuned_model", "qwen2.5-tdtu")
        else:
            ollama_model = cfg.get("model", {}).get("ollama_model", "qwen2.5:7b")
        ollama_base_url = cfg.get("model", {}).get("ollama_base_url", "http://localhost:11434")
        ollama_timeout = float(cfg.get("model", {}).get("ollama_timeout", 90))

        # Nếu model fine-tuned chưa được kéo/tạo trong Ollama, tự động fallback sang model nền có sẵn
        if not _is_ollama_available(ollama_base_url, ollama_model):
            base_model_name = cfg.get("model", {}).get("ollama_model", "qwen2.5:7b")
            if _is_ollama_available(ollama_base_url, base_model_name):
                logger.info("Model '%s' không có trong Ollama. Tự động chuyển sang model nền '%s'", ollama_model, base_model_name)
                ollama_model = base_model_name

        if _is_ollama_available(ollama_base_url, ollama_model):
            try:
                logger.info("Generating answer with Ollama (%s)...", ollama_model)
                return _generate_with_ollama(
                    messages=messages,
                    model=ollama_model,
                    base_url=ollama_base_url,
                    temperature=temperature,
                    top_p=top_p,
                    max_new_tokens=max_new_tokens,
                    timeout=ollama_timeout,
                )
            except Exception as e:
                logger.warning("Ollama generation error: %s. Falling back to transformers/stub...", e)
        else:
            logger.warning(
                "Ollama server not accessible at %s or model '%s' not found.",
                ollama_base_url,
                ollama_model,
            )

    # 2. Thử HuggingFace transformers (hỗ trợ LoRA fine-tuning)
    model, tokenizer = _ensure_llm(
        use_finetuned=use_finetuned,
        config_path=config_path,
    )

    if model is not None and tokenizer is not None:
        return _generate_with_llm(
            model=model,
            tokenizer=tokenizer,
            messages=messages,
            max_new_tokens=max_new_tokens,
            temperature=temperature,
            top_p=top_p,
        )
    else:
        logger.warning("LLM not available — using extractive stub fallback")
        return _generate_stub(contexts)


def _generate_with_llm(
    model,
    tokenizer,
    messages: list[dict],
    max_new_tokens: int = 1024,
    temperature: float = 0.3,
    top_p: float = 0.9,
) -> str:
    """Sinh câu trả lời bằng LLM thật."""
    import torch

    # Apply chat template
    prompt_text = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
    )

    # Tokenize
    device = next(model.parameters()).device
    inputs = tokenizer(
        prompt_text,
        return_tensors="pt",
        truncation=True,
        max_length=2048,
    ).to(device)

    input_length = inputs["input_ids"].shape[1]

    # Generate
    with torch.no_grad():
        gen_kwargs = {
            "max_new_tokens": max_new_tokens,
            "do_sample": temperature > 0,
            "top_p": top_p,
            "pad_token_id": tokenizer.pad_token_id or tokenizer.eos_token_id,
        }
        if temperature > 0:
            gen_kwargs["temperature"] = temperature

        outputs = model.generate(**inputs, **gen_kwargs)

    # Decode only the generated part (skip the prompt)
    generated_ids = outputs[0][input_length:]
    answer = tokenizer.decode(generated_ids, skip_special_tokens=True).strip()

    return answer


def _generate_stub(contexts: List[Dict]) -> str:
    """Fallback thông báo lỗi khi LLM không khả dụng (thay vì in thô chunk văn bản)."""
    return (
        "⚠️ **Không thể kết nối đến mô hình ngôn ngữ (Ollama/LLM).**\n\n"
        "Mô hình đang không thể phản hồi (có thể do dịch vụ Ollama chưa được bật, hoặc máy tính bị đầy bộ nhớ RAM/VRAM khi nạp mô hình 7B).\n\n"
        "**Cách khắc phục:**\n"
        "1. Đảm bảo dịch vụ Ollama đang chạy (`ollama serve` trong terminal).\n"
        "2. Sử dụng mô hình nhẹ hơn `qwen2.5:1.5b` trong `configs/config.yaml` để phù hợp với card đồ họa 4GB."
    )


# ============================================================
# 5. RAG Pipeline — Hàm tổng hợp A/B/C/D
# ============================================================

# Ma trận config
CONFIG_MATRIX = {
    (False, False): "A",  # Base, No RAG
    (True, False):  "B",  # Base, RAG
    (False, True):  "C",  # Fine-tuned, No RAG
    (True, True):   "D",  # Fine-tuned, RAG (Full system)
}


def check_conversational_intent(question: str) -> Optional[str]:
    """Nhận diện intent xã giao / chào hỏi / cảm ơn để phản hồi thân thiện,
    tránh việc RAG truy xuất rác ngữ cảnh cho các câu không mang tính học vụ.
    """
    import re
    q = question.strip().lower()

    # 1. Chào hỏi
    if re.match(r"^(hi|hello|hey|alo|chào|xin chào|chào bạn|chào ad|chào bot|hé lô|halo)(\s*|\W*)$", q, re.IGNORECASE):
        return (
            "Xin chào bạn! Tôi là trợ lý ảo hỗ trợ Quy chế Đào tạo & Học vụ của Trường Đại học Tôn Đức Thắng (TDTU). "
            "Bạn cần tôi giải đáp thông tin gì về quy chế học tập, đăng ký môn học, điểm rèn luyện hay học bổng không?"
        )

    # 2. Cảm ơn
    if re.match(r"^(cảm ơn|cám ơn|thank you|thanks|tks|tkss)(\s*|\W*)$", q, re.IGNORECASE):
        return "Không có chi! Rất vui được hỗ trợ bạn. Chúc bạn học tập và rèn luyện thật tốt tại TDTU!"

    # 3. Danh tính bot
    if re.match(r"^(bạn là ai|bot là ai|mày là ai|em là ai|trợ lý là ai)(\s*|\W*)$", q, re.IGNORECASE):
        return (
            "Tôi là trợ lý AI học vụ TDTU, được xây dựng trên mô hình ngôn ngữ lớn kết hợp cơ chế RAG "
            "để hỗ trợ sinh viên Trường Đại học Tôn Đức Thắng tra cứu các văn bản quy chế chính xác và nhanh chóng."
        )

    # 4. Tạm biệt
    if re.match(r"^(tạm biệt|bye|bye bye|gbye)(\s*|\W*)$", q, re.IGNORECASE):
        return "Tạm biệt bạn! Chúc bạn học tập tốt. Nếu có thắc mắc về quy chế học vụ TDTU, hãy quay lại hỏi tôi nhé!"

    # 5. Ngoài phạm vi học vụ TDTU (Thuế TNCN, tiền lương, BHXH, tài chính ngoài trường)
    tax_salary_kws = [
        "thuế thu nhập", "thuế tncn", "tính thuế", "thuế cá nhân",
        "người phụ thuộc", "giảm trừ gia cảnh", "lương của em",
        "tiền lương", "tính lương", "bảo hiểm xã hội", "bhxh",
        "hoàn thuế", "quyết toán thuế", "mã số thuế", "thuế phải nộp",
    ]
    if any(kw in q for kw in tax_salary_kws):
        return (
            "Xin lỗi bạn, tôi là trợ lý ảo AI chuyên hỗ trợ tra cứu **Quy chế Đào tạo & Học vụ của Trường Đại học Tôn Đức Thắng (TDTU)**.\n\n"
            "Câu hỏi của bạn về **thuế thu nhập cá nhân (TNCN) / tiền lương** nằm ngoài phạm vi học vụ của Nhà trường. "
            "Bạn vui lòng tham khảo các văn bản pháp luật về Thuế của Bộ Tài chính hoặc liên hệ cơ quan Thuế / bộ phận nhân sự, kế toán nơi làm việc để được hướng dẫn chi tiết nhé!"
        )

    # 6. Các chủ đề ngoài luồng khác (Crypto, chứng khoán, bất động sản, nấu ăn, cá cược)
    other_ood_kws = [
        "chứng khoán", "cổ phiếu", "tiền ảo", "bitcoin", "crypto",
        "bất động sản", "nhà đất", "công thức nấu", "cách nấu món",
        "kèo bóng đá", "tỷ số bóng đá"
    ]
    if any(kw in q for kw in other_ood_kws):
        return (
            "Xin lỗi bạn, tôi là trợ lý ảo chuyên hỗ trợ tra cứu **Quy chế Đào tạo & Học vụ của Trường Đại học Tôn Đức Thắng (TDTU)**. "
            "Câu hỏi này nằm ngoài phạm vi học vụ nhà trường nên tôi không thể hỗ trợ bạn được. "
            "Nếu bạn có thắc mắc về đăng ký môn học, điểm số, học bổng, tốt nghiệp hay học phí tại TDTU, hãy đặt câu hỏi cho tôi nhé!"
        )

    # 7. Thủ tục hành chính công / Pháp luật ngoài trường (CCCD, tạm trú, bằng lái, luật giao thông)
    civic_ood_kws = [
        "căn cước công dân", "làm cccd", "đăng ký tạm trú", "hộ chiếu",
        "bằng lái xe", "thi bằng lái", "phạt giao thông", "luật giao thông", "nồng độ cồn"
    ]
    if any(kw in q for kw in civic_ood_kws):
        return (
            "Xin lỗi bạn, tôi là trợ lý ảo AI chuyên hỗ trợ tra cứu **Quy chế Đào tạo & Học vụ của Trường Đại học Tôn Đức Thắng (TDTU)**.\n\n"
            "Câu hỏi của bạn thuộc về **thủ tục hành chính công / pháp luật ngoài trường**. "
            "Bạn vui lòng liên hệ cơ quan Công an địa phương, Cổng Dịch vụ công Quốc gia hoặc tra cứu các văn bản Luật liên quan để được giải đáp chính xác nhất nhé!"
        )

    # 8. Yêu cầu lập trình / Giải bài tập học phần cụ thể
    code_ood_kws = [
        "viết code", "viết chương trình", "code python", "code java", "code c++",
        "giải bài tập", "giải giúp bài", "bài tập về nhà"
    ]
    if any(kw in q for kw in code_ood_kws):
        return (
            "Xin lỗi bạn, tôi là trợ lý chuyên giải đáp và tra cứu **Văn bản Quy chế - Quy định Đào tạo của TDTU**, "
            "không hỗ trợ làm bài tập về nhà hoặc viết mã nguồn lập trình cho môn học cụ thể. "
            "Nếu bạn cần giải đáp về quy chế thi cử, điều kiện bảo lưu, cách tính điểm hay học bổng tại TDTU, hãy đặt câu hỏi cho tôi nhé!"
        )

    return None


def _build_rule_engine_sources(rule_fact: Dict) -> List[Dict]:
    """Tạo metadata nguồn trích dẫn quy chế chuẩn xác cho từng loại Rule Engine."""
    rule_t = rule_fact.get("rule_type", "")
    if rule_t in ("gpa_calculation", "gpa_formula"):
        doc = "2021_Quy chế tổ chức và quản lý đào tạo.pdf"
        art = "Điều 27 (Khoản 4), Điều 28, Điều 17"
        cls_desc = "Cách tính ĐTBHK, xếp loại học lực và xét cảnh báo học tập"
        url = "/api/documents/raw/2021_Quy%20ch%E1%BA%BF%20t%E1%BB%95%20ch%E1%BB%A9c%20v%C3%A0%20qu%E1%BA%A3n%20l%C3%BD%20%C4%91%C3%A0o%20t%E1%BA%A1o.pdf"
    elif "graduation" in rule_t or rule_t == "graduation_downgrade":
        doc = "2021_Quy chế tổ chức và quản lý đào tạo.pdf"
        art = "Điều 31 (Bảng 4 và Khoản 6)"
        cls_desc = "Quy định xếp loại tốt nghiệp & điều kiện hạ bậc tốt nghiệp"
        url = "/api/documents/raw/2021_Quy%20ch%E1%BA%BF%20t%E1%BB%95%20ch%E1%BB%A9c%20v%C3%A0%20qu%E1%BA%A3n%20l%C3%BD%20%C4%91%C3%A0o%20t%E1%BA%A1o.pdf"
    elif "scholarship" in rule_t:
        doc = "Hướng dẫn học bổng, khen thưởng, hỗ trợ người học_ học bổng hỗ trợ cho cộng đồng và hỗ trợ khác năm học 2025 - 2026.pdf"
        art = "Tiêu chuẩn và điều kiện xét cấp học bổng khuyến khích học tập"
        cls_desc = "Điều kiện ĐTB, ĐRL, số tín chỉ tối thiểu và không bị điểm F"
        url = "/api/documents/raw/H%C6%B0%E1%BB%9Bng%20d%E1%BA%ABn%20h%E1%BB%8Dc%20b%E1%BB%95ng%2C%20khen%20th%C6%B0%E1%BB%9Fng%2C%20h%E1%BB%97%20tr%E1%BB%A3%20ng%C6%B0%E1%BB%9Di%20h%E1%BB%8Dc_%20h%E1%BB%8Dc%20b%E1%BB%95ng%20h%E1%BB%97%20tr%E1%BB%A3%20cho%20c%E1%BB%99ng%20%C4%91%E1%BB%93ng%20v%C3%A0%20h%E1%BB%97%20tr%E1%BB%A3%20kh%C3%A1c%20n%C4%83m%20h%E1%BB%8Dc%202025%20-%202026.pdf"
    elif "warning" in rule_t or rule_t == "academic_warning":
        doc = "2021_Quy chế tổ chức và quản lý đào tạo.pdf"
        art = "Điều 17 (Cảnh báo kết quả học tập)"
        cls_desc = "Khung ngưỡng cảnh báo học tập theo năm học"
        url = "/api/documents/raw/2021_Quy%20ch%E1%BA%BF%20t%E1%BB%95%20ch%E1%BB%A9c%20v%C3%A0%20qu%E1%BA%A3n%20l%C3%BD%20%C4%91%C3%A0o%20t%E1%BA%A1o.pdf"
    else:
        doc = "2021_Quy chế tổ chức và quản lý đào tạo.pdf"
        art = "Điều 17, Điều 24, Điều 31"
        cls_desc = "Quy định quy chế đào tạo & học vụ TDTU"
        url = "/api/documents/raw/2021_Quy%20ch%E1%BA%BF%20t%E1%BB%95%20ch%E1%BB%A9c%20v%C3%A0%20qu%E1%BA%A3n%20l%C3%BD%20%C4%91%C3%A0o%20t%E1%BA%A1o.pdf"

    res = [{
        "document": doc,
        "article": art,
        "clause": cls_desc,
        "chunk_id": f"rule_engine_{rule_t}",
        "relevance_score": 1.0,
        "text": rule_fact.get("explanation", "")[:300],
        "page": 1,
        "pdf_url": url,
    }]
    if "drl" in rule_t or "anomaly" in rule_t:
        res.append({
            "document": "Quy chế đánh giá kết quả rèn luyện.pdf",
            "article": "Điều 15 (Sử dụng kết quả đánh giá rèn luyện)",
            "clause": "Khoản 4 (Điều kiện xét tốt nghiệp: ĐRL toàn khóa ≥ 50)",
            "chunk_id": f"rule_engine_{rule_t}_drl",
            "relevance_score": 0.95,
            "text": "Điều kiện xét tốt nghiệp: Điểm rèn luyện trung bình toàn khóa phải ≥ 50 điểm.",
            "page": 9,
            "pdf_url": "/api/documents/raw/Quy%20ch%E1%BA%BF%20%C4%91%C3%A1nh%20gi%C3%A1%20k%E1%BA%BFt%20qu%E1%BA%A3%20r%C3%A8n%20luy%E1%BB%87n.pdf",
        })
    return res


def is_followup_query(q: str) -> bool:
    """Kiểm tra câu hỏi có phải là câu hỏi nối tiếp (follow-up) cần ngữ cảnh trước không."""
    q_lower = q.lower().strip()
    words = q.split()

    # Rất ngắn (<= 5 từ) hầu như luôn là follow-up
    if len(words) <= 5:
        return True

    start_triggers = (
        "thế còn", "còn ", "còn", "vậy ", "vậy thì", "thế thì", "thế ", "nếu ",
        "nếu vậy", "trường hợp ", "đối với ",
        "có cần", "có phải", "có được", "có yêu cầu", "có bị", "có tính",
        "có áp dụng", "có bắt buộc", "có mất", "có cho",
        "bao nhiêu", "mức bao nhiêu", "ở đâu", "khi nào", "hạn chót", "thời hạn",
        "bao lâu", "chi phí", "học phí", "mức tiền", "tiền thưởng", "tiền phạt",
        "hồ sơ gồm", "thủ tục gồm", "giấy tờ gì", "cần những gì", "ai được",
        "có được nhận", "có được xét", "có được đăng ký", "có bị cấm", "có bị hủy"
    )
    if any(q_lower.startswith(t) for t in start_triggers):
        return True

    end_triggers = (
        "được không?", "được không", "thì sao?", "thì sao", "thế nào?", "thế nào",
        "như thế nào?", "như thế nào", "là bao nhiêu?", "là bao nhiêu", "ở đâu?", "ở đâu",
        "khi nào?", "khi nào", "bao nhiêu tiền?", "bao nhiêu tiền", "không?", "không"
    )
    if any(q_lower.endswith(t) for t in end_triggers) and len(words) <= 10:
        return True

    pronoun_triggers = [
        "nó", "loại này", "mức này", "trường hợp này", "khoản này", "việc này",
        "mục này", "đoạn này", "điều này", "chứng chỉ này", "học bổng này",
        "môn này", "học phần này", "kỳ này", "năm này"
    ]
    if any(p in q_lower for p in pronoun_triggers):
        return True

    return False


def expand_academic_query(query: str) -> str:
    """Mở rộng câu hỏi từ ngôn ngữ đời thường/từ lóng sinh viên sang thuật ngữ quy chế chuẩn của TDTU.
    
    Giúp BM25 và Vector Search bắt trúng chính xác các Điều/Khoản trong quy chế ngay cả khi
    sinh viên dùng từ thông dụng không trùng tên chương/điều (VD: 'bảo lưu' -> 'Điều 16. Nghỉ học tạm thời').
    """
    if not query:
        return query

    import re
    q_lower = query.lower()
    expanded_terms = []

    # 1. Bảo lưu học tập -> Nghỉ học tạm thời Điều 16
    if any(k in q_lower for k in ["bảo lưu", "bao luu", "tạm dừng học", "nghỉ một học kỳ", "nghỉ 1 học kỳ"]):
        if not any(k in q_lower for k in ["nghỉ học tạm thời", "điều 16"]):
            expanded_terms.append("nghỉ học tạm thời Điều 16 bảo lưu kết quả học tập")

    # 2. Cải thiện điểm / Học lại -> Điều 14
    if any(k in q_lower for k in ["học cải thiện", "cải thiện điểm", "học lại", "hoc lai"]):
        if "điều 14" not in q_lower:
            expanded_terms.append("học lại học cải thiện điểm Điều 14")

    # 3. Rút môn học -> Điều 13
    if any(k in q_lower for k in ["rút môn", "rut mon", "hủy môn"]):
        if "điều 13" not in q_lower:
            expanded_terms.append("rút môn học Điều 13")

    # 4. Hoãn thi -> Điểm H Điều 25
    if any(k in q_lower for k in ["hoãn thi", "hoan thi", "vắng thi"]):
        if "điều 25" not in q_lower:
            expanded_terms.append("hoãn thi điểm H vắng thi Điều 25")

    # 5. Cảnh báo học vụ / Buộc thôi học -> Điều 17
    if any(k in q_lower for k in ["buộc thôi học", "buoc thoi hoc", "cảnh báo học vụ", "bị đuổi học"]):
        if "điều 17" not in q_lower:
            expanded_terms.append("cảnh báo học tập buộc thôi học Điều 17")

    # 6. Hạ bậc tốt nghiệp / Xếp loại tốt nghiệp -> Điều 31
    if any(k in q_lower for k in ["hạ bậc", "ha bac", "xếp loại tốt nghiệp", "hạng tốt nghiệp"]):
        if "điều 31" not in q_lower:
            expanded_terms.append("hạng tốt nghiệp hạ bậc tốt nghiệp Điều 31")

    # 7. Học vượt / rút ngắn tiến độ -> Điều 5
    if any(k in q_lower for k in ["học vượt", "hoc vuot", "vượt tiến độ", "rút ngắn tiến độ"]):
        if "điều 5" not in q_lower:
            expanded_terms.append("thời gian đào tạo rút ngắn tiến độ Điều 5")

    # 8. Chuẩn đầu ra -> Điều 30
    if any(k in q_lower for k in ["chuẩn đầu ra", "chứng chỉ tiếng anh", "chứng chỉ toeic", "chứng chỉ tin học"]):
        if "điều 30" not in q_lower:
            expanded_terms.append("chuẩn đầu ra công nhận tốt nghiệp Điều 30")

    # 9. Tính điểm trung bình / GPA / ĐTBHK / ĐTBTL -> Điều 27, Điều 24
    if any(k in q_lower for k in ["tính đtb", "tính gpa", "đtbhk", "đtbtl", "điểm trung bình", "tính giúp em đtb", "tính giúp đtb"]):
        if "điều 27" not in q_lower:
            expanded_terms.append("cách tính điểm trung bình học kỳ tích lũy Điều 27 Điều 24")

    if expanded_terms:
        expanded_query = f"{query} {' '.join(expanded_terms)}"
        logger.info("Academic Query Expanded: '%s' -> '%s'", query, expanded_query)
        return expanded_query

    return query


def extract_core_topic(query: str) -> str:
    """Trích xuất từ khóa chủ đề cốt lõi từ câu hỏi gốc (loại bỏ từ nối, từ hỏi)."""
    import re
    q = query.strip()
    # Loại bỏ lời chào / thưa gửi
    q = re.sub(
        r"^(cho tôi hỏi|cho em hỏi|thầy cô cho em hỏi|bạn cho hỏi|ad cho hỏi|vậy|thế|dạ|dạ cho em hỏi|xin cho hỏi)\s*",
        "",
        q,
        flags=re.IGNORECASE,
    ).strip()
    # Loại bỏ cấu trúc khung câu hỏi mở đầu
    q = re.sub(
        r"^(điều kiện để|điều kiện|quy định về|quy định|thủ tục để|thủ tục|tiêu chí để|tiêu chí|tiêu chuẩn để|tiêu chuẩn|hướng dẫn về|thông tin về|cách thức để|làm sao để|muốn hỏi về)\s*",
        "",
        q,
        flags=re.IGNORECASE,
    ).strip()
    # Loại bỏ từ để hỏi ở cuối
    q = re.sub(
        r"(\s+(là gì|như thế nào|thế nào|ra sao|ở đâu|khi nào|bao nhiêu|như sao|được không|không|ạ)[\?\.]*)+$",
        "",
        q,
        flags=re.IGNORECASE,
    ).strip()
    return q


def contextualize_query(question: str, history: Optional[List[Dict]] = None) -> str:
    """Tái tạo truy vấn độc lập (standalone query) kết hợp với chủ đề gốc trong lịch sử chat.

    Giải quyết triệt để 'topic drift': Khi người dùng hỏi nối tiếp nhiều lượt
    (Lượt 1: 'Điều kiện học bổng KKHT?', Lượt 2: 'có yêu cầu ĐRL không?', Lượt 3: 'mức tiền thưởng bao nhiêu?'),
    hệ thống sẽ dò ngược để tìm đúng câu hỏi chủ đề gốc (Anchor Question) thay vì chỉ ghép với câu kế trước,
    tránh làm mất từ khóa chủ đề 'học bổng' trong Vector DB.
    """
    if not history or not question:
        return question

    import re
    prev_user_questions = [
        h.get("content", "").strip()
        for h in history
        if h.get("role") == "user" and h.get("content", "").strip()
    ]
    if not prev_user_questions:
        return question

    if not is_followup_query(question):
        return question

    # Dò ngược tìm câu hỏi chủ đề độc lập gần nhất (Anchor question)
    anchor_q = None
    for q in reversed(prev_user_questions):
        if not is_followup_query(q):
            anchor_q = q
            break

    # Nếu tất cả câu trước đều ngắn, dùng câu đầu tiên của phiên chat
    if not anchor_q:
        anchor_q = prev_user_questions[0]

    core_topic = extract_core_topic(anchor_q)

    # Làm sạch các liên từ đầu câu hỏi hiện tại
    clean_curr = re.sub(
        r"^(vậy|thế thì|vậy thì|thế còn|còn|cho em hỏi|cho tôi hỏi|dạ)\s*",
        "",
        question,
        flags=re.IGNORECASE,
    ).strip()

    contextualized = f"{core_topic} {clean_curr}"
    logger.info("Contextualized query from '%s' to '%s' (Anchor: '%s')", question, contextualized, anchor_q)
    return contextualized


def filter_irrelevant_contexts(
    question: str,
    contexts: List[Dict],
    rule_type: Optional[str] = None,
    max_retrieved: int = 4,
) -> List[Dict]:
    """Lọc bỏ các context rác, chéo chủ đề (cross-domain noise) làm loãng và gây mâu thuẫn cho LLM.

    Ví dụ:
      - Khi câu hỏi về 'Tốt nghiệp / Hạ bậc tốt nghiệp', các văn bản về 'Thư khen' hoặc 'Học bổng'
        thường có các điều kiện ngặt nghèo ('không được kỷ luật từ khiển trách trở lên', 'không thi lại lần 2').
        Nếu đưa vào ngữ cảnh, LLM sẽ bị nhầm lẫn giữa xét Thư khen và xét Tốt nghiệp!
      - Khi câu hỏi về 'Học bổng', loại trừ các văn bản về hạ bậc tốt nghiệp.
    """
    if not contexts:
        return []

    q_lower = question.lower()

    # 1. Nhận diện miền chủ đề chính
    is_graduation = (
        rule_type in ("graduation_downgrade", "graduation_classification")
        or any(k in q_lower for k in ["tốt nghiệp", "tot nghiep", "hạ bậc", "ha bac", "cấp bằng"])
    )
    is_academic_warning_or_gpa = (
        rule_type in ("academic_warning", "gpa_calculation")
        or any(k in q_lower for k in ["cảnh báo học vụ", "buộc thôi học", "điểm trung bình học kỳ", "đtbhk", "gpa", "tính gpa", "tính điểm", "hệ 4", "thang 4"])
    )
    is_scholarship = (
        rule_type == "scholarship_qualification"
        or any(k in q_lower for k in ["học bổng", "hoc bong", "suất học bổng"])
    )
    is_commendation = any(k in q_lower for k in ["thư khen", "thu khen", "khen thưởng học tập"])

    is_leave_of_absence = any(k in q_lower for k in [
        "bảo lưu", "bao luu", "nghỉ học tạm thời", "tạm dừng học", "thôi học", "nghi hoc tam thoi"
    ])

    # Xác định các từ khóa tên tài liệu cần loại trừ
    negative_doc_keywords: List[str] = []
    if (is_graduation or is_academic_warning_or_gpa) and not (is_scholarship or is_commendation):
        # Câu hỏi thuần về tốt nghiệp hoặc cảnh báo học vụ/GPA -> KHÔNG cho các văn bản thư khen, học bổng gây nhiễu
        negative_doc_keywords = [
            "thư khen", "thu_khen", "th_khen",
            "học bổng", "hoc_bong", "h_c_b_ng",
            "miễn giảm học phí", "hoc_phi",
        ]
    elif is_leave_of_absence and not (is_scholarship or is_commendation):
        # Câu hỏi về nghỉ học tạm thời / bảo lưu -> Loại trừ các văn bản học bổng, thư khen, ký túc xá gây nhiễu
        negative_doc_keywords = [
            "thư khen", "thu_khen", "th_khen",
            "học bổng", "hoc_bong", "h_c_b_ng",
            "miễn giảm học phí", "hoc_phi",
            "ký túc xá", "khen thưởng", "nội trú",
        ]
    elif is_scholarship and not (is_graduation or is_academic_warning_or_gpa):
        negative_doc_keywords = ["hạ bậc tốt nghiệp", "ha_bac", "tot_nghiep"]
    elif is_commendation and not (is_graduation or is_academic_warning_or_gpa):
        negative_doc_keywords = ["hạ bậc tốt nghiệp", "ha_bac", "tot_nghiep"]

    # Lọc bỏ các chunk thuộc tài liệu loại trừ
    filtered = []
    for c in contexts:
        source_name = str(c.get("metadata", {}).get("source", "")).lower()
        chunk_id = str(c.get("chunk_id", "")).lower()
        article_name = str(c.get("metadata", {}).get("article", "")).lower()

        is_negative = any(neg in source_name or neg in chunk_id or neg in article_name for neg in negative_doc_keywords)
        if not is_negative:
            filtered.append(c)
        else:
            logger.info("Filtered out cross-domain noise chunk: source='%s', article='%s', id='%s'", source_name, article_name, chunk_id)

    # Nếu lọc quá tay khiến không còn context nào, fallback về danh sách gốc
    if not filtered:
        filtered = contexts

    # Nếu là câu hỏi về nghỉ học tạm thời / bảo lưu, ưu tiên các chunk thuộc Điều 16 lên đầu
    if is_leave_of_absence:
        filtered.sort(
            key=lambda x: (
                0 if "16" in str(x.get("metadata", {}).get("article", "")) or "điều 16" in str(x.get("text", "")).lower() else 1
            )
        )

    return filtered[:max_retrieved]


def _ms_since(t0: float) -> int:
    return int((time.perf_counter() - t0) * 1000)


def _guard_log(guard, raw_answer: str) -> Dict:
    """Thông tin Rule Guard ghi vào debug log."""
    return {
        "action": guard.action,
        "verified": not guard.problems,
        "problems": guard.problems,
        "raw_answer": raw_answer,
    }


def rag_pipeline(
    question: str,
    use_rag: bool = True,
    use_finetuned: bool = False,
    top_k: Optional[int] = None,
    temperature: float = 0.3,
    config_path: str = "configs/config.yaml",
    history: Optional[List[Dict]] = None,
) -> Dict:
    """Pipeline tổng hợp: Retrieval → Prompt → Generation (hỗ trợ chat history).

    Hỗ trợ 4 configs thí nghiệm A/B/C/D:
        A: Base model, No RAG (baseline)
        B: Base model, RAG (đo hiệu quả RAG)
        C: Fine-tuned, No RAG (đo hiệu quả fine-tuning)
        D: Fine-tuned, RAG (full system)

    Args:
        question: Câu hỏi của sinh viên.
        use_rag: True để bật retrieval.
        use_finetuned: True để dùng fine-tuned model.
        top_k: Số chunks truy xuất (None = lấy từ config).
        temperature: Nhiệt độ generation.
        config_path: Đường dẫn config.yaml.
        history: Lịch sử hội thoại các lượt trước.

    Returns:
        Dict với kết quả và metadata.
    """
    start = time.time()

    config_label = CONFIG_MATRIX.get((use_rag, use_finetuned), "?")

    # Step 0: Conversational intent check (greetings, thanks, chitchat)
    direct_reply = check_conversational_intent(question)
    if direct_reply:
        elapsed_ms = int((time.time() - start) * 1000)
        return {
            "answer": direct_reply,
            "sources": [],
            "contexts": [],
            "config": config_label,
            "use_rag": use_rag,
            "use_finetuned": use_finetuned,
            "processing_time_ms": elapsed_ms,
        }

    # Step 0.5: Rule Engine — Tính toán xác định (Deterministic) cho câu hỏi có số liệu
    timings: Dict[str, int] = {}
    t_step = time.perf_counter()
    rule_fact: Optional[Dict] = None
    try:
        from src.backend.rule_engine import detect_calculation_intent, evaluate
        calc_intent = detect_calculation_intent(question)
        if calc_intent:
            rule_fact = evaluate(calc_intent)
            if rule_fact:
                logger.info(
                    "Rule Engine activated: type=%s, result=%s",
                    calc_intent["rule_type"],
                    rule_fact.get("explanation", "")[:100],
                )
    except Exception as e_rule:
        logger.warning("Rule Engine error (non-fatal, fallback to RAG): %s", e_rule)

    timings["rule_engine_ms"] = _ms_since(t_step)

    # Step 1: Retrieval (if RAG enabled)
    t_step = time.perf_counter()
    contexts = []
    if use_rag:
        search_query = contextualize_query(question, history)
        raw_contexts = retrieve_context(
            query=search_query,
            top_k=top_k,
            config_path=config_path,
        )
        rule_type_val = calc_intent.get("rule_type") if (rule_fact and calc_intent) else None
        max_retrieved = 4 if rule_fact else min(top_k or 5, 5)
        contexts = filter_irrelevant_contexts(
            question=question,
            contexts=raw_contexts,
            rule_type=rule_type_val,
            max_retrieved=max_retrieved,
        )
    timings["retrieval_ms"] = _ms_since(t_step)

    # Step 1.5: Rule Engine facts.
    #  - Dữ liệu đầu vào phi lý (is_anomaly): từ chối tất định, KHÔNG qua LLM.
    #  - Còn lại: facts được đưa vào prompt để LLM diễn giải; Rule Guard đối chiếu sau khi sinh.
    rule_context: Optional[Dict] = None
    if rule_fact and rule_fact.get("explanation"):
        rule_context = build_rule_context(rule_fact)
        if should_bypass_llm(rule_fact):
            rule_answer = rule_fact["explanation"]
            rule_sources = _build_rule_engine_sources(rule_fact)
            elapsed_ms = int((time.time() - start) * 1000)
            try:
                from src.backend.debug_logger import log_interaction
                log_interaction(
                    question=question,
                    ai_input_messages=[{"role": "user", "content": question}],
                    ai_output_text=rule_answer,
                    endpoint="/api/ask",
                    config_label=config_label,
                    model_name="rule_engine (input rejected)",
                    use_rag=use_rag,
                    use_finetuned=use_finetuned,
                    rule_fact=rule_fact,
                    contexts=[rule_context],
                    history=history,
                    elapsed_ms=elapsed_ms,
                )
            except Exception as e_log:
                logger.warning("Debug logger error: %s", e_log)

            return {
                "answer": rule_answer,
                "understood": rule_fact.get("understood"),
                "sources": rule_sources,
                "contexts": [rule_context],
                "config": config_label,
                "use_rag": use_rag,
                "use_finetuned": use_finetuned,
                "processing_time_ms": elapsed_ms,
            }
        contexts = [rule_context] + contexts

    cfg_path = _resolve_config_path(config_path)
    cfg = load_config(str(cfg_path))
    model_name = (
        cfg.get("model", {}).get("ollama_finetuned_model", "qwen2.5-tdtu")
        if use_finetuned else
        cfg.get("model", {}).get("ollama_model", "qwen2.5:7b")
    )
    effective_use_rag = use_rag or (rule_fact is not None)
    cfg_max_tokens = int(cfg.get("model", {}).get("max_new_tokens", 1024))
    ai_messages = build_chat_messages(
        question=question,
        contexts=contexts if effective_use_rag else None,
        use_rag=effective_use_rag,
        history=history,
        max_prompt_tokens=_prompt_token_budget(cfg, cfg_max_tokens),
    )

    # Step 2: Generation (with history)
    t_step = time.perf_counter()
    answer = generate_answer(
        question=question,
        contexts=contexts,
        use_rag=effective_use_rag,
        use_finetuned=use_finetuned,
        max_new_tokens=cfg_max_tokens,
        temperature=temperature,
        config_path=config_path,
        history=history,
    )
    timings["generation_ms"] = _ms_since(t_step)

    # Step 2.5: Rule Guard — kiểm tra im lặng; chỉ thay thế khi LLM sai kết luận
    if rule_fact and rule_context:
        t_step = time.perf_counter()
        guard = apply_rule_guard(answer, rule_fact)
        rule_fact = {**rule_fact, "llm_guard": _guard_log(guard, answer)}
        answer = guard.answer
        timings["guard_ms"] = _ms_since(t_step)

    # Step 3: Extract sources
    import urllib.parse

    sources = []
    for c in contexts:
        meta = c.get("metadata", {})
        doc_name = meta.get("source", "N/A")
        text = c.get("text", "")
        if meta.get("chunk_type") == "rule_engine":
            rule_t = meta.get("chunk_id", "").replace("rule_engine_", "")
            sources.extend(_build_rule_engine_sources({"rule_type": rule_t, "explanation": text}))
            continue

        page = meta.get("page", 0)
        if not page and doc_name != "N/A":
            page = find_page_in_pdf(doc_name, text)

        pdf_url = f"/api/documents/raw/{urllib.parse.quote(doc_name)}" if doc_name != "N/A" else ""

        sources.append({
            "document": doc_name,
            "article": meta.get("article", ""),
            "clause": meta.get("clause", ""),
            "chunk_id": meta.get("chunk_id", ""),
            "relevance_score": c.get("score", 0.0),
            "text": text,
            "page": page,
            "pdf_url": pdf_url,
        })

    elapsed_ms = int((time.time() - start) * 1000)

    # Ghi nhận Debug Log toàn bộ Input và Output của AI
    try:
        from src.backend.debug_logger import log_interaction
        log_interaction(
            question=question,
            ai_input_messages=ai_messages,
            ai_output_text=answer,
            endpoint="/api/ask",
            config_label=config_label,
            model_name=model_name,
            use_rag=use_rag,
            use_finetuned=use_finetuned,
            rule_fact=rule_fact,
            contexts=contexts,
            history=history,
            elapsed_ms=elapsed_ms,
        )
    except Exception as e_log:
        logger.warning("Debug logger error: %s", e_log)

    result = {
        "answer": answer,
        "sources": sources,
        "contexts": contexts,
        "config": config_label,
        "use_rag": use_rag,
        "use_finetuned": use_finetuned,
        "processing_time_ms": elapsed_ms,
        "timings_ms": timings,
        "understood": rule_fact.get("understood") if rule_fact else None,
    }

    logger.info(
        "rag_pipeline: config=%s, sources=%d, time=%dms, timings=%s",
        config_label, len(sources), elapsed_ms, timings,
    )

    return result


def rag_pipeline_stream(
    question: str,
    use_rag: bool = True,
    use_finetuned: bool = False,
    top_k: Optional[int] = None,
    temperature: float = 0.3,
    config_path: str = "configs/config.yaml",
    history: Optional[List[Dict]] = None,
):
    """Generator cho RAG Pipeline ở chế độ streaming (hỗ trợ chat history).

    Phát các event dạng dict:
    - {"type": "meta", "config": config_label, "sources": [...]}
    - {"type": "delta", "content": "..."}
    - {"type": "done", "processing_time_ms": int}
    """
    import urllib.parse
    start = time.time()
    config_label = CONFIG_MATRIX.get((use_rag, use_finetuned), "?")

    # Step 0: Conversational intent
    direct_reply = check_conversational_intent(question)
    if direct_reply:
        yield {"type": "meta", "config": config_label, "sources": []}
        # Stream out words smoothly
        for word in direct_reply.split(" "):
            yield {"type": "delta", "content": word + " "}
            time.sleep(0.015)
        elapsed_ms = int((time.time() - start) * 1000)
        yield {"type": "done", "processing_time_ms": elapsed_ms}
        return

    # Step 0.5: Rule Engine — Tính toán xác định
    timings: Dict[str, int] = {}
    t_step = time.perf_counter()
    rule_fact: Optional[Dict] = None
    try:
        from src.backend.rule_engine import detect_calculation_intent, evaluate
        calc_intent = detect_calculation_intent(question)
        if calc_intent:
            rule_fact = evaluate(calc_intent)
            if rule_fact:
                logger.info("Rule Engine (stream): type=%s", calc_intent["rule_type"])
    except Exception as e_rule:
        logger.warning("Rule Engine error in stream (non-fatal): %s", e_rule)

    timings["rule_engine_ms"] = _ms_since(t_step)

    # Step 1: Retrieval (if RAG enabled, contextualized with history)
    t_step = time.perf_counter()
    contexts = []
    if use_rag:
        search_query = contextualize_query(question, history)
        raw_contexts = retrieve_context(
            query=search_query,
            top_k=top_k,
            config_path=config_path,
        )
        rule_type_val = calc_intent.get("rule_type") if (rule_fact and calc_intent) else None
        max_retrieved = 4 if rule_fact else min(top_k or 5, 5)
        contexts = filter_irrelevant_contexts(
            question=question,
            contexts=raw_contexts,
            rule_type=rule_type_val,
            max_retrieved=max_retrieved,
        )
    timings["retrieval_ms"] = _ms_since(t_step)

    # Step 1.5: Rule Engine facts.
    #  - Dữ liệu đầu vào phi lý (is_anomaly): từ chối tất định, KHÔNG qua LLM.
    #  - Còn lại: facts được đưa vào prompt để LLM diễn giải; Rule Guard đối chiếu sau khi stream xong.
    rule_context: Optional[Dict] = None
    if rule_fact and rule_fact.get("explanation"):
        rule_context = build_rule_context(rule_fact)
        if should_bypass_llm(rule_fact):
            rule_answer = rule_fact["explanation"]
            rule_sources = _build_rule_engine_sources(rule_fact)
            yield {"type": "meta", "config": config_label, "sources": rule_sources, "understood": rule_fact.get("understood")}
            words = rule_answer.split(" ")
            for i, word in enumerate(words):
                suffix = " " if i < len(words) - 1 else ""
                yield {"type": "delta", "content": word + suffix}
                time.sleep(0.012)
            elapsed_ms = int((time.time() - start) * 1000)
            try:
                from src.backend.debug_logger import log_interaction
                log_interaction(
                    question=question,
                    ai_input_messages=[{"role": "user", "content": question}],
                    ai_output_text=rule_answer,
                    endpoint="/api/ask/stream",
                    config_label=config_label,
                    model_name="rule_engine (input rejected)",
                    use_rag=use_rag,
                    use_finetuned=use_finetuned,
                    rule_fact=rule_fact,
                    contexts=[rule_context],
                    history=history,
                    elapsed_ms=elapsed_ms,
                )
            except Exception as e_log:
                logger.warning("Debug logger error in stream: %s", e_log)

            yield {"type": "done", "processing_time_ms": elapsed_ms}
            return
        contexts = [rule_context] + contexts

    # Format sources with page and PDF URL
    sources = []
    for c in contexts:
        meta = c.get("metadata", {})
        doc_name = meta.get("source", "N/A")
        text = c.get("text", "")
        if meta.get("chunk_type") == "rule_engine":
            rule_t = meta.get("chunk_id", "").replace("rule_engine_", "")
            sources.extend(_build_rule_engine_sources({"rule_type": rule_t, "explanation": text}))
            continue

        page = meta.get("page", 0)
        if not page and doc_name != "N/A":
            page = find_page_in_pdf(doc_name, text)

        pdf_url = f"/api/documents/raw/{urllib.parse.quote(doc_name)}" if doc_name != "N/A" else ""

        sources.append({
            "document": doc_name,
            "article": meta.get("article", ""),
            "clause": meta.get("clause", ""),
            "chunk_id": meta.get("chunk_id", ""),
            "relevance_score": c.get("score", 0.0),
            "text": text,
            "page": page,
            "pdf_url": pdf_url,
        })

    # Gửi ngay event meta chứa citations & config để UI hiển thị trước
    yield {
        "type": "meta",
        "config": config_label,
        "sources": sources,
        "understood": rule_fact.get("understood") if rule_fact else None,
    }

    # Step 2: Build chat messages (including history)
    effective_use_rag = use_rag or (rule_fact is not None)
    cfg_path = _resolve_config_path(config_path)
    cfg = load_config(str(cfg_path))
    provider = cfg.get("model", {}).get("llm_provider", "ollama")
    messages = build_chat_messages(
        question=question,
        contexts=contexts if effective_use_rag else None,
        use_rag=effective_use_rag,
        history=history,
        max_prompt_tokens=_prompt_token_budget(
            cfg, int(cfg.get("model", {}).get("max_new_tokens", 1024))
        ),
    )

    if provider == "ollama":
        if use_finetuned:
            ollama_model = cfg.get("model", {}).get("ollama_finetuned_model", "qwen2.5-tdtu")
        else:
            ollama_model = cfg.get("model", {}).get("ollama_model", "qwen2.5:7b")
        ollama_base_url = cfg.get("model", {}).get("ollama_base_url", "http://localhost:11434")
        ollama_timeout = float(cfg.get("model", {}).get("ollama_timeout", 180))

        # Nếu model fine-tuned chưa được kéo/tạo trong Ollama, tự động fallback sang model nền có sẵn
        if not _is_ollama_available(ollama_base_url, ollama_model):
            base_model_name = cfg.get("model", {}).get("ollama_model", "qwen2.5:7b")
            if _is_ollama_available(ollama_base_url, base_model_name):
                logger.info("Model '%s' không có trong Ollama. Tự động chuyển sang model nền '%s'", ollama_model, base_model_name)
                ollama_model = base_model_name

        if _is_ollama_available(ollama_base_url, ollama_model):
            streamed_tokens = []
            try:
                cfg_max_tokens = int(cfg.get("model", {}).get("max_new_tokens", 1024))
                t_step = time.perf_counter()
                for token in _stream_with_ollama(
                    messages=messages,
                    model=ollama_model,
                    base_url=ollama_base_url,
                    temperature=temperature,
                    top_p=0.9,
                    max_new_tokens=cfg_max_tokens,
                    timeout=ollama_timeout,
                ):
                    if not streamed_tokens:
                        timings["first_token_ms"] = _ms_since(t_step)
                    streamed_tokens.append(token)
                    yield {"type": "delta", "content": token}
                timings["generation_ms"] = _ms_since(t_step)
            except Exception as e:
                if not streamed_tokens:
                    logger.warning("Streaming with Ollama failed (%s), falling back to static generation", e)
                else:
                    # Đã gửi một phần cho UI: KHÔNG sinh lại từ đầu (tránh câu trả lời bị lặp đôi)
                    logger.warning("Streaming with Ollama interrupted after %d tokens (%s)", len(streamed_tokens), e)

            if streamed_tokens:
                streamed_answer = "".join(streamed_tokens)
                final_answer = streamed_answer

                # Rule Guard: kiểm tra im lặng sau khi stream xong
                if rule_fact and rule_context:
                    t_step = time.perf_counter()
                    guard = apply_rule_guard(streamed_answer, rule_fact)
                    rule_fact = {**rule_fact, "llm_guard": _guard_log(guard, streamed_answer)}
                    final_answer = guard.answer
                    if guard.action == "append":
                        yield {"type": "delta", "content": guard.addition}
                    elif guard.action == "replace":
                        yield {"type": "replace", "content": guard.answer}
                    timings["guard_ms"] = _ms_since(t_step)

                elapsed_ms = int((time.time() - start) * 1000)
                logger.info("rag_pipeline_stream: time=%dms, timings=%s", elapsed_ms, timings)

                # Ghi nhận Debug Log
                try:
                    from src.backend.debug_logger import log_interaction
                    log_interaction(
                        question=question,
                        ai_input_messages=messages,
                        ai_output_text=final_answer,
                        endpoint="/api/ask/stream",
                        config_label=config_label,
                        model_name=ollama_model,
                        use_rag=use_rag,
                        use_finetuned=use_finetuned,
                        rule_fact=rule_fact,
                        contexts=contexts,
                        history=history,
                        elapsed_ms=elapsed_ms,
                    )
                except Exception as e_log:
                    logger.warning("Debug logger error in stream: %s", e_log)

                yield {"type": "done", "processing_time_ms": elapsed_ms, "timings_ms": timings}
                return

    # Fallback nếu không stream được qua Ollama
    t_step = time.perf_counter()
    static_answer = generate_answer(
        question=question,
        contexts=contexts,
        use_rag=effective_use_rag,
        use_finetuned=use_finetuned,
        temperature=temperature,
        config_path=config_path,
        history=history,
    )
    timings["generation_ms"] = _ms_since(t_step)
    if rule_fact and rule_context:
        guard = apply_rule_guard(static_answer, rule_fact)
        rule_fact = {**rule_fact, "llm_guard": _guard_log(guard, static_answer)}
        static_answer = guard.answer
    yield {"type": "delta", "content": static_answer}
    elapsed_ms = int((time.time() - start) * 1000)

    try:
        from src.backend.debug_logger import log_interaction
        log_interaction(
            question=question,
            ai_input_messages=messages,
            ai_output_text=static_answer,
            endpoint="/api/ask/stream (fallback)",
            config_label=config_label,
            model_name=provider,
            use_rag=use_rag,
            use_finetuned=use_finetuned,
            rule_fact=rule_fact,
            contexts=contexts,
            history=history,
            elapsed_ms=elapsed_ms,
        )
    except Exception as e_log:
        logger.warning("Debug logger error in stream fallback: %s", e_log)

    yield {"type": "done", "processing_time_ms": elapsed_ms, "timings_ms": timings}

