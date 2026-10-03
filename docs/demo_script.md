# 🎬 Kịch Bản Demo Trực Tiếp (Live Demo Script) — TDTU Student Assistant

> **Thời lượng khuyến nghị:** 3 – 5 phút  
> **Mục tiêu:** Thể hiện trực quan cho Hội đồng thấy cả 4 tính năng đột phá: **Trích dẫn nguồn chuẩn xác chống ảo giác**, **Phản hồi tức thì qua SSE Streaming**, **Neuro-Symbolic Rule Engine xử lý toán học tất định**, và **Sự khác biệt rõ nét giữa Base model vs Fine-tuned RAG**.

---

## 🛠️ Bước 1: Chuẩn bị Môi trường trước khi lên Bục Bảo vệ

1. Nhấp đúp chuột vào file [`start_all.bat`](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/start_all.bat) (hoặc chạy `./start_all.ps1` trong PowerShell) ở thư mục gốc dự án.
2. Kiểm tra 2 cửa sổ terminal:
   - Backend FastAPI hiển thị: `Application startup complete` trên cổng `8000`.
   - Frontend Vite hiển thị: `Local: http://localhost:3000/`.
3. Mở trình duyệt Chrome ở chế độ toàn màn hình (`F11`) tại địa chỉ: `http://localhost:3000`.
4. Mặc định trên thanh Sidebar chọn: **Config D: Fine-tuned + RAG** (Hệ thống hoàn chỉnh).

---

## 🎯 Bước 2: Trình diễn 4 Tình huống Demo Trọng tâm

### Tình huống 1: Hỏi đáp nghiệp vụ có trích dẫn nguồn chuẩn xác (Anti-Hallucination)
- **Lời dẫn cho Hội đồng:**  
  *"Kính thưa Thầy/Cô, đầu tiên em xin demo khả năng hỏi đáp quy chế tự nhiên. Khi sinh viên hỏi về quy định chuyển ngành, hệ thống sẽ truy xuất tài liệu thực tế và phản hồi kèm căn cứ pháp lý minh bạch."*
- **Câu hỏi nhập vào:**  
  `Em đang thắc mắc về chuyển ngành học, điều kiện chuyển ngành tại TDTU là gì?`
- **Thao tác:** Bấm Gửi hoặc Enter.
- **Điểm nhấn cần chỉ cho Thầy/Cô xem:**
  1. **Tốc độ phản hồi tức thì (SSE Streaming):** Câu trả lời tuôn ra từng chữ ngay lập tức, không để người dùng chờ đợi.
  2. **Bảng Artifact trích dẫn bên phải:** Mở ra thấy ngay tên file PDF `2021_Quy chế tổ chức và quản lý đào tạo.pdf`, số hiệu **Điều 18. Chuyển ngành**, và trích đoạn đối chứng nguyên bản.
  3. **Nhấn mạnh:** Khắc phục hoàn toàn lỗi ảo giác của ChatGPT thông thường (vốn không có quy chế nội bộ TDTU).

---

### Tình huống 2: Đột phá Neuro-Symbolic Rule Engine (Tính toán tất định học vụ)
- **Lời dẫn cho Hội đồng:**  
  *"Điểm yếu cố hữu của các mô hình LLM là khả năng tính toán số học kém và dễ nhầm lẫn ngưỡng quy chế. Hệ thống của em tích hợp thêm Neuro-Symbolic Rule Engine để giải quyết triệt để vấn đề này."*
- **Câu hỏi nhập vào:**  
  `Em học lại 8 tín chỉ trên tổng số 140 tín chỉ, GPA 8.2, ĐRL 85, từng bị khiển trách cấp khoa. Em có bị hạ bậc tốt nghiệp không?`
- **Điểm nhấn cần chỉ cho Thầy/Cô xem:**
  1. Hệ thống thực hiện phép chia chính xác: $8 / 140 = 5.71\% > 5.0\%$.
  2. Nhận diện chuẩn xác: *Khiển trách cấp khoa* **không làm hạ bậc** (chỉ từ Cảnh cáo cấp trường trở lên mới bị hạ).
  3. Kết luận dứt khoát: **BỊ HẠ 1 BẬC TỐT NGHIỆP từ Giỏi xuống Khá** do vượt tỷ lệ 5% tín chỉ học lại.
  4. Trích dẫn đúng: **Điều 31 Quy chế đào tạo 2021**.

---

### Tình huống 3: Kiểm soát ảo giác với câu hỏi Ngoài miền (Out-of-Domain)
- **Lời dẫn cho Hội đồng:**  
  *"Một trợ lý ảo trong môi trường giáo dục phải biết từ chối an toàn khi người dùng hỏi các vấn đề không thuộc phạm vi quy chế, tránh việc AI bịa đặt thông tin gây hoang mang cho sinh viên."*
- **Câu hỏi nhập vào:**  
  `Trường có chính sách hỗ trợ tiền mua xe máy cho sinh viên không?`
- **Điểm nhấn cần chỉ cho Thầy/Cô xem:**
  - Hệ thống từ chối lịch sự, dứt khoát:  
    *"Xin lỗi, tôi không tìm thấy thông tin này trong quy chế của Nhà trường. Quy chế chỉ quy định về các chế độ học bổng, trợ cấp khó khăn..."*

---

### Tình huống 4: Đối sánh trực quan Config C (No RAG) vs Config D (RAG)
- **Lời dẫn cho Hội đồng:**  
  *"Để chứng minh vai trò không thể thay thế của RAG, em xin chuyển sang Config C (chỉ dùng mô hình Fine-tuned, tắt RAG)."*
- **Thao tác:**
  1. Trên Sidebar, bấm chọn **Config C: Fine-tuned, No RAG**.
  2. Nhập lại câu hỏi chuyển ngành hoặc câu hỏi tốt nghiệp.
  3. **Quan sát:** Câu trả lời của Config C trả lời chung chung theo mẫu nhớ, **hoàn toàn không có bảng trích dẫn nguồn bên phải**.
  4. Chuyển lại về **Config D**, gửi lại câu hỏi -> Nguồn trích dẫn xuất hiện đầy đủ, số liệu được neo giữ vững chắc vào văn bản PDF hiện hành.

---

## ⏱️ Bước 3: Kết thúc Demo và Chuyển sang phần Hỏi - Đáp
- *"Kính thưa Thầy/Cô Hội đồng, phần trình diễn trực tiếp của nhóm em đến đây là kết thúc. Em xin sẵn sàng lắng nghe các câu hỏi nhận xét và đóng góp từ Quý Thầy/Cô!"*
