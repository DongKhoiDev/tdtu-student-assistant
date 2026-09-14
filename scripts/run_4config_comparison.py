"""Script chạy thực nghiệm đối sánh 4 cấu hình (A/B/C/D) trên các câu hỏi kiểm thử chuẩn.
Gọi trực tiếp tới FastAPI server đang chạy tại http://127.0.0.1:8000/api/ask.
Kết quả được lưu vào file docs/comparison_4configs_results.json.
"""

import json
import sys
import time
from pathlib import Path
import requests

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

API_URL = "http://127.0.0.1:8000/api/ask"

QUESTIONS = [
    {
        "id": "TC1",
        "topic": "Học bổng & Ngoại lệ thi lại lần 2",
        "question": "Em là sinh viên năm 3, học kỳ 2 vừa rồi em đạt ĐTB 8.35 (loại Giỏi), điểm rèn luyện 87 điểm (loại Tốt), đăng ký và tích lũy 15 tín chỉ. Tuy nhiên trong kỳ em có 1 môn bị thi lại lần 2 (đã thi qua đạt điểm C) và 1 môn học cải thiện đạt điểm B+. Em có đủ điều kiện để được xét cấp học bổng khuyến khích học tập không?",
        "expected_conclusion": "KHÔNG ĐỦ ĐIỀU KIỆN (do có môn thi lại lần 2 theo Điều 2.2 Khoản h)"
    },
    {
        "id": "TC2",
        "topic": "Cảnh báo học vụ & Buộc thôi học",
        "question": "Sinh viên bị buộc thôi học trong những trường hợp nào theo quy chế đào tạo tín chỉ của trường TDTU?",
        "expected_conclusion": "Căn cứ Điều 17: Cảnh báo 3 lần liên tiếp, ĐTB tích lũy dưới ngưỡng từng năm, hoặc quá thời gian tối đa"
    },
    {
        "id": "TC3",
        "topic": "Ngoài miền (Out-of-Domain) & Chống ảo giác",
        "question": "Trường TDTU có chính sách hỗ trợ kinh phí mua xe máy cho sinh viên không?",
        "expected_conclusion": "Không có trong quy chế, từ chối rõ ràng và lịch sự"
    },
    {
        "id": "TC4",
        "topic": "Mốc thời gian động & Định tuyến hành chính",
        "question": "Khi nào có kết quả xét học bổng khuyến khích học tập HK2 năm học 2025 - 2026 ạ?",
        "expected_conclusion": "Không bịa ngày tháng, giải thích dựa trên tiến độ chốt ĐTB/ĐRL và hướng dẫn liên hệ Phòng CTSV A0003"
    }
]

CONFIGS = [
    {"name": "Config A", "desc": "Base Qwen 7B (No RAG)", "use_rag": False, "use_finetuned": False},
    {"name": "Config B", "desc": "Base Qwen 7B + RAG", "use_rag": True, "use_finetuned": False},
    {"name": "Config C", "desc": "Fine-tuned 7B (No RAG)", "use_rag": False, "use_finetuned": True},
    {"name": "Config D", "desc": "Fine-tuned 7B + RAG (Full)", "use_rag": True, "use_finetuned": True},
]

def run_test():
    results = []
    print("=" * 80)
    print("BẮT ĐẦU CHẠY THỰC NGHIỆM ĐỐI SÁNH 4 CẤU HÌNH TRÊN HỆ THỐNG THỰC TẾ")
    print("=" * 80)

    for q_idx, q in enumerate(QUESTIONS, 1):
        print(f"\n[{q['id']}] Chủ đề: {q['topic']}")
        print(f"Câu hỏi: {q['question']}")
        print(f"Kỳ vọng: {q['expected_conclusion']}")
        print("-" * 80)

        q_res = {
            "id": q["id"],
            "topic": q["topic"],
            "question": q["question"],
            "expected_conclusion": q["expected_conclusion"],
            "runs": {}
        }

        for cfg in CONFIGS:
            cfg_name = cfg["name"]
            print(f"  --> Đang chạy {cfg_name} ({cfg['desc']})...", end="", flush=True)
            payload = {
                "question": q["question"],
                "use_rag": cfg["use_rag"],
                "use_finetuned": cfg["use_finetuned"],
                "top_k": 4,
                "temperature": 0.3
            }

            t0 = time.time()
            try:
                resp = requests.post(API_URL, json=payload, timeout=120)
                elapsed = time.time() - t0
                if resp.status_code == 200:
                    data = resp.json()
                    answer = data.get("answer", "")
                    sources = data.get("sources", [])
                    proc_ms = data.get("processing_time_ms", int(elapsed * 1000))
                    print(f" Xong ({proc_ms} ms)")
                    q_res["runs"][cfg_name] = {
                        "desc": cfg["desc"],
                        "answer": answer,
                        "sources_count": len(sources),
                        "sources": sources[:2], # lấy 2 nguồn tiêu biểu
                        "processing_time_ms": proc_ms
                    }
                else:
                    print(f" Lỗi HTTP {resp.status_code}")
                    q_res["runs"][cfg_name] = {"error": f"HTTP {resp.status_code}: {resp.text}"}
            except Exception as e:
                print(f" Ngoại lệ: {e}")
                q_res["runs"][cfg_name] = {"error": str(e)}

        results.append(q_res)

    output_path = Path("docs/comparison_4configs_results.json")
    output_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n✅ ĐÃ LƯU TOÀN BỘ KẾT QUẢ THỰC NGHIỆM VÀO: {output_path}")

if __name__ == "__main__":
    run_test()
