import sys, os
import time

sys.path.insert(0, os.getcwd())

from src.backend.rag_core import rag_pipeline

scenarios = [
    {
        "id": "Tình huống 1 (Xét học bổng theo ĐTB & ĐRL)",
        "question": "Em được điểm rèn luyện 85, điểm trung bình tích lũy 8.2 thì có được học bổng khuyến khích học tập không và loại gì?"
    },
    {
        "id": "Tình huống 2 (Hoãn thi / Vắng thi có lý do)",
        "question": "Theo quy chế đào tạo, nếu bị ốm đột xuất trong ngày thi kết thúc môn học thì sinh viên cần làm thủ tục hoãn thi trong vòng bao lâu và nộp giấy tờ gì?"
    },
    {
        "id": "Tình huống 3 (Điều kiện đăng ký Khóa luận tốt nghiệp)",
        "question": "Sinh viên muốn đăng ký làm Khóa luận tốt nghiệp thì cần thỏa mãn những điều kiện gì về tín chỉ và chứng chỉ?"
    }
]

print("=" * 80)
print("TEST THỰC TẾ CÁC TÌNH HUỐNG SINH VIÊN (CONFIG D: FINE-TUNED + HYBRID RAG)")
print("=" * 80)

for s in scenarios:
    print(f"\n▶ {s['id']}")
    print(f"  Câu hỏi: \"{s['question']}\"")
    t0 = time.time()
    result = rag_pipeline(
        question=s["question"],
        use_rag=True,
        use_finetuned=True,
        top_k=3,
        temperature=0.3
    )
    elapsed = time.time() - t0
    
    print(f"\n  ⏱ Thời gian xử lý: {elapsed:.2f}s | Config: {result.get('config')}")
    print("  📚 Nguồn tài liệu truy xuất (BM25 + Dense RRF):")
    for idx, src in enumerate(result.get("sources", []), 1):
        score = src.get("relevance_score", 0.0)
        doc = src.get("document", "N/A")
        art = src.get("article", "")
        page = src.get("page", 0)
        art_str = f" | {art}" if art else ""
        page_str = f" (Trang {page})" if page else ""
        print(f"    [{idx}] Score: {score:.4f} | {doc}{art_str}{page_str}")
        
    print("\n  💬 Câu trả lời của AI:")
    print("  " + "-" * 70)
    for line in result.get("answer", "").split("\n"):
        print(f"  {line}")
    print("  " + "-" * 70 + "\n")
