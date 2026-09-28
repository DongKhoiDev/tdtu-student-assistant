"""Test Rule Engine: Kiểm tra tất cả 5 nhóm bài toán tính toán."""
import sys, os
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.getcwd())

from src.backend.rule_engine import detect_calculation_intent, evaluate

print("=" * 80)
print("TEST RULE ENGINE — TÍNH TOÁN XÁC ĐỊNH QUY CHẾ HỌC VỤ TDTU")
print("=" * 80)

test_cases = [
    # --- Nhóm 1: Học bổng ---
    {
        "question": "Em được điểm rèn luyện 85, điểm trung bình tích lũy 8.2 thì có được học bổng khuyến khích học tập không và loại gì?",
        "expected": "Giỏi",
    },
    {
        "question": "ĐTB 9.1, ĐRL 92, em có xét được học bổng KKHT loại Xuất sắc không?",
        "expected": "Xuất sắc",
    },
    {
        "question": "GPA 6.8 điểm rèn luyện 70 thì có nhận học bổng không?",
        "expected": "Không đạt",
    },
    {
        "question": "Điểm trung bình 7.5 và rèn luyện 85 thì được học bổng loại gì?",
        "expected": "Khá",
    },

    # --- Nhóm 2: Hạ bậc tốt nghiệp ---
    {
        "question": "Nếu tôi rớt 8 tín chỉ trên tổng 140 tín chỉ tích lũy thì có bị hạ bậc tốt nghiệp không?",
        "expected": "Bị hạ",
    },
    {
        "question": "Em học lại 5 tín chỉ trên tổng 150 tín chỉ, có bị hạ 1 bậc không?",
        "expected": "Không hạ",
    },

    # --- Nhóm 3: Cảnh báo học vụ ---
    {
        "question": "GPA tích lũy 1.15 ở năm thứ 1 thì có bị cảnh báo học vụ không?",
        "expected": "Bị cảnh báo",
    },
    {
        "question": "Điểm trung bình tích lũy 1.5 năm thứ 2 thì có bị cảnh báo không?",
        "expected": "Bị cảnh báo",
    },

    # --- Nhóm 4: Quy đổi thang điểm ---
    {
        "question": "Điểm 7.5 hệ 10 quy đổi sang hệ 4 và điểm chữ là bao nhiêu?",
        "expected": "B / 3.0",
    },

    # --- Nhóm 5: Xếp loại rèn luyện ---
    {
        "question": "Điểm rèn luyện 72 thì xếp loại gì?",
        "expected": "Khá",
    },
]

passed = 0
for i, tc in enumerate(test_cases, 1):
    q = tc["question"]
    intent = detect_calculation_intent(q)
    
    print(f"\n{'─' * 70}")
    print(f"  [{i}] {q}")
    
    if intent is None:
        print(f"  ❌ Không phát hiện intent tính toán!")
        continue
    
    result = evaluate(intent)
    if result is None:
        print(f"  ❌ Rule Engine trả về None!")
        continue
    
    print(f"  📐 Rule type: {intent['rule_type']}")
    print(f"  📊 Params:    {intent['params']}")
    print(f"  ✅ Kết quả:   {result.get('explanation', 'N/A')}")
    print(f"  📖 Nguồn:     {result.get('reference', 'N/A')}")
    print(f"  🎯 Expected:  {tc['expected']}")
    passed += 1

print(f"\n{'=' * 80}")
print(f"KẾT QUẢ: {passed}/{len(test_cases)} test cases phát hiện và xử lý thành công")
print(f"{'=' * 80}\n")
