"""Script tạo lại file notebooks/archive/colab_gpu_server.ipynb hoàn chỉnh, chuẩn mực, nhiều cells rõ ràng."""

import json
import sys
from pathlib import Path

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

def create_notebook():
    cells = []

    # Helper function
    def add_md(text):
        # ensure lines end with \n
        lines = [line + "\n" for line in text.strip().split("\n")]
        cells.append({
            "cell_type": "markdown",
            "metadata": {},
            "source": lines
        })

    def add_code(text):
        lines = [line + "\n" for line in text.strip().split("\n")]
        cells.append({
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": lines
        })

    # CELL 0: Markdown
    add_md("""# 🎓 TDTU Student Assistant — Cloud GPU Backend Server & Benchmark Evaluation
Notebook này cung cấp quy trình trọn gói để triển khai hệ thống trợ lý học vụ sinh viên TDTU trên Google Colab GPU (Tesla T4 hoặc NVIDIA A100):

- ⚡ **Khởi tạo môi trường & Fast-Load Google Drive:** Tự động kết nối Google Drive để nạp siêu tốc Model Weights (Base Model + Fine-Tuned GGUF) trong dưới 1 phút. Khởi tạo ChromaDB Vector Store từ 621 chunks quy chế học vụ.
- 🦙 **Hạ tầng Ollama & Qwen2.5:7B:** Khởi chạy dịch vụ Ollama nền tảng GPU, nạp Base Model (`qwen2.5:7b`) từ Drive trong ~15s (hoặc fallback kéo online).
- 🔄 **Nạp Model Fine-Tuned (`qwen2.5-tdtu`):** Đăng ký trực tiếp model GGUF 4-bit từ Drive trong ~20s, tiết kiệm ~20 phút hợp nhất LoRA qua Unsloth.
- 🚀 **Khởi chạy FastAPI Backend:** Cung cấp API RAG hoàn chỉnh tích hợp Hybrid Search (Dense + BM25) và Rule Engine.
- 🌐 **Mở Cloudflare Tunnel (Tùy chọn 1):** Cung cấp Public HTTPS Endpoint kết nối tức thì với Frontend Web React hoặc Discord Bot.
- 📊 **Benchmark 4 Cấu hình A/B/C/D (Tùy chọn 2):** Đánh giá tự động trên 225 câu hỏi chuẩn hóa của tập test, đo lường toàn diện BLEU-4, ROUGE-1/2/L, BERTScore F1, Chunk Hit Rate và Latency.""")

    # CELL 1: Markdown
    add_md("""## ⚡ BƯỚC 1: Kết nối Google Drive, Kiểm tra GPU & Clone Mã nguồn từ GitHub""")

    # CELL 2: Code
    add_code("""# 1. Kiểm tra cấu hình phần cứng GPU được cấp phát
!nvidia-smi

import os, subprocess, time, yaml

# 2. Tự động kết nối Google Drive để nạp siêu tốc Model Weights & Checkpoints (nếu có)
try:
    from google.colab import drive
    if not os.path.exists('/content/drive/MyDrive'):
        print("⏳ Đang kết nối Google Drive (nhấn 'Connect to Google Drive' nếu có popup)...")
        drive.mount('/content/drive')
    else:
        print("✅ Google Drive đã được kết nối sẵn!")
except Exception as e:
    print(f"⚠️ Không thể kết nối Google Drive ({e}). Hệ thống sẽ fallback tự động tải online khi cần.")

# 3. Dọn dẹp thư mục cũ và clone mã nguồn mới nhất từ GitHub
!rm -rf /content/tdtu-student-assistant
print("\\n⏳ Đang clone mã nguồn từ GitHub với Token xác thực...")
from google.colab import userdata
GITHUB_TOKEN = userdata.get('GITHUB_TOKEN')  # Colab Secrets (Add new secret), khong dan token vao day
!git clone https://{GITHUB_TOKEN}@github.com/DongKhoiDev/tdtu-student-assistant.git /content/tdtu-student-assistant

%cd /content/tdtu-student-assistant

# 4. Cập nhật config.yaml để sử dụng model qwen2.5:7b trên môi trường GPU
with open("configs/config.yaml", "r", encoding="utf-8") as f:
    cfg = yaml.safe_load(f)
cfg["model"]["ollama_model"] = "qwen2.5:7b"
with open("configs/config.yaml", "w", encoding="utf-8") as f:
    yaml.safe_dump(cfg, f, allow_unicode=True)

print("✅ Đã cập nhật config.yaml: ollama_model = qwen2.5:7b")""")

    # CELL 3: Markdown
    add_md("""## 📦 BƯỚC 2: Cài đặt Dependencies & Khởi tạo ChromaDB Vector Store""")

    # CELL 4: Code
    add_code("""import os
if not os.path.isdir("/content/tdtu-student-assistant/src"):
    raise RuntimeError("❌ Chưa có mã nguồn trong runtime này. Hãy chạy BƯỚC 1 → 5 theo thứ tự (hoặc Runtime → Run all). Nếu Colab vừa bị reset, phải chạy lại từ BƯỚC 1.")
%cd /content/tdtu-student-assistant

# 1. Cài đặt các thư viện cần thiết
print("⏳ Đang cài đặt thư viện Python...")
!pip install -q -r requirements.txt
!pip install -q uvicorn httpx pyngrok rouge-score bert-score nltk huggingface_hub

# 2. Khởi tạo ChromaDB Vector Store từ 621 chunks quy chế hiện hành
print("\\n⏳ Đang khởi tạo ChromaDB Vector Store từ data/processed/chunks.json...")
!python -c "from src.data_pipeline.embedder import build_vector_store; build_vector_store()"
print("✅ Cơ sở tri thức ChromaDB Vector Store đã sẵn sàng!")""")

    # CELL 5: Markdown
    add_md("""## 🦙 BƯỚC 3: Cài đặt Ollama & Nạp Base Model (Qwen2.5:7B)
Hệ thống tự động kiểm tra mô hình `qwen2.5:7b` đã sao lưu trên Google Drive:
- **Nếu có trên Google Drive:** Sao chép trực tiếp vào bộ nhớ đệm Ollama local SSD trong **~15-20 giây** (nhanh gấp nhiều lần kéo từ mạng).
- **Nếu chưa có:** Tự động fallback tải trực tiếp qua `ollama pull qwen2.5:7b`.""")

    # CELL 6: Code
    add_code("""import os, subprocess, time, requests, shutil

# 1. Cài đặt zstd và dịch vụ Ollama
print("⏳ Đang cài đặt zstd và Ollama...")
!apt-get update -qq && apt-get install -y -qq zstd
!curl -fsSL https://ollama.com/install.sh | sh

# 2. Kiểm tra nạp Base Model Qwen2.5:7B từ Google Drive (nếu có)
drive_base_dir = "/content/drive/MyDrive/DATN_TDTU_NhomKeoCon/04_Model_Weights_Va_Checkpoints/Ollama_Base_qwen2.5_7b"
ollama_models_dir = "/root/.ollama/models"
os.makedirs(ollama_models_dir, exist_ok=True)

manifest_check = os.path.join(ollama_models_dir, "manifests/registry.ollama.ai/library/qwen2.5/7b")

if os.path.exists(drive_base_dir) and not os.path.exists(manifest_check):
    print("\\n⚡ Tìm thấy Base Model Qwen2.5:7B trên Google Drive!")
    print("⏳ Đang sao chép vào Ollama local SSD (~15-20s, nhanh hơn tải mạng rất nhiều)...")
    !cp -rn "{drive_base_dir}/"* "{ollama_models_dir}/"
    !find "{ollama_models_dir}" -name "desktop.ini" -delete
    print("✅ Đã nạp Base Model từ Google Drive thành công!")
elif os.path.exists(manifest_check):
    print("\\n♻️ Base Model Qwen2.5:7B đã có sẵn trong bộ nhớ đệm Ollama!")

# 3. Dừng tiến trình cũ nếu có và khởi chạy Ollama daemon ngầm
!pkill -f "[o]llama" || true
time.sleep(1)
subprocess.Popen(["ollama", "serve"])

# 4. Chờ dịch vụ Ollama sẵn sàng
print("\\n⏳ Đang chờ dịch vụ Ollama khởi động...")
for _ in range(15):
    try:
        res = requests.get("http://127.0.0.1:11434/api/tags", timeout=2)
        if res.status_code == 200:
            print("✅ Dịch vụ Ollama đã online thành công!")
            break
    except Exception:
        pass
    time.sleep(1)

# 5. Xác minh Base Model trong Ollama (fallback pull nếu chưa có)
list_res = subprocess.run(["ollama", "list"], capture_output=True, text=True)
if "qwen2.5:7b" not in list_res.stdout:
    print("\\n⏳ Chưa thấy Base Model trong Ollama, tiến hành kéo qua mạng (!ollama pull qwen2.5:7b)...")
    !ollama pull qwen2.5:7b
else:
    print("✅ Base Model qwen2.5:7b đã sẵn sàng phục vụ!")""")

    # CELL 7: Markdown
    add_md("""## 🔄 BƯỚC 4: Đăng ký Model Fine-Tuned (`qwen2.5-tdtu`) vào Ollama
Hệ thống ưu tiên nạp thẳng file GGUF lượng tử hóa 4-bit (`q4_k_m`) đã chuẩn bị sẵn trên Google Drive:
- **Tốc độ:** Đăng ký trực tiếp vào Ollama chỉ mất **~20-30 giây**.
- **Tiết kiệm thời gian:** Hoàn toàn bỏ qua bước cài Unsloth, tải adapter và hợp nhất LoRA (~16-20 phút).
- **Fallback tự động:** Nếu không có Google Drive, tự động dùng Unsloth tải LoRA từ Hugging Face Hub (`decoyy/qwen2.5-7b-tdtu-lora`) và hợp nhất.""")

    # CELL 8: Code
    add_code("""import os
if not os.path.isdir("/content/tdtu-student-assistant/src"):
    raise RuntimeError("❌ Chưa có mã nguồn trong runtime này. Hãy chạy BƯỚC 1 → 5 theo thứ tự (hoặc Runtime → Run all). Nếu Colab vừa bị reset, phải chạy lại từ BƯỚC 1.")
%cd /content/tdtu-student-assistant
import os, glob, subprocess, time, shutil

if shutil.which("ollama") is None:
    raise RuntimeError("❌ Chưa cài Ollama. Hãy chạy BƯỚC 3 trước BƯỚC 4.")

# 1. Kiểm tra xem model qwen2.5-tdtu đã tồn tại trong Ollama chưa
list_res = subprocess.run(["ollama", "list"], capture_output=True, text=True)
if "qwen2.5-tdtu" in list_res.stdout:
    print("✅ Model fine-tuned 'qwen2.5-tdtu' đã có sẵn trong Ollama!")
else:
    # 2. Kiểm tra file GGUF đã merge sẵn trên Google Drive
    drive_gguf_dir = "/content/drive/MyDrive/DATN_TDTU_NhomKeoCon/04_Model_Weights_Va_Checkpoints/GGUF_Models_Ollama/qwen2.5_tdtu_q4_k_m_gguf"
    drive_modelfile = os.path.join(drive_gguf_dir, "Modelfile")
    drive_gguf_file = os.path.join(drive_gguf_dir, "Qwen2.5-7B-Instruct.Q4_K_M.gguf")

    if os.path.exists(drive_modelfile) and os.path.exists(drive_gguf_file):
        print(f"⚡ Tìm thấy GGUF Model fine-tuned trên Google Drive: {drive_gguf_dir}")
        print("⏳ Đang đăng ký mô hình 'qwen2.5-tdtu' vào Ollama (~20-30s)...")
        print("🚀 (Tiết kiệm ~16-20 phút so với hợp nhất lại LoRA qua Unsloth!)")
        !cd "{drive_gguf_dir}" && ollama create qwen2.5-tdtu -f Modelfile
        print("✅ Đã đăng ký thành công 'qwen2.5-tdtu' từ Google Drive!")
    else:
        # 3. Fallback: Dùng Unsloth hợp nhất LoRA Adapter từ Hugging Face Hub
        print("ℹ️ Không tìm thấy GGUF trên Google Drive. Tiến hành hợp nhất LoRA qua Unsloth (~15-20 phút)...")
        from google.colab import userdata
        HF_TOKEN = userdata.get('HF_TOKEN')  # Colab Secrets
        ADAPTER_REPO = "decoyy/qwen2.5-7b-tdtu-lora"
        OUTPUT_DIR = "/content/qwen2.5-tdtu-model"

        existing_gguf = glob.glob(f"{OUTPUT_DIR}*/*.gguf")
        if existing_gguf:
            print(f"♻️ Đã có sẵn GGUF: {existing_gguf[0]} → bỏ qua bước hợp nhất/chuyển đổi.")
        else:
            print("⏳ Đang cài đặt thư viện Unsloth...")
            !pip install -q "unsloth[colab-new] @ git+https://github.com/unslothai/unsloth.git"

            from unsloth import FastLanguageModel

            print(f"\\n⏳ Đang tải LoRA Adapter từ Hugging Face Hub '{ADAPTER_REPO}'...")
            model, tokenizer = FastLanguageModel.from_pretrained(
                model_name=ADAPTER_REPO,
                max_seq_length=2048,
                load_in_4bit=True,
                token=HF_TOKEN
            )

            print("\\n⏳ Đang chuyển đổi mô hình đã hợp nhất sang định dạng GGUF lượng tử hóa 4-bit...")
            model.save_pretrained_gguf(OUTPUT_DIR, tokenizer, quantization_method="q4_k_m")

            import gc, torch
            del model, tokenizer
            gc.collect()
            torch.cuda.empty_cache()

        candidates = [
            f"{OUTPUT_DIR}_gguf/Modelfile",
            f"{OUTPUT_DIR}/Modelfile",
        ] + glob.glob(f"{OUTPUT_DIR}*/**/Modelfile", recursive=True)

        modelfile_path = None
        for c in candidates:
            if os.path.exists(c):
                modelfile_path = c
                break

        if modelfile_path:
            print(f"\\n✅ Đã định vị Modelfile tại: {modelfile_path}")
            print("⏳ Đang đăng ký mô hình 'qwen2.5-tdtu' vào Ollama...")
            !ollama create qwen2.5-tdtu -f {modelfile_path}
        else:
            raise FileNotFoundError("⚠️ Không tìm thấy Modelfile sau khi xuất GGUF!")

# 4. Kiểm tra danh sách mô hình hiện có
print("\\n📋 CÁC MÔ HÌNH SẴN SÀNG TRONG OLLAMA:")
!ollama list""")

    # CELL 9: Markdown
    add_md("""## 🚀 BƯỚC 5: Khởi chạy FastAPI Backend Server & Kiểm tra Kết nối""")

    # CELL 10: Code
    add_code("""import os
if not os.path.isdir("/content/tdtu-student-assistant/src"):
    raise RuntimeError("❌ Chưa có mã nguồn trong runtime này. Hãy chạy BƯỚC 1 → 5 theo thứ tự (hoặc Runtime → Run all). Nếu Colab vừa bị reset, phải chạy lại từ BƯỚC 1.")
%cd /content/tdtu-student-assistant
import subprocess, time, requests

# 1. Đảm bảo dịch vụ Ollama đang hoạt động
try:
    requests.get("http://127.0.0.1:11434/api/tags", timeout=2)
except Exception:
    subprocess.Popen(["ollama", "serve"])
    time.sleep(3)

# 2. Dừng FastAPI server cũ nếu có
!pkill -f "[u]vicorn src.api.main:app" || true
time.sleep(1)

# 3. Khởi chạy Uvicorn Backend trên cổng 8000
print("⏳ Đang khởi chạy FastAPI Server trên cổng 8000...")
subprocess.Popen(
    ["python", "-m", "uvicorn", "src.api.main:app", "--host", "127.0.0.1", "--port", "8000"]
)

# 4. Polling kiểm tra Health Check
online = False
for attempt in range(1, 20):
    try:
        res = requests.get("http://127.0.0.1:8000/api/health", timeout=3)
        if res.status_code == 200:
            print("✅ FastAPI Backend Server đã sẵn sàng phục vụ!")
            online = True
            break
    except Exception:
        pass
    time.sleep(2)

if not online:
    print("⚠️ Cảnh báo: Server chưa phản hồi, vui lòng kiểm tra log uvicorn!")
else:
    # 5. Chạy thử 1 câu hỏi mẫu qua API
    print("\\n🧪 Chạy thử nghiệm nhanh 1 câu hỏi qua API (/api/ask)...")
    test_payload = {
        "question": "Điều kiện để nhận học bổng khuyến khích học tập tại TDTU là gì?",
        "use_rag": True,
        "use_finetuned": True,
        "top_k": 3
    }
    t0 = time.time()
    try:
        resp = requests.post("http://127.0.0.1:8000/api/ask", json=test_payload, timeout=60)
        if resp.status_code == 200:
            data = resp.json()
            latency = data.get('processing_time_ms', int((time.time() - t0) * 1000))
            print(f"👉 Thời gian phản hồi: {latency} ms")
            print(f"👉 Nguồn trích dẫn: {len(data.get('sources', []))} chunks")
            print(f"👉 Câu trả lời: {data.get('answer', '')[:250]}...\\n")
        else:
            print(f"Lỗi phản hồi: HTTP {resp.status_code}")
    except Exception as e:
        print(f"Lỗi gọi API: {e}")""")

    # CELL 11: Markdown
    add_md("""---
## 🌐 TÙY CHỌN 1: Mở Cloudflare Tunnel (Kết nối Frontend Web React / Discord Bot)
Chạy ô này nếu bạn muốn đưa API Backend ra Internet với một đường dẫn HTTPS công khai hoàn toàn miễn phí mà không cần tạo tài khoản ngrok. Bạn chỉ cần sao chép URL sinh ra và dán vào `VITE_API_BASE_URL` của Frontend Web React.""")

    # CELL 12: Code
    add_code("""# 1. Tải công cụ Cloudflared
!wget -q -nc https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64
!chmod +x cloudflared-linux-amd64

import subprocess, re, time

# 2. Đóng tunnel cũ nếu có
!pkill -f "[c]loudflared" || true
time.sleep(1)

# 3. Khởi chạy tunnel ngầm kết nối tới cổng 8000 của FastAPI
print("⏳ Đang thiết lập Cloudflare Tunnel...")
tunnel_proc = subprocess.Popen(
    ["./cloudflared-linux-amd64", "tunnel", "--url", "http://127.0.0.1:8000"],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True
)

public_url = None
for _ in range(35):
    line = tunnel_proc.stdout.readline()
    match = re.search(r"https://[a-zA-Z0-9-]+\\.trycloudflare\\.com", line)
    if match:
        public_url = match.group(0)
        break
    time.sleep(0.5)

if public_url:
    print("\\n" + "=" * 80)
    print("🎉 KẾT NỐI PUBLIC CLOUDFLARE TUNNEL THÀNH CÔNG!")
    print(f"👉 Public API Base URL: {public_url}")
    print(f"👉 Tài liệu tương tác API: {public_url}/docs")
    print(f"👉 Endpoint hỏi đáp:      {public_url}/api/ask")
    print("⚡ Để Frontend Web React kết nối: hãy cấu hình VITE_API_BASE_URL bằng URL trên!")
    print("=" * 80)
else:
    print("⚠️ Không lấy được URL Cloudflare tự động. Hãy kiểm tra kết nối mạng của Colab.")""")

    # CELL 13: Markdown
    add_md("""---
## 📊 TÙY CHỌN 2: Thực nghiệm Đánh giá Benchmark Toàn diện 4 Cấu hình (A / B / C / D)
Quy trình thực nghiệm khoa học nhằm đánh giá định lượng đóng góp của từng thành phần:
- **Config A:** Base Qwen 7B (No RAG) — Đo lường tri thức gốc nội tại của mô hình nền.
- **Config B:** Base Qwen 7B + RAG — Đo lường năng lực khi bổ sung hệ thống truy xuất RAG.
- **Config C:** Fine-tuned 7B (No RAG) — Đo lường hiệu quả thích ứng phong cách của LoRA.
- **Config D:** Fine-tuned 7B + RAG (Đề xuất) — Hệ thống hoàn chỉnh kết hợp tối ưu.""")

    # CELL 14: Code
    add_code("""# 📥 Chuẩn bị Bộ Dữ liệu Kiểm thử (test_manual.jsonl)
import os
if not os.path.isdir("/content/tdtu-student-assistant/src"):
    raise RuntimeError("❌ Chưa có mã nguồn trong runtime này. Hãy chạy BƯỚC 1 → 5 theo thứ tự (hoặc Runtime → Run all). Nếu Colab vừa bị reset, phải chạy lại từ BƯỚC 1.")
%cd /content/tdtu-student-assistant
import os, json
from pathlib import Path
from huggingface_hub import hf_hub_download

test_path = Path("data/processed/qa/test_manual.jsonl")
test_path.parent.mkdir(parents=True, exist_ok=True)

from google.colab import userdata
HF_TOKEN = userdata.get('HF_TOKEN')  # Colab Secrets
DATASET_REPO = "decoyy/tdtu-student-qa"

# Tự động nạp bộ test từ repo hoặc Google Drive
if not test_path.exists() or test_path.stat().st_size == 0:
    gdrive_candidates = [
        Path("/content/drive/MyDrive/test_manual.jsonl"),
        Path("/content/drive/MyDrive/DATN_TDTU_NhomKeoCon/03_Du_Lieu_Va_Dataset/TDTU_Student_QA_1500/test_manual.jsonl")
    ]
    found_gdrive = next((p for p in gdrive_candidates if p.exists()), None)
    if found_gdrive:
        print(f"✅ Tìm thấy bộ test cập nhật trên Google Drive: {found_gdrive}")
        import shutil
        shutil.copy2(found_gdrive, test_path)
    else:
        print(f"⏳ File '{test_path}' chưa có trong repo.")
        print(f"⏳ Đang tự động tải bộ test từ Hugging Face Hub ({DATASET_REPO})...")
        try:
            downloaded = hf_hub_download(
                repo_id=DATASET_REPO,
                filename="test_manual.jsonl",
                repo_type="dataset",
                token=HF_TOKEN,
                local_dir="data/processed/qa"
            )
            print(f"✅ Tải thành công từ Hugging Face Hub: {downloaded}")
        except Exception as e:
            print(f"⚠️ Không thể tải từ Hugging Face: {e}")
            print("👉 Vui lòng chọn tải file test_manual.jsonl lên trực tiếp từ máy tính:")
            from google.colab import files
            uploaded = files.upload()
            for fn in uploaded.keys():
                if fn.endswith(".jsonl"):
                    os.replace(fn, str(test_path))
                    break
else:
    print(f"✅ Đã nạp thành công bộ test từ repository Git: {test_path}")

with open(test_path, "r", encoding="utf-8") as f:
    test_items = [json.loads(line) for line in f if line.strip()]

print(f"\\n🎉 Bộ dữ liệu kiểm thử TDTU-Student-QA đã sẵn sàng: {len(test_items)} câu hỏi!")
print(f"📌 Câu hỏi mẫu [1/{len(test_items)}]: [{test_items[0]['id']}] {test_items[0]['question']}")""")

    # CELL 15: Code
    add_code("""# 🚀 Thực thi Suy luận Benchmark trên GPU (Lựa chọn A, B, C, D)
import os
if not os.path.isdir("/content/tdtu-student-assistant/src"):
    raise RuntimeError("❌ Chưa có mã nguồn trong runtime này. Hãy chạy BƯỚC 1 → 5 theo thứ tự (hoặc Runtime → Run all). Nếu Colab vừa bị reset, phải chạy lại từ BƯỚC 1.")
%cd /content/tdtu-student-assistant
import json, time, requests
from pathlib import Path

# =========================================================================
# ⚙️ CẤU HÌNH ĐÁNH GIÁ (BẠN CÓ THỂ ĐIỀU CHỈNH TÙY Ý)
# =========================================================================
# Chọn danh sách cấu hình muốn chạy:
# - Chạy toàn bộ 4 cấu hình: ['A', 'B', 'C', 'D']
# - Chỉ chạy lại Config A & C: ['A', 'C']
# - Chỉ chạy lại Config B & D: ['B', 'D']
CONFIGS_TO_RUN = ['A', 'B', 'C', 'D']

# Số lượng câu hỏi muốn đánh giá (None = toàn bộ 225 câu; hoặc ví dụ 10 câu để test nhanh)
MAX_SAMPLES = None
# =========================================================================

ALL_CONFIGS = {
    'A': {'use_rag': False, 'use_finetuned': False, 'desc': 'Base Qwen 7B (No RAG)'},
    'B': {'use_rag': True,  'use_finetuned': False, 'desc': 'Base Qwen 7B + RAG'},
    'C': {'use_rag': False, 'use_finetuned': True,  'desc': 'Fine-tuned 7B (No RAG)'},
    'D': {'use_rag': True,  'use_finetuned': True,  'desc': 'Fine-tuned 7B + RAG (Đề xuất)'}
}

active_configs = {k: v for k, v in ALL_CONFIGS.items() if k in CONFIGS_TO_RUN}

API_URL = "http://127.0.0.1:8000/api/ask"
TEST_FILE = Path("data/processed/qa/test_manual.jsonl")
OUT_DIR = Path("docs/evaluation")
OUT_DIR.mkdir(parents=True, exist_ok=True)
RAW_FILE = OUT_DIR / "raw_results_colab.jsonl"

with open(TEST_FILE, "r", encoding="utf-8") as f:
    all_test_items = [json.loads(line) for line in f if line.strip()]

eval_items = all_test_items[:MAX_SAMPLES] if MAX_SAMPLES else all_test_items

# Đọc kết quả đã lưu trước đó nếu có (hỗ trợ resumable evaluation)
existing_results = {}
if RAW_FILE.exists():
    with open(RAW_FILE, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                try:
                    obj = json.loads(line)
                    key = (obj["question_id"], obj["config"])
                    existing_results[key] = obj
                except Exception:
                    pass
    print(f"ℹ️ Đã tìm thấy {len(existing_results)} kết quả trước đó trong file cache.")

print(f"\\n🚀 Bắt đầu thực thi đánh giá {len(eval_items)} câu hỏi trên cấu hình: {list(active_configs.keys())}...")
t_start_all = time.time()

for idx, item in enumerate(eval_items, 1):
    q_id = item["id"]
    q_text = item["question"]
    print(f"[{idx}/{len(eval_items)}] {q_id}...", end="", flush=True)

    for cfg_code, cfg in active_configs.items():
        key = (q_id, cfg_code)
        # Bỏ qua nếu câu hỏi này với cấu hình này đã có kết quả hợp lệ
        if key in existing_results and existing_results[key].get("generated_answer"):
            print(f" [{cfg_code}: cached]", end="", flush=True)
            continue

        payload = {
            "question": q_text,
            "use_rag": cfg["use_rag"],
            "use_finetuned": cfg["use_finetuned"],
            "top_k": 4,
            "temperature": 0.3
        }

        t0 = time.time()
        try:
            resp = requests.post(API_URL, json=payload, timeout=120)
            elapsed = int((time.time() - t0) * 1000)
            if resp.status_code == 200:
                data = resp.json()
                ans = data.get("answer", "")
                latency = data.get("processing_time_ms", elapsed)
                sources = [s.get("chunk_id") for s in data.get("sources", [])]

                existing_results[key] = {
                    "question_id": q_id,
                    "category": item.get("category", "unknown"),
                    "config": cfg_code,
                    "question": q_text,
                    "reference_answer": item.get("answer", ""),
                    "generated_answer": ans,
                    "processing_time_ms": latency,
                    "sources": sources,
                    "gold_chunk_ids": item.get("gold_chunk_ids", []),
                    "source_doc": item.get("source", "")
                }
                print(f" [{cfg_code}: {latency}ms]", end="", flush=True)
            else:
                print(f" [Lỗi {cfg_code}: {resp.status_code}]", end="", flush=True)
        except Exception as e:
            print(f" [Lỗi {cfg_code}: {e}]", end="", flush=True)

    print(" ✓")

    # Lưu định kỳ sau mỗi 5 câu để đảm bảo an toàn dữ liệu
    if idx % 5 == 0 or idx == len(eval_items):
        with open(RAW_FILE, "w", encoding="utf-8") as f:
            for obj in existing_results.values():
                f.write(json.dumps(obj, ensure_ascii=False) + "\\n")

total_mins = (time.time() - t_start_all) / 60
print(f"\\n🎉 HOÀN TẤT SUY LUẬN! Thời gian: {total_mins:.1f} phút.")
print(f"📁 Tổng số bản ghi kết quả: {len(existing_results)} đã ghi vào: {RAW_FILE}")""")

    # CELL 16: Code
    add_code("""# 📊 Tính toán Toàn bộ Chỉ số Đánh giá (BLEU, ROUGE, BERTScore GPU, Hit Rate, Recall@4, Latency)
import os
if not os.path.isdir("/content/tdtu-student-assistant/src"):
    raise RuntimeError("❌ Chưa có mã nguồn trong runtime này. Hãy chạy BƯỚC 1 → 5 theo thứ tự (hoặc Runtime → Run all). Nếu Colab vừa bị reset, phải chạy lại từ BƯỚC 1.")
%cd /content/tdtu-student-assistant
import json, re, csv
from pathlib import Path
from collections import defaultdict
import nltk
from nltk.translate.bleu_score import sentence_bleu, SmoothingFunction
from rouge_score import rouge_scorer
from bert_score import score as bert_score_fn

nltk.download('punkt', quiet=True)
nltk.download('punkt_tab', quiet=True)

OUT_DIR = Path("docs/evaluation")
RAW_FILE = OUT_DIR / "raw_results_colab.jsonl"

print("⏳ Đang nạp kết quả suy luận từ:", RAW_FILE)
with open(RAW_FILE, "r", encoding="utf-8") as f:
    records = [json.loads(line) for line in f if line.strip()]

print(f"📊 Tổng số lượt chạy đã nạp: {len(records)}")

# 1. Tính toán BLEU-4, ROUGE-1/2/L, Keyword Coverage, Hit Rate & Recall@4
print("⏳ Đang tính toán BLEU-4, ROUGE-1/2/L, Retrieval Hit Rate và Recall@4...")
scorer = rouge_scorer.RougeScorer(['rouge1', 'rouge2', 'rougeL'], use_stemmer=False)
smooth = SmoothingFunction().method1

for r in records:
    ref = r.get("reference_answer", "") or ""
    gen = r.get("generated_answer", "") or ""

    ref_tokens = re.findall(r'\\w+', ref.lower())
    gen_tokens = re.findall(r'\\w+', gen.lower())

    # BLEU-4
    r["bleu4"] = sentence_bleu([ref_tokens], gen_tokens, weights=(0.25, 0.25, 0.25, 0.25), smoothing_function=smooth) if gen_tokens else 0.0

    # ROUGE
    scores = scorer.score(ref, gen)
    r["rouge1_f1"] = scores['rouge1'].fmeasure
    r["rouge2_f1"] = scores['rouge2'].fmeasure
    r["rougeL_f1"] = scores['rougeL'].fmeasure

    # Keyword Coverage
    ref_kw = set(ref_tokens)
    r["keyword_coverage"] = len(set(gen_tokens) & ref_kw) / len(ref_kw) if ref_kw else 0.0

    # Chunk Hit Rate & Recall@4 (so sánh sources với gold_chunk_ids)
    gold = set(r.get("gold_chunk_ids", []))
    retrieved = set(r.get("sources", []))
    if gold and r["config"] in ("B", "D"):
        r["chunk_hit"] = 1.0 if bool(retrieved & gold) else 0.0
        r["recall_at_4"] = len(retrieved & gold) / len(gold)
    else:
        r["chunk_hit"] = None
        r["recall_at_4"] = None

# 2. Tính toán BERTScore F1 tăng tốc trên GPU
print("⏳ Đang tính toán BERTScore F1 trên GPU Colab (ngôn ngữ: vi)...")
configs_present = sorted(set(r['config'] for r in records))
for cfg in configs_present:
    sub = [r for r in records if r['config'] == cfg]
    if sub:
        cands = [r.get("generated_answer", "") or " " for r in sub]
        refs = [r.get("reference_answer", "") or " " for r in sub]
        P, R, F1 = bert_score_fn(cands, refs, lang="vi", verbose=False, device="cuda")
        for idx, item in enumerate(sub):
            item["bertscore_f1"] = float(F1[idx])

# Lưu lại file raw đã bổ sung metrics
with open(RAW_FILE, "w", encoding="utf-8") as f:
    for r in records:
        f.write(json.dumps(r, ensure_ascii=False) + "\\n")

# 3. Tổng hợp Bảng Thống kê Theo Cấu hình
stats = defaultdict(lambda: defaultdict(list))
for r in records:
    cfg = r['config']
    for m in ['bleu4', 'rouge1_f1', 'rouge2_f1', 'rougeL_f1', 'keyword_coverage', 'bertscore_f1', 'processing_time_ms', 'chunk_hit', 'recall_at_4']:
        if m in r and r[m] is not None:
            stats[cfg][m].append(r[m])

summary_rows = []
for cfg in sorted(stats.keys()):
    ch = stats[cfg].get('chunk_hit', [])
    rec = stats[cfg].get('recall_at_4', [])
    hit_rate = (sum(ch) / len(ch) * 100) if ch else 0.0
    recall_rate = (sum(rec) / len(rec) * 100) if rec else 0.0
    summary_rows.append({
        "config": cfg,
        "n_samples": len(stats[cfg]['bleu4']),
        "bleu4": round(sum(stats[cfg]['bleu4']) / len(stats[cfg]['bleu4']), 4),
        "rouge1_f1": round(sum(stats[cfg]['rouge1_f1']) / len(stats[cfg]['rouge1_f1']), 4),
        "rouge2_f1": round(sum(stats[cfg]['rouge2_f1']) / len(stats[cfg]['rouge2_f1']), 4),
        "rougeL_f1": round(sum(stats[cfg]['rougeL_f1']) / len(stats[cfg]['rougeL_f1']), 4),
        "bertscore_f1": round(sum(stats[cfg]['bertscore_f1']) / len(stats[cfg]['bertscore_f1']), 4),
        "keyword_coverage_pct": round(sum(stats[cfg]['keyword_coverage']) / len(stats[cfg]['keyword_coverage']) * 100, 2),
        "chunk_hit_rate_pct": round(hit_rate, 2) if ch else "N/A",
        "recall_at_4_pct": round(recall_rate, 2) if rec else "N/A",
        "avg_latency_ms": round(sum(stats[cfg]['processing_time_ms']) / len(stats[cfg]['processing_time_ms']), 1)
    })

csv_file = OUT_DIR / "metrics_by_config_colab.csv"
with open(csv_file, "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
    writer.writeheader()
    writer.writerows(summary_rows)

print("\\n" + "=" * 110)
print("📊 BẢNG TỔNG HỢP KẾT QUẢ ĐÁNH GIÁ ĐỊNH LƯỢNG TRÊN GPU COLAB:")
print("=" * 110)
print(f"{'Config':<8} | {'Mẫu':<6} | {'BLEU-4':<8} | {'ROUGE-L':<8} | {'BERTScore':<10} | {'KC (%)':<8} | {'Hit Rate (%)':<13} | {'Recall@4 (%)':<13} | {'Latency (ms)':<12}")
print("-" * 110)
for s in summary_rows:
    print(f"Config {s['config']:<1} | {s['n_samples']:<6} | {s['bleu4']:<8.4f} | {s['rougeL_f1']:<8.4f} | {s['bertscore_f1']:<10.4f} | {s['keyword_coverage_pct']:<8.2f} | {str(s['chunk_hit_rate_pct']):<13} | {str(s['recall_at_4_pct']):<13} | {s['avg_latency_ms']:<12.1f}")
print("=" * 110)
print(f"\\n✅ Đã lưu kết quả định lượng tại: {csv_file}")

# 4. Tự động vẽ lại toàn bộ biểu đồ định lượng trực tiếp trên Colab
import matplotlib.pyplot as plt
FIG_DIR = OUT_DIR / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

LABELS = {
    'A': 'A: Base\\nNo RAG',
    'B': 'B: Base\\n+ RAG',
    'C': 'C: Fine-tuned\\nNo RAG',
    'D': 'D: Fine-tuned\\n+ RAG',
}
COLORS = ['#94a3b8', '#60a5fa', '#fbbf24', '#34d399']

def draw_bar(labels, values, title, ylabel, fname, fmt="{:.3f}"):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    bars = ax.bar(labels, values, color=COLORS[:len(labels)], width=0.45)
    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", alpha=0.3)
    for b, v in zip(bars, values):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height(), fmt.format(v),
                ha="center", va="bottom", fontsize=9, fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIG_DIR / fname, dpi=150)
    plt.close(fig)

configs = [s['config'] for s in summary_rows]
draw_bar([LABELS[c] for c in configs], [s['bleu4'] for s in summary_rows], "BLEU-4 theo cấu hình", "BLEU-4", "bleu4_comparison.png")
draw_bar([LABELS[c] for c in configs], [s['rougeL_f1'] for s in summary_rows], "ROUGE-L F1 theo cấu hình", "ROUGE-L", "rougeL_comparison.png")
draw_bar([LABELS[c] for c in configs], [s['bertscore_f1'] for s in summary_rows], "BERTScore F1 theo cấu hình", "BERTScore F1", "bertscore_comparison.png")
draw_bar([LABELS[c] for c in configs], [s['keyword_coverage_pct'] for s in summary_rows], "Keyword Coverage theo cấu hình", "%", "keyword_coverage_comparison.png", fmt="{:.1f}%")
draw_bar([LABELS[c] for c in configs], [s['avg_latency_ms'] for s in summary_rows], "Độ trễ trung bình trên GPU Colab", "ms", "latency_comparison.png", fmt="{:.1f}ms")

# Biểu đồ Recall@4 cho B & D
rag_configs = [s for s in summary_rows if s['config'] in ('B', 'D') and s['recall_at_4_pct'] != 'N/A']
if rag_configs:
    fig, ax = plt.subplots(figsize=(7, 4.5))
    r_labels = [LABELS[s['config']] for s in rag_configs]
    r_vals = [float(s['recall_at_4_pct']) for s in rag_configs]
    bars = ax.bar(r_labels, r_vals, color=['#60a5fa', '#34d399'], width=0.45)
    ax.set_title("Recall@4 theo cấu hình (có RAG)", fontsize=12, fontweight="bold")
    ax.set_ylabel("%")
    ax.set_ylim(0, max(50, max(r_vals) * 1.2))
    ax.grid(axis="y", alpha=0.3)
    for b, v in zip(bars, r_vals):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.8, f"{v:.1f}%",
                ha="center", va="bottom", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "recall_at_4_comparison.png", dpi=150)
    plt.close(fig)

print(f"✅ Đã vẽ và lưu thành công toàn bộ biểu đồ vào: {FIG_DIR}")""")

    # CELL 17: Code
    add_code("""# 📥 1-Click Tải Toàn bộ Kết quả Thực nghiệm về Máy tính
import os
if not os.path.isdir("/content/tdtu-student-assistant/src"):
    raise RuntimeError("❌ Chưa có mã nguồn trong runtime này. Hãy chạy BƯỚC 1 → 5 theo thứ tự (hoặc Runtime → Run all). Nếu Colab vừa bị reset, phải chạy lại từ BƯỚC 1.")
%cd /content/tdtu-student-assistant
import shutil
from google.colab import files

archive_name = "evaluation_results_full"
shutil.make_archive(archive_name, "zip", "docs/evaluation")

print(f"📥 Đang nén và kích hoạt tải về file '{archive_name}.zip'...")
files.download(f"{archive_name}.zip")
print("🎉 Đã hoàn tất đóng gói và xuất kết quả thực nghiệm!")""")

    notebook_data = {
        "cells": cells,
        "metadata": {
            "accelerator": "GPU",
            "colab": {
                "gpuType": "A100",
                "provenance": []
            },
            "language_info": {
                "name": "python"
            }
        },
        "nbformat": 4,
        "nbformat_minor": 0
    }

    target_path = Path("notebooks/archive/colab_gpu_server.ipynb")
    target_path.parent.mkdir(parents=True, exist_ok=True)
    with open(target_path, "w", encoding="utf-8") as f:
        json.dump(notebook_data, f, ensure_ascii=False, indent=1)

    print(f"✅ Đã tạo thành công {target_path} với {len(cells)} cells!")

if __name__ == "__main__":
    create_notebook()
