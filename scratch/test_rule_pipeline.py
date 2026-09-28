import sys, os, time
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.getcwd())

import httpx

# Wait for server
for i in range(5):
    try:
        r = httpx.get('http://127.0.0.1:8000/api/health', timeout=5.0)
        if r.status_code == 200:
            print('Server OK:', r.json())
            break
    except Exception:
        time.sleep(2)

print('\n' + '=' * 70)
print('TEST: Rule Engine + RAG + LLM Pipeline (Tình huống học bổng)')
print('=' * 70)

payload = {
    "question": "Em được điểm rèn luyện 85, điểm trung bình tích lũy 8.2 thì có được học bổng khuyến khích học tập không và loại gì?",
    "use_rag": True,
    "use_finetuned": True,
    "top_k": 3,
    "temperature": 0.3,
}
t0 = time.time()
resp = httpx.post('http://127.0.0.1:8000/api/ask', json=payload, timeout=120.0)
elapsed = time.time() - t0
data = resp.json()

print(f"Config: {data.get('config')}")
print(f"Time: {data.get('processing_time_ms')}ms (wall: {elapsed:.1f}s)")
print(f"Sources: {len(data.get('sources', []))}")
for i, s in enumerate(data.get('sources', [])[:4], 1):
    doc = s.get('document', 'N/A')
    score = s.get('relevance_score', 0)
    print(f"  [{i}] Score: {score} | {doc[:70]}")

print(f"\n💬 Câu trả lời:")
print("-" * 70)
print(data.get('answer', 'N/A'))
print("-" * 70)
