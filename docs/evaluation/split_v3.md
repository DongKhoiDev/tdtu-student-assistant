# Tập kiểm tra v3 (giữ kín) và tập phát triển

Sinh bằng `python scripts/build_split_v3.py` (seed cố định). Câu hỏi thật nằm trong `data/eval/` (không commit); file này chỉ ghi id và mã băm để kiểm tra tập kiểm tra không bị đổi sau khi khóa.

- Kho câu hỏi: 989 câu; bỏ 76 câu của test_v2, 7 câu gần giống test_v2 (R084, R208, R393, R405, R569, R572, R987), 33 câu bị đánh dấu "bỏ" khi rà soát → còn 877 câu; gộp câu gần trùng → 871 câu.
- **Tập kiểm tra v3**: 75 câu · loại {'tra cứu': 45, 'mơ hồ': 2, 'ngoài phạm vi': 6, 'thủ tục': 20, 'tính toán': 2} · có đáp án nháp 75 · cần kiểm tra ẩn danh 8 · sha256 `b8c67762feeb403e`
- **Tập phát triển**: 60 câu · loại {'thủ tục': 14, 'tra cứu': 44, 'tính toán': 2} · có đáp án nháp 26 · cần kiểm tra ẩn danh 7 · sha256 `8ea43ae88d55e509`
  - Sau khi soạn đủ đáp án tham chiếu (11/2026), loại câu được gán lại: {'tra cứu': 32, 'thủ tục': 15, 'ngoài phạm vi': 8, 'mơ hồ': 3, 'tính toán': 2}; 60/60 câu có đáp án tham chiếu, 52 câu có đoạn chuẩn. Mã băm không đổi (chỉ tính trên id và câu hỏi).

**Quy tắc dùng:** chỉnh prompt, bộ đánh giá truy xuất và truy xuất chỉ trên tập phát triển. Tập kiểm tra v3 chỉ chạy hệ thống một lần ở lần thực nghiệm cuối (bước 4 của kế hoạch); trước đó chỉ được soạn và duyệt đáp án tham chiếu.

## Id tập kiểm tra v3

t3_R219, t3_R335, t3_R354, t3_R387, t3_R944, t3_R938, t3_R321, t3_R137, t3_R823, t3_R478, t3_R824, t3_R794, t3_R278, t3_R371, t3_R729, t3_R382, t3_R568, t3_R976, t3_R786, t3_R372, t3_R553, t3_R562, t3_R731, t3_R586, t3_R730, t3_R401, t3_R463, t3_R281, t3_R077, t3_R191, t3_R550, t3_R423, t3_R813, t3_R764, t3_R439, t3_R274, t3_R656, t3_R619, t3_R099, t3_R213, t3_R766, t3_R308, t3_R390, t3_R897, t3_R512, t3_R486, t3_R110, t3_R885, t3_R257, t3_R409, t3_R704, t3_R446, t3_R803, t3_R009, t3_R929, t3_R887, t3_R818, t3_R249, t3_R024, t3_R211, t3_R820, t3_R074, t3_R222, t3_R146, t3_R289, t3_R217, t3_R167, t3_R263, t3_R567, t3_R429, t3_R703, t3_R301, t3_R314, t3_R861, t3_R422

## Id tập phát triển

dev_R154, dev_R460, dev_R388, dev_R863, dev_R744, dev_R141, dev_R645, dev_R505, dev_R970, dev_R471, dev_R605, dev_R935, dev_R769, dev_R837, dev_R958, dev_R642, dev_R726, dev_R499, dev_R811, dev_R192, dev_R893, dev_R244, dev_R322, dev_R892, dev_R975, dev_R579, dev_R691, dev_R155, dev_R607, dev_R654, dev_R661, dev_R895, dev_R940, dev_R549, dev_R919, dev_R621, dev_R836, dev_R317, dev_R542, dev_R871, dev_R339, dev_R002, dev_R686, dev_R973, dev_R888, dev_R971, dev_R519, dev_R268, dev_R529, dev_R236, dev_R102, dev_R210, dev_R131, dev_R157, dev_R500, dev_R285, dev_R334, dev_R068, dev_R450, dev_R787
