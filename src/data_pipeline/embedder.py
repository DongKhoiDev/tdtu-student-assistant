"""Logic biến văn bản thành vector embeddings và lưu vào ChromaDB.

Sử dụng:
- `sentence-transformers` (vietnamese-bi-encoder) để tạo embeddings
- `chromadb` (persistent mode) để lưu trữ vectors

Quy trình:
1. Load chunks từ chunks.json
2. Encode text → vector embeddings
3. Lưu vào ChromaDB collection (idempotent — chạy lại không duplicate)
"""

import json
import logging
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

from src.common.io_utils import load_chunks, load_config

logger = logging.getLogger(__name__)

# Tên collection mặc định trong ChromaDB
DEFAULT_COLLECTION_NAME = "tdtu_regulations"


# ============================================================
# 1. Embedding Generation
# ============================================================

def load_embedding_model(
    model_name: str = "bkai-foundation-models/vietnamese-bi-encoder",
) -> SentenceTransformer:
    """Load mô hình embedding.

    Args:
        model_name: Tên model trên HuggingFace hoặc đường dẫn local.

    Returns:
        SentenceTransformer model đã load.
    """
    logger.info(f"Đang load embedding model: {model_name}")
    model = SentenceTransformer(model_name)
    logger.info(f"✅ Đã load model. Dimension: {model.get_sentence_embedding_dimension()}")
    return model


def generate_embeddings(
    chunks: list[dict],
    model: SentenceTransformer | None = None,
    model_name: str = "bkai-foundation-models/vietnamese-bi-encoder",
    batch_size: int = 32,
) -> list[list[float]]:
    """Tạo vector embeddings cho danh sách chunks.

    Args:
        chunks: List[dict] các chunk, mỗi chunk phải có key "text".
        model: SentenceTransformer model đã load (tùy chọn, sẽ tự load nếu None).
        model_name: Tên model nếu cần tự load.
        batch_size: Số chunks encode cùng lúc (giảm nếu thiếu RAM/VRAM).

    Returns:
        List[list[float]] embeddings tương ứng với từng chunk.
    """
    if model is None:
        model = load_embedding_model(model_name)

    texts = [chunk["text"] for chunk in chunks]

    logger.info(f"Đang encode {len(texts)} chunks (batch_size={batch_size})...")
    embeddings = model.encode(
        texts,
        show_progress_bar=True,
        batch_size=batch_size,
        convert_to_numpy=True,
    )

    # Chuyển numpy array → list[list[float]] cho ChromaDB
    embeddings_list = embeddings.tolist()

    logger.info(f"✅ Đã tạo {len(embeddings_list)} embeddings (dim={len(embeddings_list[0])})")
    return embeddings_list


# ============================================================
# 2. ChromaDB Vector Store
# ============================================================

def get_chroma_client(
    vector_store_dir: str = "data/vector_store",
) -> chromadb.ClientAPI:
    """Tạo ChromaDB client ở chế độ persistent.

    Args:
        vector_store_dir: Thư mục lưu trữ ChromaDB.

    Returns:
        ChromaDB PersistentClient.
    """
    Path(vector_store_dir).mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=vector_store_dir)
    logger.info(f"ChromaDB client initialized tại '{vector_store_dir}'")
    return client


def save_to_vector_store(
    chunks: list[dict],
    embeddings: list[list[float]],
    vector_store_dir: str = "data/vector_store",
    collection_name: str = DEFAULT_COLLECTION_NAME,
) -> chromadb.Collection:
    """Lưu vector embeddings và metadata vào ChromaDB.

    Idempotent: Nếu collection đã tồn tại, sẽ xóa và tạo lại
    để tránh duplicate khi chạy lại pipeline.

    Args:
        chunks: List[dict] các chunk (cần keys: chunk_id, text, source, page, metadata).
        embeddings: List embeddings tương ứng với chunks.
        vector_store_dir: Thư mục lưu ChromaDB.
        collection_name: Tên collection.

    Returns:
        ChromaDB Collection đã được lưu.
    """
    if len(chunks) != len(embeddings):
        raise ValueError(
            f"Số lượng chunks ({len(chunks)}) và embeddings ({len(embeddings)}) không khớp!"
        )

    client = get_chroma_client(vector_store_dir)

    # Xóa collection cũ nếu tồn tại (idempotent)
    existing_collections = [c.name for c in client.list_collections()]
    if collection_name in existing_collections:
        logger.warning(f"Collection '{collection_name}' đã tồn tại. Xóa và tạo lại...")
        client.delete_collection(collection_name)

    collection = client.create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},  # Dùng cosine similarity
    )

    # Chuẩn bị dữ liệu cho ChromaDB
    ids: list[str] = []
    documents: list[str] = []
    metadatas: list[dict] = []

    for chunk in chunks:
        ids.append(chunk["chunk_id"])
        documents.append(chunk["text"])

        # Flatten metadata cho ChromaDB (ChromaDB chỉ hỗ trợ flat dict)
        meta = {
            "chunk_id": chunk["chunk_id"],
            "source": chunk.get("source", "unknown"),
            "page": chunk.get("page", 0),
        }
        # Merge nested metadata nếu có
        if "metadata" in chunk and isinstance(chunk["metadata"], dict):
            for key, value in chunk["metadata"].items():
                meta[key] = str(value) if value else ""

        metadatas.append(meta)

    # ChromaDB giới hạn batch size, nên chia nhỏ
    batch_size = 500
    total = len(ids)

    for start in range(0, total, batch_size):
        end = min(start + batch_size, total)
        collection.add(
            ids=ids[start:end],
            embeddings=embeddings[start:end],
            documents=documents[start:end],
            metadatas=metadatas[start:end],
        )
        logger.info(f"  Đã lưu batch {start + 1}–{end}/{total}")

    logger.info(f"✅ Đã lưu {total} chunks vào collection '{collection_name}'")
    return collection


def load_vector_store(
    vector_store_dir: str = "data/vector_store",
    collection_name: str = DEFAULT_COLLECTION_NAME,
) -> chromadb.Collection:
    """Load ChromaDB collection đã tạo.

    Args:
        vector_store_dir: Thư mục chứa ChromaDB data.
        collection_name: Tên collection cần load.

    Returns:
        ChromaDB Collection.

    Raises:
        ValueError: Nếu collection không tồn tại.
    """
    client = get_chroma_client(vector_store_dir)

    existing_collections = [c.name for c in client.list_collections()]
    if collection_name not in existing_collections:
        raise ValueError(
            f"Collection '{collection_name}' không tồn tại trong '{vector_store_dir}'. "
            "Chạy pipeline tạo vector store trước."
        )

    collection = client.get_collection(name=collection_name)
    count = collection.count()
    logger.info(f"✅ Đã load collection '{collection_name}' ({count} documents)")
    return collection


# ============================================================
# 3. Pipeline tổng hợp
# ============================================================

def build_vector_store(
    chunks_path: str = "data/processed/chunks.json",
    vector_store_dir: str = "data/vector_store",
    config_path: str = "configs/config.yaml",
    collection_name: str = DEFAULT_COLLECTION_NAME,
) -> chromadb.Collection:
    """Pipeline tổng hợp: Load chunks → Encode → Lưu vào ChromaDB.

    Args:
        chunks_path: Đường dẫn tới file chunks.json.
        vector_store_dir: Thư mục output ChromaDB.
        config_path: Đường dẫn file config.yaml.
        collection_name: Tên collection trong ChromaDB.

    Returns:
        ChromaDB Collection đã được tạo.
    """
    # Load config
    config = load_config(config_path)
    embedding_model_name = config.get("model", {}).get(
        "embedding_name", "bkai-foundation-models/vietnamese-bi-encoder"
    )

    # Load chunks (với dedup)
    logger.info(f"Loading chunks từ '{chunks_path}'...")
    chunks = load_chunks(chunks_path, deduplicate=True, min_length=30)
    logger.info(f"Loaded {len(chunks)} chunks (sau dedup)")

    if not chunks:
        raise ValueError(f"Không có chunks nào trong '{chunks_path}'!")

    # Generate embeddings
    model = load_embedding_model(embedding_model_name)
    embeddings = generate_embeddings(chunks, model=model)

    # Giải phóng model khỏi memory (quan trọng trên Colab/thiếu RAM)
    del model
    logger.info("Đã giải phóng embedding model khỏi memory")

    # Lưu vào ChromaDB
    collection = save_to_vector_store(
        chunks=chunks,
        embeddings=embeddings,
        vector_store_dir=vector_store_dir,
        collection_name=collection_name,
    )

    return collection
