# Archive: mã đã ngừng dùng

Giữ lại để tham khảo và truy vết, **không nằm trong luồng chạy chính**. Mọi thứ ở đây vẫn có trong lịch sử git.

## scripts/

| File | Vai trò ban đầu | Vì sao đưa vào archive |
|---|---|---|
| `build_qa_1500.py` | Sinh bộ QA 1.500 mẫu từ các khuôn câu | Chỉ có 64 câu trả lời khác nhau cho 1.500 câu hỏi, và tập test trùng hoàn toàn với tập train (rò rỉ dữ liệu). Không dùng làm tập đánh giá. Xem `docs/archive/ke_hoach_hoan_thien.md` (V1) |
| `plot_evaluation_figures.py` | Vẽ biểu đồ BLEU/ROUGE/BERTScore của bản đánh giá v1 | Số liệu v1 dựa trên bộ test bị rò rỉ; bảng và hình hiện sinh bằng `scripts/make_tables.py` (v2). Đầu ra nay ở `docs/archive/evaluation_v1/figures/` |
| `generate_colab_notebook.py` | Sinh `notebooks/archive/colab_gpu_server.ipynb` để đo 4 cấu hình trên Colab | Thay bằng `notebooks/07_danh_gia_v2_a100.ipynb` |
| `update_benchmark_labels.py` | Cập nhật `gold_chunk_ids` và số liệu retrieval một lần | Việc dùng một lần, đã gắn cứng nhiều số liệu; thay bằng `scripts/audit_qa_labels.py` và bộ đánh giá mới |
| `build_full_updated_docx.py` | Dựng file báo cáo Word từ `docs/baocao.md` | Việc dùng một lần cho báo cáo |
| `test_retrieval.py` | Chạy tay kiểm tra truy xuất | Đã có `tests/test_retrieval.py` và `scripts/benchmark_retrieval_comparison.py` |

Các script này đã được sửa đường dẫn theo vị trí mới (`archive/scripts/`), chạy từ thư mục gốc của dự án.

## Các thư mục archive khác

| Nơi | Nội dung | Vì sao |
|---|---|---|
| `notebooks/archive/` | `03_qlora_finetuning.ipynb` (fine-tune v1), `04_evaluate_4configs.ipynb` và `colab_gpu_server.ipynb` (đo v1) | Fine-tune v1 train không có ngữ cảnh RAG; đo v1 dùng bộ test bị rò rỉ và chỉ có BLEU/ROUGE. Thay bằng `06_qlora_finetuning_v2_rag.ipynb` và `07_danh_gia_v2_a100.ipynb` |
| `docs/archive/` | Kế hoạch cũ (`ke_hoach_hoan_thien.md`, `ke_hoach_v3.md`, `finetune_todo.md`), báo cáo tuần, `defense_qa_guide.md` | Gộp thành một kế hoạch duy nhất `docs/ke_hoach.md`; cẩm nang phản biện cũ có các khẳng định đã sai (Config D "khắc phục triệt để ảo giác"), sẽ viết lại ở bước viết luận văn |
| `docs/archive/evaluation_v1/` | Kết quả đánh giá v1 (BLEU, ROUGE, BERTScore trên 225 câu), phân tích "nghịch lý BLEU", hình | Bộ test v1 trùng train; kết quả hiện hành ở `docs/evaluation/v2/` |

## streamlit_frontend/

Giao diện Streamlit cũ, đã được thay bằng giao diện React ở `frontend/`.
Chạy lại: `pip install streamlit` rồi `streamlit run archive/streamlit_frontend/app.py` (cần backend đang chạy ở cổng 8000).

> Thư mục `bin/` (đã bị `.gitignore`) là bản lưu cũ khác của nhóm, không liên quan đến thư mục này.
