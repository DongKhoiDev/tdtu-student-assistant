# -*- coding: utf-8 -*-
"""Bản nháp sửa nhãn cho các câu trả lời bị scripts/audit_qa_labels.py gắn cờ mức cao / trung bình.

Mỗi đề xuất kèm trích dẫn NGUYÊN VĂN từ chunks.json; script kiểm tra từng trích dẫn có thật
trong chunk (sau khi chuẩn hoá khoảng trắng) và dừng lại nếu không khớp.
Với văn bản scan chưa có trong chunks.json, trích dẫn là bản chép tay từ ảnh trang PDF
và được đánh dấu [SCAN] để người duyệt tự đối chiếu.

Chạy:  python scripts/qa_corrections_draft.py
Ra:    data/processed/qa/audit/corrections_draft.csv   (người duyệt điền cột review_status)
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT_DIR = ROOT / "data" / "processed" / "qa" / "audit"
CHUNKS_FILE = ROOT / "data" / "processed" / "chunks.json"

QC = "2021_Quy chế tổ chức và quản lý đào tạo.pdf"
P = "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_"  # tiền tố chunk_id của quy chế đào tạo

# (chunk_id, trích dẫn nguyên văn) hoặc ("[SCAN] <file> tr.N", bản chép tay)
DRAFTS = {
    "A001": dict(
        verdict="Sai số liệu (ngưỡng thang 4 của Bộ GD&ĐT, không phải quy chế TDTU)",
        article="Điều 17", source=QC,
        gold=[P + "dieu17_khoan1_1", P + "dieu17_khoan2"],
        answer=(
            "Theo Khoản 1 Điều 17 Quy chế tổ chức và quản lý đào tạo (2021), cảnh báo kết quả học tập được xét "
            "theo từng học kỳ chính. Sinh viên còn trong thời hạn khóa học bị cảnh báo khi thuộc một trong các trường hợp: "
            "tổng số tín chỉ đạt trong học kỳ ít hơn 50% khối lượng tín chỉ tối thiểu (trừ học kỳ cuối khóa và sinh viên "
            "chưa đạt trình độ tiếng Anh); điểm trung bình chung học kỳ dưới 2,00 ở học kỳ đầu của khóa học, dưới 2,50 ở "
            "các học kỳ tiếp theo, hoặc dưới 3,00 đối với 2 học kỳ liên tiếp (thang điểm 10); không đăng ký môn học trong "
            "học kỳ (trừ khi đã hoàn thành CTĐT); hoặc, đối với sinh viên chưa đạt tiếng Anh theo quy định đang bị ngưng học các môn "
            "khác ngoại trừ tiếng Anh, không đăng ký học tiếng Anh hoặc không đạt môn tiếng Anh. Sinh viên trễ tiến độ bị cảnh báo nếu "
            "không đăng ký môn học, không đi học và không tham gia hoạt động của Trường trong học kỳ (trừ khi nghỉ học tạm thời hoặc đã "
            "hoàn thành các môn học nhưng chưa đến đợt xét tốt nghiệp). Theo Khoản 2 Điều 17, sinh viên bị cảnh báo kết quả học tập "
            "hai lần liên tiếp sẽ bị buộc thôi học."
        ),
        evidence=[
            (P + "dieu17_khoan1_1", "điểm trung bình chung học kỳ đạt dưới 2,00 đối với học kỳ đầu của khóa học; đạt dưới 2,50 đối với các học kỳ tiếp theo hoặc đạt dưới 3,00"),
            (P + "dieu17_khoan1_1", "đối với sinh viên chưa đạt tiếng Anh theo quy định bị ngưng học các môn học khác ngoại trừ tiếng Anh"),
            (P + "dieu17_khoan1_1", "Đối với sinh viên trễ tiến độ: Sinh viên không đăng ký môn học, không đi học và không tham gia hoạt động của Trường trong học kỳ"),
            (P + "dieu17_khoan2", "Bị cảnh báo kết quả học tập hai lần liên tiếp"),
        ],
        note="Câu cũ dùng 1,00/1,20 và ngưỡng ĐTB tích lũy theo năm: không có trong quy chế TDTU. Rule Engine (academic_rules.yaml) đã đúng.",
    ),
    "A015": dict(
        verdict="Sai thang điểm và sai Điều (thang 4, Điều 16 → thang 10, Điều 26 Bảng 3)",
        article="Điều 26", source=QC,
        gold=[P + "dieu26_khoan3"],
        answer=(
            "Theo Khoản 3 Điều 26 Quy chế tổ chức và quản lý đào tạo (2021), học lực được xếp loại căn cứ vào điểm trung bình "
            "học kỳ, điểm trung bình năm học và điểm trung bình tích lũy theo thang điểm 10 (Bảng 3): Xuất sắc từ 9,00 đến 10,00; "
            "Giỏi từ 8,00 đến cận 9,00; Khá từ 7,00 đến cận 8,00; Trung bình khá từ 6,00 đến cận 7,00; Trung bình từ 5,00 đến "
            "cận 6,00; Yếu từ 4,00 đến cận 5,00; Kém dưới 4,00. Xếp loại học lực nhằm mục đích khen thưởng được thực hiện theo "
            "các quy định khen thưởng của Trường."
        ),
        evidence=[(P + "dieu26_khoan3", "Xuất sắc Từ 9,00 đến 10,00 2 Giỏi Từ 8,00 đến cận 9,00")],
        note="Bỏ gold dieu27 (cách tính ĐTB) vì không liên quan trực tiếp tới xếp loại.",
    ),
    "A047": dict(
        verdict="Không có căn cứ (100%/50% không có trong văn bản nào đã index; sai nguồn)",
        article="Điều 13", source=QC,
        gold=[P + "dieu13_khoan5", P + "dieu16_khoan2", P + "dieu25_khoan4"],
        answer=(
            "Theo Khoản 5 Điều 13 Quy chế tổ chức và quản lý đào tạo (2021), chậm nhất tuần lễ thứ 7 của học kỳ chính "
            "(tuần lễ thứ 2 của học kỳ hè), sinh viên có thể xin rút môn học đã đăng ký nhưng không được hoàn trả lại học phí; "
            "môn học xin rút được nhận điểm R. Trường hợp nghỉ học tạm thời, nếu nộp đơn ít nhất 02 tuần trước khi học kỳ bắt "
            "đầu thì sinh viên được xem xét hủy các môn học và không phải đóng học phí trong học kỳ; nộp đơn sau thời hạn này "
            "thì không được hoàn trả học phí (Khoản 2 Điều 16)."
        ),
        evidence=[
            (P + "dieu13_khoan5", "sinh viên có thể xin phép rút môn học đã đăng ký nhưng không được ho àn trả lại học phí"),
            (P + "dieu16_khoan2", "sinh viên được xem xét hủy các môn học và không phải đóng học phí trong học kỳ"),
        ],
        note=("Đã OCR (P0.4): quydinhhoanphi.pdf là THÔNG BÁO MỨC THU HỌC PHÍ 2025-2026 (bảng giá), KHÔNG phải quy định hoàn phí "
              "như giả định ban đầu; nên không có căn cứ mới cho tỷ lệ hoàn học phí. Chưa tìm thấy văn bản nào về hoàn phí trong kho."),
    ),
    "A050": dict(
        verdict="Sai Điều (Điều 28 → Khoản 6 Điều 31)",
        article="Điều 31", source=QC,
        gold=[P + "dieu31_khoan6", "thongbao_phuong_an_ha_bac_tot_nghiep_VE_fixed_0001"],
        answer=(
            "Theo Khoản 6 Điều 31 Quy chế tổ chức và quản lý đào tạo (2021), đối với sinh viên có kết quả học tập toàn khóa "
            "loại Giỏi hoặc Xuất sắc, thứ hạng tốt nghiệp bị giảm đi một mức nếu: (a) khối lượng các môn học phải học lại vượt "
            "quá 5% so với tổng số tín chỉ quy định cho toàn chương trình; hoặc (b) sinh viên đã bị kỷ luật từ mức cảnh cáo trở "
            "lên trong thời gian học. Theo thông báo của Phòng Đại học (áp dụng từ khóa tuyển sinh 2021), môn học phải học lại "
            "là môn trong bảng điểm tích lũy toàn khóa từng không đạt ở học kỳ 1, 2 (học kỳ hè tính vào học kỳ 2), trừ một số "
            "trường hợp như môn không đạt trong học kỳ dự thính hoặc môn có điểm R; khi bị hạ, loại Giỏi thành Khá, loại Xuất "
            "sắc thành Giỏi."
        ),
        evidence=[
            (P + "dieu31_khoan6", "Khối lượng của các môn học phải học lại vượt quá 5% so với tổng số tín chỉ quy định cho toàn chương trình"),
            (P + "dieu31_khoan6", "Sinh viên đã bị kỷ luật từ mức cảnh cáo trở lên trong thời gian học"),
            ("thongbao_phuong_an_ha_bac_tot_nghiep_VE_fixed_0001", "loại Giỏi thành Khá, loại Xuất sắc thành Giỏi"),
        ],
        note="Nội dung cũ đúng, chỉ sai số Điều. Đặt source về quy chế, giữ thông báo trong gold.",
    ),
    "A052": dict(
        verdict="Sai số liệu (700/1000 → 750 mỗi chứng chỉ) và sai nguồn",
        article="Bảng 2", source="QĐ đào tạo các học phần Cơ sở tin học-TS năm 2022.pdf",
        gold=[],
        answer=(
            "Theo Quy định đào tạo Cơ sở tin học (áp dụng cho sinh viên từ khóa tuyển sinh 2022), chương trình gồm các học phần "
            "Cơ sở tin học 1, 2, 3. Điểm đạt chuẩn đầu ra MOS là 750 điểm cho mỗi chứng chỉ: MOS Word (tương ứng Cơ sở tin học 1), "
            "MOS Excel (Cơ sở tin học 2) và MOS PowerPoint (Cơ sở tin học 3). Để được dự thi chứng chỉ MOS do Trường tổ chức, "
            "sinh viên phải đạt điểm học phần Cơ sở tin học tương ứng từ 5,0 trở lên (thang điểm 10) và nộp đủ phí dự thi."
        ),
        evidence=[
            ("[SCAN] QĐ đào tạo các học phần Cơ sở tin học-TS năm 2022.pdf tr.2, Bảng 2",
             "G01M01 Microsoft Office Word 750 Cơ sở tin học 1; G01M02 Microsoft Office Excel 750 Cơ sở tin học 2; G01M03 Microsoft Office PowerPoint 750 Cơ sở tin học 3"),
            ("[SCAN] QĐ đào tạo các học phần Cơ sở tin học-TS năm 2022.pdf tr.2, Điều 4 khoản 1",
             "Đạt điểm học phần Cơ sở tin học tương ứng (bảng 2) ≥ 5,0 (thang điểm 10)"),
            ("[SCAN] ... tr.3, Điều 6 khoản 1", "Quy định này áp dụng cho sinh viên từ khóa tuyển sinh 2022 trở về sau"),
        ],
        note=("CẦN OCR văn bản này để có gold chunk. Khóa 2021 trở về trước có thể áp dụng quy định khác "
              "(thông báo hạ bậc nhắc 'điểm K chờ nộp chứng chỉ MOS' cho khóa 2021)."),
    ),
    "A004": dict(
        verdict="Sai số liệu và sai Điều (14/25/8 tín chỉ → 10 tín chỉ, 3/2 khối lượng chuẩn, hè 18, dự thính 09; Điều 7 → Điều 12)",
        article="Điều 12", source=QC,
        gold=[P + "dieu12_khoan1_1", P + "dieu12_khoan2"],
        answer=(
            "Theo Điều 12 Quy chế tổ chức và quản lý đào tạo (2021): số tín chỉ tối thiểu cho mỗi học kỳ chính là 10 tín chỉ "
            "(trừ học kỳ cuối khóa học và sinh viên chưa đạt trình độ tiếng Anh); không quy định khối lượng tối thiểu cho học kỳ "
            "hè và học kỳ dự thính. Khối lượng tối đa trong học kỳ chính không vượt quá 3/2 khối lượng trung bình một học kỳ theo "
            "kế hoạch học tập chuẩn; học kỳ hè không vượt quá 18 tín chỉ; học kỳ dự thính không vượt quá 09 tín chỉ."
        ),
        evidence=[
            (P + "dieu12_khoan1_1", "Số tín chỉ tối thiểu cho mỗi học kỳ chính là 10 tín chỉ"),
            (P + "dieu12_khoan2", "không vượt quá 3/2 khối lượng trung bình một học kỳ theo kế hoạch học tập chuẩn"),
            (P + "dieu12_khoan2", "Trong học kỳ hè, sinh viên chỉ được đăng ký khối lượng học tập không vượt quá 18 tín chỉ"),
        ],
        note="Script chỉ báo sai Điều, nhưng cả 3 con số cũ đều sai (14 tín chỉ là điều kiện xét học bổng, không phải tối thiểu đăng ký).",
    ),
    "A005": dict(
        verdict="Sai nội dung và sai Điều (2 tuần/điểm W → tuần 7/điểm R; Điều 8 → Khoản 5 Điều 13)",
        article="Điều 13", source=QC,
        gold=[P + "dieu13_khoan5", P + "dieu25_khoan4"],
        answer=(
            "Theo Khoản 5 Điều 13 Quy chế tổ chức và quản lý đào tạo (2021), chậm nhất tuần lễ thứ 7 của học kỳ chính (tuần lễ "
            "thứ 2 của học kỳ hè), nếu thấy khó khăn có thể dẫn đến kết quả học tập kém, sinh viên có thể xin rút môn học đã đăng ký "
            "nhưng không được hoàn trả học phí. Không được rút các môn đã kết thúc giảng dạy và đã có kết quả đánh giá. Trong học kỳ "
            "chính, số tín chỉ còn lại sau khi rút không được dưới mức tối thiểu tại Khoản 1 Điều 12. Sinh viên nộp đơn trực tuyến "
            "trên Cổng thông tin sinh viên; môn học xin rút nhận điểm R (Khoản 4 Điều 25)."
        ),
        evidence=[
            (P + "dieu13_khoan5", "Chậm nhất là tuần lễ thứ 7 của h ọc kỳ chính, tuần lễ thứ 2 của h ọc kỳ hè"),
            (P + "dieu13_khoan5", "Những môn học xin rút bớt được nhận điểm rút môn học (R) trong bảng điểm học kỳ"),
        ],
        note="Gold cũ (Điều 13 khoản 1–4, Điều 14) không chứa nội dung rút môn.",
    ),
    "A006": dict(
        verdict="Sai nội dung và sai Điều ('điểm C, D', 'điểm mới thay điểm cũ' → điểm cao nhất; Điều 9 → Khoản 2 Điều 15)",
        article="Điều 15", source=QC,
        gold=[P + "dieu15"],
        answer=(
            "Theo Khoản 2 Điều 15 Quy chế tổ chức và quản lý đào tạo (2021), đối với các môn học đã tích lũy, sinh viên có thể đăng ký "
            "học lại để cải thiện kết quả; điểm cao nhất trong các lần học là kết quả chính thức của môn học đó. Điểm cải thiện không "
            "được tính khi xét học bổng khuyến khích học tập, xét khen thưởng học tập và xét khen thưởng cho sinh viên tốt nghiệp "
            "giỏi/xuất sắc."
        ),
        evidence=[
            (P + "dieu15", "Điểm cao nhất trong các lần học sẽ là k ết quả chính thức của môn h ọc đó"),
            (P + "dieu15", "Điểm cải thiện không được tính trong quá trình xét học bổng khuyến khích học tập"),
        ],
        note="",
    ),
    "A007": dict(
        verdict="Sai Điều (Điều 9 → Khoản 1 Điều 15); nội dung cơ bản đúng nhưng thiếu",
        article="Điều 15", source=QC,
        gold=[P + "dieu15"],
        answer=(
            "Theo Khoản 1 Điều 15 Quy chế tổ chức và quản lý đào tạo (2021), môn học có điểm trung bình không đạt sẽ không được tích "
            "lũy. Nếu là môn bắt buộc, sinh viên phải đăng ký học lại; nếu là môn tự chọn, sinh viên có thể học lại hoặc chọn môn tự "
            "chọn khác. Điểm cao nhất trong các lần học lại là kết quả chính thức của môn học. Nếu đã tích lũy đủ tín chỉ của nhóm tự "
            "chọn, sinh viên có quyền nộp đơn đề nghị loại bỏ môn không đạt thuộc cùng nhóm khỏi điểm trung bình chung tích lũy "
            "(nộp ở học kỳ 8 với khóa 4 năm, học kỳ 9 với khóa 4,5 năm, học kỳ 10 với khóa 5 năm)."
        ),
        evidence=[(P + "dieu15", "Các môn học có điểm trung bình môn học không đạt sẽ không được tích lũy")],
        note="'Không đạt' gồm điểm dưới 5,0 (D+, D, F theo Bảng 1 Điều 24), không chỉ điểm F.",
    ),
    "A008": dict(
        verdict="Sai Điều và thiếu/sai điều kiện (Điều 18 → Khoản 1 Điều 16)",
        article="Điều 16", source=QC,
        gold=[P + "dieu16_khoan1_1"],
        answer=(
            "Theo Khoản 1 Điều 16 Quy chế tổ chức và quản lý đào tạo (2021), sinh viên được xin nghỉ học tạm thời và bảo lưu kết quả "
            "đã học khi: được điều động vào lực lượng vũ trang; được cơ quan có thẩm quyền điều động, đại diện quốc gia tham dự các kỳ "
            "thi, giải đấu quốc tế; bị ốm, thai sản hoặc tai nạn phải điều trị thời gian dài có chứng nhận của cơ sở y tế có thẩm quyền; "
            "vì lý do cá nhân khác nhưng phải đã học tối thiểu 01 học kỳ ở Trường, không thuộc diện bị xem xét buộc thôi học hoặc kỷ "
            "luật và có điểm trung bình chung tích lũy không dưới 5,00; hoặc các trường hợp đặc biệt khác do Hiệu trưởng quyết định. "
            "Thời gian nghỉ vì nhu cầu cá nhân được tính vào thời gian học chính thức."
        ),
        evidence=[(P + "dieu16_khoan1_1", "phải đạt điểm trung bình chung tích lũy không dưới 5,00")],
        note="Câu cũ thiếu điều kiện ĐTBTL ≥ 5,00 cho lý do cá nhân.",
    ),
    "A009": dict(
        verdict="Không có căn cứ ('mỗi đợt không quá 01 năm học' không có trong quy chế) và sai Điều",
        article="Điều 16", source=QC,
        gold=[P + "dieu16_khoan1_1", P + "dieu16_khoan2", P + "dieu16_khoan3"],
        answer=(
            "Điều 16 Quy chế tổ chức và quản lý đào tạo (2021) không quy định thời hạn tối đa cho mỗi đợt nghỉ học tạm thời. Thời gian "
            "nghỉ vì nhu cầu cá nhân được tính vào thời gian học chính thức tối đa của khóa học (khoản 2 Điều 5). Sinh viên nộp đơn ít "
            "nhất 02 tuần trước khi học kỳ bắt đầu thì được xem xét hủy các môn học và không phải đóng học phí của học kỳ đó. Hết thời "
            "gian ghi trong quyết định nghỉ học tạm thời mà không nộp đơn nhập học thì bị xem như tự ý bỏ học và bị xử lý theo khoản 2 "
            "Điều 17."
        ),
        evidence=[
            (P + "dieu16_khoan1_1", "Thời gian nghỉ học tạm thời vì nhu cầu cá nhân phải được tính vào thời gian học chính thức"),
            (P + "dieu16_khoan3", "sinh viên không nộp đơn nhập học thì xem như sinh viên tự ý bỏ học"),
        ],
        note="Nếu muốn giữ câu hỏi về 'thời hạn', có thể đổi thành câu hỏi về thủ tục/thời điểm nộp đơn.",
    ),
    "A010": dict(
        verdict="Sai số liệu và sai Điều (03 ngày → 5 ngày làm việc; Điều 13 → Khoản 2 Điều 25)",
        article="Điều 25", source=QC,
        gold=[P + "dieu25_khoan2_p2", P + "dieu25_khoan2_p3"],
        answer=(
            "Theo Khoản 2 Điều 25 Quy chế tổ chức và quản lý đào tạo (2021), sinh viên có lý do chính đáng vắng thi được xét ghi nhận "
            "điểm H (vắng thi có phép) nếu đã hoàn thành các phần bắt buộc của môn học, đã nộp đủ học phí và có tên trong danh sách dự "
            "thi. Do trùng lịch học, lịch thi: nộp đơn Hoãn thi trong thời gian quy định công bố cùng lịch thi; được cử đi thi hoặc tham "
            "gia hoạt động: nộp đơn ngay khi sự việc phát sinh, không trễ hơn ngày vắng thi; ốm đau, tai nạn phải nhập viện hoặc nhà có "
            "tang: nộp đơn trong vòng 5 ngày (ngày làm việc) kể từ ngày vắng thi kèm minh chứng. Điểm H của bài thi cuối kỳ phải được "
            "thay trong 01 năm học kế tiếp, quá hạn sẽ chuyển thành điểm 0."
        ),
        evidence=[
            (P + "dieu25_khoan2_p2", "trong vòng 5 ngày tính từ ngày vắng thi (chỉ tính ngày làm việc)"),
            (P + "dieu25_khoan2_p4", "điểm H được chuyển thành điểm 0"),
        ],
        note="",
    ),
    "A011": dict(
        verdict="Sai nội dung và sai Điều ('phải học lại' không đúng; Điều 13 → Khoản 6 Điều 23, Khoản 6 Điều 25)",
        article="Điều 25", source=QC,
        gold=[P + "dieu23_khoan6", P + "dieu25_khoan6", P + "dieu24_khoan2"],
        answer=(
            "Theo Khoản 6 Điều 23 và Khoản 6 Điều 25 Quy chế tổ chức và quản lý đào tạo (2021), sinh viên đủ điều kiện dự thi, có tên "
            "trong danh sách thi nhưng vắng thi không có lý do chính đáng thì bị coi như đã dự thi một lần và nhận điểm V ở bài thi đó; "
            "điểm V được tính như điểm 0 (Bảng 2 Điều 24). Sinh viên chỉ phải học lại nếu điểm trung bình môn học sau đó không đạt."
        ),
        evidence=[
            (P + "dieu23_khoan6", "Sinh viên vắng thi không phép coi như đã dự thi một lần và nhận điểm V ở bài thi đó"),
            (P + "dieu24_khoan2", "Vắng thi không phép V Tính như điểm 0"),
        ],
        note="Gold cũ (Điều 25 khoản 1–2) nói về điểm F và điểm H, không phải điểm V.",
    ),
    "A012": dict(
        verdict="Sai điều kiện và sai Điều (Điều 21 → Khoản 2 Điều 20)",
        article="Điều 20", source=QC,
        gold=[P + "dieu20_khoan2", P + "dieu20_khoan3"],
        answer=(
            "Theo Khoản 2 Điều 20 Quy chế tổ chức và quản lý đào tạo (2021), sinh viên được đăng ký học cùng lúc chương trình thứ hai khi: "
            "ngành chính của chương trình thứ hai khác ngành của chương trình thứ nhất; đã kết thúc năm thứ nhất và có số tín chỉ tích lũy "
            "lớn hơn số tín chỉ trung bình một năm học theo chương trình chuẩn; tại thời điểm đăng ký đáp ứng một trong hai điều kiện: "
            "(1) học lực theo ĐTBTL từ loại khá trở lên và đáp ứng ngưỡng bảo đảm chất lượng của chương trình thứ hai trong năm tuyển "
            "sinh, hoặc (2) học lực loại trung bình và đáp ứng điều kiện trúng tuyển của chương trình thứ hai trong năm tuyển sinh; không "
            "có điểm rèn luyện xếp loại yếu ở chương trình thứ nhất. Mỗi sinh viên chỉ được xét học cùng lúc hai chương trình 01 lần; "
            "đăng ký bằng đơn trực tuyến trên Cổng thông tin sinh viên (Khoản 3 Điều 20)."
        ),
        evidence=[
            (P + "dieu20_khoan2", "Sinh viên chỉ được xét học cùng lúc hai chương trình 01 (một) lần trong suốt khóa học"),
            (P + "dieu20_khoan2", "Sinh viên không thuộc diện có điểm đánh giá rèn luyện yếu ở chương trình thứ nhất"),
        ],
        note="Câu cũ chỉ cho phép loại Khá; quy chế cho phép cả loại trung bình nếu trúng tuyển chương trình thứ hai.",
    ),
    "A013": dict(
        verdict="Sai điều kiện và sai Điều (Điều 20 → Khoản 1 Điều 18)",
        article="Điều 18", source=QC,
        gold=[P + "dieu18_khoan1_1"],
        answer=(
            "Theo Khoản 1 Điều 18 Quy chế tổ chức và quản lý đào tạo (2021), sinh viên được xem xét chuyển sang chương trình, ngành đào "
            "tạo khác khi có đủ các điều kiện: không đang là sinh viên trình độ năm thứ nhất hoặc năm cuối khóa, không thuộc diện bị xem "
            "xét buộc thôi học và còn đủ thời gian học tập; đạt điều kiện trúng tuyển của chương trình, ngành đào tạo đó trong cùng khóa "
            "tuyển sinh; Trường có đủ điều kiện bảo đảm chất lượng, chưa vượt quá năng lực đào tạo của ngành; được sự đồng ý của các đơn "
            "vị chuyên môn liên quan và của Hiệu trưởng."
        ),
        evidence=[(P + "dieu18_khoan1_1", "Không đang là sinh viên trình độ năm thứ nhất hoặc năm cuối khóa")],
        note="",
    ),
    "A014": dict(
        verdict="Sai Điều và thiếu nội dung chính (Điều 22 → Điều 28; giới hạn 50%)",
        article="Điều 28", source=QC,
        gold=[P + "dieu28"],
        answer=(
            "Theo Điều 28 Quy chế tổ chức và quản lý đào tạo (2021), kết quả học tập đã tích lũy từ một trình độ, ngành, chương trình, "
            "khóa học khác hoặc từ cơ sở đào tạo khác được Trường xem xét công nhận, chuyển đổi sang tín chỉ của các môn học trong chương "
            "trình đào tạo. Khối lượng tối đa được công nhận, chuyển đổi không vượt quá 50% khối lượng học tập tối thiểu của chương trình "
            "đào tạo. Việc công nhận dựa trên đối sánh chuẩn đầu ra, nội dung, khối lượng học tập và cách thức đánh giá; sinh viên nộp đơn "
            "đề nghị vào đầu mỗi học kỳ."
        ),
        evidence=[
            (P + "dieu28", "Khối lượng tối đa được công nhận, chuyển đổi không vượt quá 50% khối lượng học tập tối thiểu của chương trình đào tạo"),
            (P + "dieu28", "Sinh viên nộp đơn đề nghị công nhận kết quả học tập và chuyển đổi tín chỉ đầu mỗi học kỳ"),
        ],
        note="Có văn bản riêng 'Quy dinh cong nhan ket qua hoc chi va chuyen doi tin chi.pdf' (scan, chưa OCR).",
    ),
    "A016": dict(
        verdict="Sai số liệu và sai Điều (đạt từ 4.0 → đạt theo Bảng 1 là từ 5,0; Điều 6 → Khoản 6 Điều 4)",
        article="Điều 4", source=QC,
        gold=[P + "dieu4_khoan6_p2", P + "dieu4_khoan6_p3"],
        answer=(
            "Theo Khoản 6 Điều 4 Quy chế tổ chức và quản lý đào tạo (2021): môn học A là môn tiên quyết của môn học B khi điều kiện bắt "
            "buộc để đăng ký môn B là sinh viên đã đăng ký học và đạt môn A (theo thang điểm đánh giá ở Chương III, đạt là từ 5,0 trở "
            "lên). Môn học A là môn học trước của môn học B khi điều kiện để đăng ký môn B là sinh viên đã đăng ký và được xác nhận học "
            "xong môn A (có thể chưa đạt, trừ trường hợp rút môn học hoặc không đủ điều kiện dự thi cuối kỳ); sinh viên được đăng ký môn "
            "B vào học kỳ tiếp sau học kỳ đã học môn A."
        ),
        evidence=[
            (P + "dieu4_khoan6_p2", "là sinh viên đã đăng ký học và đạt môn h ọc A"),
            (P + "dieu4_khoan6_p3", "đã đăng ký và được xác nhận học xong môn học A (có thể chưa đạt"),
            (P + "dieu24_khoan1", "Trung bình từ 5,0 đến cận 6,0 C 2.0 Không đạt"),
        ],
        note="",
    ),
    "A017": dict(
        verdict="Không có căn cứ ('07 ngày làm việc') và sai Điều (Điều 34 → Điều 29)",
        article="Điều 29", source=QC,
        gold=[P + "dieu29", P + "dieu30_khoan1_1"],
        answer=(
            "Theo Điều 29 Quy chế tổ chức và quản lý đào tạo (2021), để phúc khảo bài thi sinh viên nộp đơn phúc khảo trực tuyến trên "
            "Cổng thông tin sinh viên; quy trình phúc khảo và khiếu nại điểm thực hiện theo quy định về Khảo thí và đo lường kết quả học "
            "tập và Thủ tục phúc khảo bài thi của Trường. Sau khi có kết quả phúc khảo, nếu có nhu cầu xem lại bài thi, sinh viên nộp đơn "
            "xin xem lại bài thi trực tuyến. Theo Khoản 1 Điều 30, điểm thi được công bố trên Cổng thông tin sinh viên tối đa 15 ngày kể "
            "từ ngày thi (không tính ngày nghỉ, lễ, tết)."
        ),
        evidence=[
            (P + "dieu29", "sinh viên nộp đơn phúc khảo trực tuyến trên Cổng thông tin sinh viên"),
            (P + "dieu30_khoan1_1", "Từ ngày thi đến ngày công bố điểm thi trên hệ thống của Trường tối đa là 15 ngày"),
        ],
        note="Thời hạn nộp đơn phúc khảo nằm ở quy định Khảo thí riêng, không có trong kho dữ liệu.",
    ),
    "A049": dict(
        verdict="Sai số liệu và sai Điều (ĐTBTL >= 2.00 → không dưới 5,00 thang 10; Điều 27 → Khoản 2 Điều 31, đã sửa bởi QĐ1276)",
        article="Điều 31", source=QC,
        gold=[P + "dieu31_khoan2"],
        answer=(
            "Theo Khoản 2 Điều 31 Quy chế tổ chức và quản lý đào tạo (2021, sửa đổi bởi QĐ 1276/QĐ-TĐT năm 2022), sinh viên được công "
            "nhận và cấp bằng tốt nghiệp khi: là sinh viên hệ chính quy tập trung đúng ngành cấp bằng; đến thời điểm xét không bị kỷ luật "
            "ở mức đình chỉ học tập hoặc không bị truy cứu trách nhiệm hình sự; có chứng chỉ giáo dục quốc phòng và hoàn thành các môn "
            "học giáo dục thể chất theo quy định của Trường; hoàn tất toàn bộ CTĐT, tích lũy đủ số tín chỉ và có ĐTBTL không dưới 5,00; "
            "đạt các yêu cầu về chuẩn đầu ra của CTĐT; đạt yêu cầu về điểm rèn luyện toàn khóa; đăng ký dự xét tốt nghiệp trên Cổng thông "
            "tin sinh viên; hoàn thành nghĩa vụ học phí và các nghĩa vụ khác với Trường."
        ),
        evidence=[
            (P + "dieu31_khoan2", "có ĐTBTL không dưới 5,00"),
            ("[SCAN] QĐ1276_Sửa đổi, bổ sung QĐ số 1830.pdf tr.1, Điều 1 khoản 2",
             "Sửa đổi, điều chỉnh điều kiện xét công nhận tốt nghiệp tại khoản 2 Điều 31 từ 'có chứng chỉ giáo dục quốc phòng và chứng chỉ giáo dục thể chất' thành 'có chứng chỉ giáo dục quốc phòng và hoàn thành các môn học giáo dục thể chất theo quy định của Trường'"),
        ],
        note="QĐ1276 (18/5/2022) chưa có trong chunks.json, cần OCR và thêm vào kho để RAG trả lời đúng.",
    ),
    "A053": dict(
        verdict="Không có căn cứ (quy chế không có điều khoản 'hoãn xét tốt nghiệp') và sai Điều",
        article="Điều 33", source=QC,
        gold=[P + "dieu31_khoan2", P + "dieu33"],
        answer=(
            "Quy chế tổ chức và quản lý đào tạo (2021) không có điều khoản riêng về hoãn xét tốt nghiệp. Sinh viên chỉ được xét công nhận "
            "tốt nghiệp khi đáp ứng đủ các điều kiện tại Khoản 2 Điều 31 (trong đó có việc đăng ký dự xét tốt nghiệp trên Cổng thông tin "
            "sinh viên). Theo Điều 33, sinh viên chưa đủ điều kiện cấp bằng tốt nghiệp được bảo lưu các môn học có kết quả từ 5,0 trở lên "
            "và được cấp chứng nhận các môn học đã tích lũy trong chương trình đào tạo."
        ),
        evidence=[(P + "dieu33", "Những sinh viên không đủ điều kiện cấp bằng tốt nghiệp được bảo lưu các môn h ọc có kết quả từ 5,0 trở lên")],
        note="Cân nhắc BỎ cặp hỏi–đáp này hoặc đổi câu hỏi thành 'chưa được công nhận tốt nghiệp thì sao'.",
    ),
    "A054": dict(
        verdict="Sai Điều và có khẳng định không có căn cứ ('không tính vào ĐTB'); quy định đã được QĐ1276 sửa",
        article="Điều 31", source=QC,
        gold=[P + "dieu31_khoan2"],
        answer=(
            "Theo Khoản 2 Điều 31 Quy chế tổ chức và quản lý đào tạo (2021), sửa đổi bởi QĐ 1276/QĐ-TĐT năm 2022, một trong các điều "
            "kiện để được công nhận và cấp bằng tốt nghiệp là có chứng chỉ giáo dục quốc phòng và hoàn thành các môn học giáo dục thể "
            "chất theo quy định của Trường."
        ),
        evidence=[
            (P + "dieu31_khoan2", "Có các chứng chỉ giáo dục quốc phòng và chứng chỉ giáo dục thể chất"),
            ("[SCAN] QĐ1276_Sửa đổi, bổ sung QĐ số 1830.pdf tr.1, Điều 1 khoản 2",
             "'có chứng chỉ giáo dục quốc phòng và hoàn thành các môn học giáo dục thể chất theo quy định của Trường'"),
        ],
        note="Câu 'không tính vào điểm trung bình tích lũy' không tìm thấy trong kho; đã bỏ.",
    ),
}


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def main() -> int:
    chunks = {c["chunk_id"]: _norm(c["text"]) for c in json.loads(CHUNKS_FILE.read_text(encoding="utf-8"))}
    by_answer = {r["group_id"]: r for r in csv.DictReader(open(AUDIT_DIR / "audit_by_answer.csv", encoding="utf-8-sig"))}

    rows, errors = [], []
    for gid, d in DRAFTS.items():
        audit = by_answer.get(gid)
        if audit is None:
            errors.append(f"{gid}: không có trong audit_by_answer.csv (chạy lại audit?)")
            continue
        for g in d["gold"]:
            if g not in chunks:
                errors.append(f"{gid}: gold chunk không tồn tại: {g}")
        evidence_lines = []
        for cid, quote in d["evidence"]:
            if cid.startswith("[SCAN]"):
                evidence_lines.append(f"{cid}: «{quote}»")
                continue
            if cid not in chunks:
                errors.append(f"{gid}: chunk trích dẫn không tồn tại: {cid}")
            elif _norm(quote) not in chunks[cid]:
                errors.append(f"{gid}: trích dẫn KHÔNG khớp nguyên văn chunk {cid}: «{quote}»")
            evidence_lines.append(f"{cid}: «{quote}»")
        rows.append({
            "group_id": gid,
            "severity": audit["max_severity"],
            "n_questions": audit["n_questions"],
            "verdict": d["verdict"],
            "example_question": audit["example_question"],
            "old_answer": audit["answer"],
            "corrected_answer": d["answer"],
            "article_suggest": d["article"],
            "source_suggest": d["source"],
            "gold_chunk_ids_suggest": ";".join(d["gold"]),
            "evidence": "\n".join(evidence_lines),
            "reviewer_note": ("[Claude nháp] " + d["note"]).strip(),
            "review_status": "",  # người duyệt điền: ok / sửa / bỏ
            "question_ids": audit["question_ids"],
        })

    missing = [g for g, r in by_answer.items() if r["max_severity"] in ("cao", "trung bình") and g not in DRAFTS]
    if missing:
        errors.append(f"Còn câu bị gắn cờ chưa có nháp: {missing}")
    if errors:
        print("LỖI:\n  " + "\n  ".join(errors))
        return 1

    order = {"cao": 0, "trung bình": 1}
    rows.sort(key=lambda r: (order.get(r["severity"], 2), r["group_id"]))
    out = AUDIT_DIR / "corrections_draft.csv"
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    n_scan = sum(1 for d in DRAFTS.values() for cid, _ in d["evidence"] if cid.startswith("[SCAN]"))
    print(f"Đã ghi {len(rows)} đề xuất → {out}")
    print(f"Trích dẫn đã kiểm tra nguyên văn: {sum(len(d['evidence']) for d in DRAFTS.values()) - n_scan}; "
          f"trích dẫn từ bản scan (cần người đối chiếu): {n_scan}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
