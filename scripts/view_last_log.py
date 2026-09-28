"""Script xem nhanh toàn bộ Input và Output của AI ở lượt hỏi đáp gần nhất.

Cách dùng:
    python scripts/view_last_log.py
"""

import json
import sys
from pathlib import Path

# Cấu hình UTF-8 cho Windows console
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOG_FILE = PROJECT_ROOT / "logs" / "last_interaction.json"
MD_FILE = PROJECT_ROOT / "logs" / "last_interaction.md"

if not LOG_FILE.exists():
    print("❌ Chưa có lượt tương tác nào được ghi nhận tại:", LOG_FILE)
    sys.exit(0)

with open(LOG_FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

print("=" * 80)
print(f"🔍 DEBUG LOG TƯƠNG TÁC GẦN NHẤT — {data.get('timestamp_display')}")
print("=" * 80)
print(f"• Endpoint:    {data.get('endpoint')}")
print(f"• Config:      Config {data.get('config', {}).get('label')} (Model: {data.get('config', {}).get('model_name')})")
print(f"• Thời gian:   {data.get('ai_output', {}).get('processing_time_ms', 0)} ms")
print(f"• File log MD: {MD_FILE}")

print("\n" + "-" * 80)
print("1. CÂU HỎI CỦA USER:")
print(data.get("user_query", {}).get("question", ""))

rule = data.get("rule_engine", {})
if rule.get("activated"):
    print("\n" + "-" * 80)
    print(f"2. RULE ENGINE (Kích hoạt: {rule.get('rule_type')}):")
    print(f"• Params:  {rule.get('input_params')}")
    print(f"• Nguồn:   {rule.get('reference')}")
    print(f"• Fact:\n{rule.get('explanation')}")

print("\n" + "-" * 80)
print("3. CHÍNH XÁC NHỮNG GÌ GỬI VÀO AI (AI INPUT):")
ai_in = data.get("ai_input", {})
print("\n--- [A. SYSTEM PROMPT] ---")
print(ai_in.get("system_prompt", ""))
print("\n--- [B. USER PROMPT + CONTEXTS] ---")
print(ai_in.get("user_prompt", ""))

print("\n" + "=" * 80)
print("4. KẾT QUẢ THỰC TẾ AI SINH RA (AI OUTPUT):")
print("=" * 80)
print(data.get("ai_output", {}).get("raw_answer", ""))
print("=" * 80)
