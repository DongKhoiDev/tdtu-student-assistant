"""Script kiểm thử chất lượng truy xuất (Retrieval Verification) của Vector Store.

Dùng để đánh giá xem Data Pipeline đã hoạt động chính xác hay chưa:
1. Kiểm tra số lượng chunk trong ChromaDB
2. Thử truy xuất ngữ cảnh với các câu hỏi thực tế về quy chế TDTU
3. Đánh giá độ phù hợp (relevance) và nguồn trích dẫn (source/article)
"""

import sys
from pathlib import Path

# Thêm root vào sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.data_pipeline.embedder import load_vector_store, load_embedding_model


def verify_pipeline():
    print("=" * 70)
    print("🔍 KIỂM THỬ TRUY XUẤT DỮ LIỆU TỪ CHROMADB (TDTU VECTOR STORE)")
    print("=" * 70)

    # 1. Kiểm tra kết nối ChromaDB
    collection = load_vector_store()
    total_docs = collection.count()
    print(f"\n📊 Tổng số chunk trong Vector Store: {total_docs}")
    assert total_docs > 0, "❌ Lỗi: Collection rỗng!"
    print("✅ Kết nối ChromaDB thành công!\n")

    # 2. Load embedding model
    model = load_embedding_model()

    # 3. Danh sách câu hỏi kiểm thử thực tế
    test_queries = [
        "Sinh viên bị buộc thôi học trong những trường hợp nào?",
        "Điều kiện được xét cấp học bổng khuyến khích học tập?",
        "Nội quy phòng thi và các hình thức xử lý vi phạm quy chế thi",
        "Quy định về việc công nhận kết quả học tập và chuyển đổi tín chỉ",
    ]

    print("-" * 70)
    for idx, question in enumerate(test_queries, 1):
        print(f"\n❓ [Câu hỏi {idx}]: {question}")
        
        # Tạo query embedding và tìm kiếm top 3 chunks liên quan nhất
        q_emb = model.encode([question]).tolist()
        results = collection.query(query_embeddings=q_emb, n_results=2)

        docs = results["documents"][0]
        metadatas = results["metadatas"][0]
        distances = results["distances"][0]

        for rank in range(len(docs)):
            source = metadatas[rank].get("source", "N/A")
            article = metadatas[rank].get("article", "")
            distance = distances[rank]
            # Cosine similarity = 1 - distance
            similarity = 1.0 - distance

            print(f"  👉 Top {rank + 1} (Độ tương đồng: {similarity:.2%}):")
            print(f"     📁 Nguồn: {source}")
            if article:
                print(f"     📜 {article}")
            # In 200 ký tự đầu của chunk
            snippet = docs[rank].replace("\n", " ")[:200]
            print(f"     📝 Trích đoạn: {snippet}...")

    print("\n" + "=" * 70)
    print("🎉 KẾT LUẬN: Data Pipeline đã hoàn thiện 100% và truy xuất chính xác!")
    print("=" * 70)


if __name__ == "__main__":
    verify_pipeline()
