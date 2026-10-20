"""Script chạy toàn bộ Data Pipeline: PDF → Chunks → Embeddings → ChromaDB.

Usage:
    python -m scripts.run_pipeline
    python -m scripts.run_pipeline --raw-dir data/raw --config configs/config.yaml

Quy trình:
    1. Đọc tất cả file PDF trong data/raw/
    2. Trích xuất text và cắt thành chunks (ưu tiên Điều/Khoản, fallback fixed-size)
    3. Loại bỏ chunks trùng lặp
    4. Encode chunks thành vector embeddings
    5. Lưu vào ChromaDB (persistent)
"""

import argparse
import logging
import sys
import time
from pathlib import Path

# Thêm project root vào sys.path để import được src.*
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.common.io_utils import load_config
from src.data_pipeline.parser import process_all_pdfs
from src.data_pipeline.embedder import build_vector_store

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("run_pipeline")


def main():
    parser = argparse.ArgumentParser(
        description="Chạy toàn bộ Data Pipeline: PDF → Chunks → Vector Store"
    )
    parser.add_argument(
        "--raw-dir",
        default=None,
        help="Thư mục chứa file PDF gốc (mặc định: lấy từ config.yaml)",
    )
    parser.add_argument(
        "--config",
        default="configs/config.yaml",
        help="Đường dẫn file config.yaml",
    )
    parser.add_argument(
        "--skip-embedding",
        action="store_true",
        help="Chỉ chạy bước parsing + chunking, bỏ qua embedding",
    )
    parser.add_argument(
        "--ocr-dir",
        default="data/processed/ocr",
        help="Thư mục kết quả OCR cho PDF scan (sinh bởi notebooks/05_ocr_scanned_pdfs.ipynb)",
    )
    parser.add_argument(
        "--min-ocr-conf",
        type=float,
        default=80.0,
        help="Bỏ trang OCR có độ tin cậy thấp hơn ngưỡng này (mặc định 80); trang đã sửa tay đặt \"verified\": true để giữ lại",
    )
    parser.add_argument(
        "--allow-missing",
        action="store_true",
        help="Vẫn ghi chunks.json khi có PDF không xử lý được (mặc định: dừng lại)",
    )
    args = parser.parse_args()

    # Load config
    config = load_config(args.config)
    raw_dir = args.raw_dir or config.get("data", {}).get("raw_dir", "data/raw")
    processed_dir = config.get("data", {}).get("processed_dir", "data/processed")
    vector_store_dir = config.get("data", {}).get("vector_store_dir", "data/vector_store")
    chunks_path = f"{processed_dir}/chunks.json"

    logger.info("=" * 60)
    logger.info("🚀 TDTU Student Assistant — Data Pipeline")
    logger.info("=" * 60)
    logger.info(f"  📁 Raw PDF dir:     {raw_dir}")
    logger.info(f"  📁 Output chunks:   {chunks_path}")
    logger.info(f"  📁 Vector store:    {vector_store_dir}")
    logger.info(f"  🤖 Embedding model: {config.get('model', {}).get('embedding_name', 'N/A')}")
    logger.info("")

    start_time = time.time()

    # ──────────────────────────────────────────────
    # Bước 1: PDF → Chunks
    # ──────────────────────────────────────────────
    logger.info("━" * 40)
    logger.info("📄 BƯỚC 1: Trích xuất PDF → Chunks")
    logger.info("━" * 40)

    try:
        chunks = process_all_pdfs(
            raw_dir=raw_dir,
            output_path=chunks_path,
            config_path=args.config,
            ocr_dir=args.ocr_dir,
            allow_missing=args.allow_missing,
            min_ocr_conf=args.min_ocr_conf,
        )
    except RuntimeError as e:
        logger.error(f"❌ {e}")
        sys.exit(1)

    if not chunks:
        logger.error("❌ Không có chunks nào được tạo. Kiểm tra lại file PDF trong data/raw/")
        sys.exit(1)

    # Thống kê chunks
    semantic_count = sum(1 for c in chunks if c.get("metadata", {}).get("chunk_type") == "semantic")
    fixed_count = sum(1 for c in chunks if c.get("metadata", {}).get("chunk_type") == "fixed_size")
    avg_length = sum(len(c["text"]) for c in chunks) / len(chunks) if chunks else 0

    logger.info(f"\n📊 Thống kê chunks:")
    logger.info(f"  Tổng chunks:        {len(chunks)}")
    logger.info(f"  Semantic chunks:    {semantic_count}")
    logger.info(f"  Fixed-size chunks:  {fixed_count}")
    logger.info(f"  Avg length:         {avg_length:.0f} ký tự")

    if args.skip_embedding:
        logger.info("\n⏭️ Bỏ qua bước embedding (--skip-embedding)")
        elapsed = time.time() - start_time
        logger.info(f"\n⏱️ Tổng thời gian: {elapsed:.1f}s")
        return

    # ──────────────────────────────────────────────
    # Bước 2: Chunks → Embeddings → ChromaDB
    # ──────────────────────────────────────────────
    logger.info("\n" + "━" * 40)
    logger.info("🧠 BƯỚC 2: Tạo Embeddings → Lưu ChromaDB")
    logger.info("━" * 40)

    collection = build_vector_store(
        chunks_path=chunks_path,
        vector_store_dir=vector_store_dir,
        config_path=args.config,
    )

    elapsed = time.time() - start_time

    logger.info(f"\n{'=' * 60}")
    logger.info(f"🎉 PIPELINE HOÀN TẤT!")
    logger.info(f"  📊 {collection.count()} documents trong ChromaDB")
    logger.info(f"  ⏱️ Tổng thời gian: {elapsed:.1f}s")
    logger.info(f"{'=' * 60}")


if __name__ == "__main__":
    main()
