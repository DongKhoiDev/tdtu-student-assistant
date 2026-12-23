# Độ đồng thuận người chấm và LLM-as-a-Judge trên tập kiểm thử độc lập v3

Thước đo: Cohen's κ có trọng số bậc hai (quadratic weighted κ) và tương quan hạng Spearman ρ cho thang 1–5; Cohen's κ không trọng số cho nhãn nhị phân nội dung bịa (0/1).

| Cặp so sánh | n | κ Tính đúng | κ Tính trung thực | κ Tính đầy đủ | κ Nội dung bịa | Trùng khớp (±1) Tính đúng | Spearman ρ (Đúng / Trung thực / Đầy đủ) |
|---|---:|---:|---:|---:|---:|---:|---|
| Người chấm 1 vs Người chấm 2 (Inter-annotator) | 40 | 0,52 | 0,50 | 0,44 | 0,34 | 72,5% | 0,60 / 0,56 / 0,58 |
| Người chấm 1 vs LLM-as-a-Judge | 40 | 0,37 | 0,26 | 0,29 | 0,17 | 65,0% | 0,54 / 0,39 / 0,53 |
| Người chấm 2 vs LLM-as-a-Judge | 40 | 0,76 | 0,64 | 0,56 | 0,33 | 85,0% | 0,80 / 0,69 / 0,70 |
| Trung bình 2 người chấm vs LLM-as-a-Judge | 40 | 0,60 | 0,48 | 0,45 | 0,39 | 75,0% | 0,79 / 0,67 / 0,72 |
