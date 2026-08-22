"""Data pipeline module for processing PDF regulations and embedding generation.

Modules:
- parser: Trích xuất text từ PDF và cắt thành chunks (semantic + fixed-size)
- embedder: Tạo vector embeddings và lưu vào ChromaDB
"""

from src.data_pipeline.parser import (
    chunk_by_article,
    chunk_by_size,
    parse_pdf,
    parse_pdf_by_page,
    process_all_pdfs,
    smart_chunk,
)
from src.data_pipeline.embedder import (
    build_vector_store,
    generate_embeddings,
    load_embedding_model,
    load_vector_store,
    save_to_vector_store,
)
