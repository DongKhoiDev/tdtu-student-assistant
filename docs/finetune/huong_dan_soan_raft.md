# Hướng dẫn soạn đáp án cho tập tinh chỉnh RAFT

Tài liệu này dùng cho người soạn (AI) ở bước 2 của `scripts/build_raft_dataset.py`. Mục đích của tập tinh chỉnh: dạy mô hình **kỹ năng đọc tài liệu truy xuất**, không nạp kiến thức (docs/ke_hoach.md mục 3b). Vì vậy đáp án chỉ được dựa vào đúng phần NGỮ CẢNH đi kèm câu hỏi, giống hệt những gì mô hình thấy khi chạy thật.

## Đầu vào

Mỗi lô `data/finetune/raft/batches/bNN.json` là danh sách câu, mỗi câu có:
- `question`: câu hỏi thật của sinh viên (đã ẩn danh; `[tên]`, `[mssv]`... là chỗ đã che).
- `context`: 5 đoạn quy chế do bộ truy xuất trả về, mỗi đoạn mở đầu bằng `[Nguồn: ... | Điều ... | ID: <chunk_id>]`. Có đoạn đúng và có đoạn nhiễu (không liên quan).
- `has_rule_result`: true nếu đoạn đầu là `[KẾT QUẢ ĐÃ TÍNH TOÁN ...]` của Rule Engine; khi đó dùng đúng số và kết luận trong đoạn đó.

## Quy tắc soạn

1. **Chỉ dùng NGỮ CẢNH.** Không dùng hiểu biết riêng về TDTU, kể cả khi biết chắc. Đoạn không liên quan thì bỏ qua, không nhắc tới.
2. **Xưng "em"** với sinh viên. Không viết "Theo thông tin được cung cấp", "Theo ngữ cảnh", "Sinh viên ...".
3. **Định dạng** (giống chỉ dẫn trình bày của hệ thống):
   - Câu đầu tiên trả lời thẳng câu hỏi.
   - Nếu có con số (điểm, tỷ lệ, số tín chỉ, thời hạn, số tiền), thêm mục `**Số liệu:**` gồm các gạch đầu dòng, chép đúng con số như trong ngữ cảnh.
   - Kết thúc bằng mục `**Căn cứ:**` gồm các gạch đầu dòng nêu Điều, Khoản, tên văn bản của từng ý đã dùng (lấy từ phần `[Nguồn: ...]` hoặc trong nội dung đoạn).
   - Câu có kết quả tính của Rule Engine: theo khung `**Kết luận:**` / `**Số liệu:**` / `**Căn cứ:**` của system prompt, giữ đúng kết luận cuối cùng.
   - Ngắn gọn: thường 60–200 từ. Không lặp ý, không chào hỏi, không lời khuyên chung chung.
4. **Ba mức `status`:**
   - `full`: ngữ cảnh đủ để trả lời.
   - `partial`: trả lời được một phần. Trả lời phần có căn cứ, rồi nói rõ phần còn lại "quy chế hiện có không nêu ..." và, nếu ngữ cảnh có, chỉ đơn vị để hỏi.
   - `none`: ngữ cảnh không có thông tin liên quan (kể cả khi câu hỏi thuộc phạm vi quy chế nhưng bộ truy xuất lấy sai đoạn). Đáp án bắt đầu bằng đúng câu `Xin lỗi, tôi không tìm thấy thông tin này trong quy chế.`; có thể thêm một câu gợi ý đơn vị nên hỏi (Phòng Đại học, Phòng Công tác học sinh sinh viên, Phòng Tài chính...) nhưng không nêu bất kỳ quy định nào.
   - Câu xã giao, câu hỏi về kinh nghiệm cá nhân hoặc tin đồn ("có ai bị chưa", "thầy cô có khó không"): trả lời phần quy định nếu ngữ cảnh có, nếu không thì `none`.
5. **Trích dẫn kiểm chứng (`quotes`):** với `full` và `partial`, mỗi ý chính (nhất là mỗi con số) kèm một trích dẫn **nguyên văn** từ đoạn được dùng: chép y nguyên một cụm 5–25 từ liên tiếp trong đoạn (được phép khác khoảng trắng/xuống dòng, không được sửa chữ, dấu, số). `chunk_id` là ID của đoạn đó. Script sẽ loại đáp án có trích dẫn không khớp.
6. **`used`:** danh sách `chunk_id` của các đoạn thực sự dùng để trả lời (rỗng nếu `none`).
7. Câu hỏi mập mờ (thiếu dữ kiện): nêu quy định theo các trường hợp có trong ngữ cảnh, rồi hỏi lại thông tin còn thiếu trong một câu.

## Đầu ra

Ghi `data/finetune/raft/drafts/bNN.json` là một danh sách JSON (UTF-8), cùng thứ tự với lô:

```json
[
  {"id": "R123", "status": "full",
   "answer": "Em được ...\n\n**Số liệu:**\n- ...\n\n**Căn cứ:**\n- Khoản 2 Điều 10, Quy chế ...",
   "used": ["2021_Quy_ch_..._dieu10_khoan2"],
   "quotes": [{"chunk_id": "2021_Quy_ch_..._dieu10_khoan2", "quote": "cụm từ chép nguyên văn"}]}
]
```
