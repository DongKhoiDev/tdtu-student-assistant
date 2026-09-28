import sys, os
sys.path.insert(0, os.getcwd())

from src.backend.rag_core import retrieve_context

queries = [
    "Điều kiện nhận học bổng khuyến khích học tập loại Xuất sắc",
    "Quy định 2793 về kiểm tra đánh giá trực tuyến",
    "Chuẩn đầu ra tiếng Anh TOEIC đối với sinh viên đại học"
]

print("\n" + "=" * 80)
print("SO SÁNH THỰC TẾ: PURE DENSE (VECTOR SEARCH) VS HYBRID SEARCH (BM25 + DENSE + RRF)")
print("=" * 80)

for q in queries:
    print(f"\n[QUERY]: '{q}'\n")
    
    # 1. Pure Dense Search
    dense_results = retrieve_context(q, top_k=2, use_hybrid=False)
    print("  --- 1. PURE DENSE (ChromaDB + bkai-bi-encoder) ---")
    for i, r in enumerate(dense_results, 1):
        meta = r.get("metadata", {})
        print(f"      [{i}] Score: {r.get('score'):.4f} | File: {meta.get('source')} | Article: {meta.get('article', 'N/A')}")
        
    # 2. Hybrid Search (RRF)
    hybrid_results = retrieve_context(q, top_k=2, use_hybrid=True)
    print("  --- 2. HYBRID SEARCH (BM25Okapi + ChromaDB + RRF) ---")
    for i, r in enumerate(hybrid_results, 1):
        meta = r.get("metadata", {})
        print(f"      [{i}] Score: {r.get('score'):.4f} | File: {meta.get('source')} | Article: {meta.get('article', 'N/A')}")

print("\n" + "=" * 80 + "\n")
