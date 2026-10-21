# -*- coding: utf-8 -*-
"""Viết lại đáp án loại "thủ tục" theo đúng tình huống của từng câu hỏi, nêu đúng đơn vị phụ trách (lấy từ tài liệu
"Thông tin phòng ban" và các quy định) cùng thời hạn/quy trình nếu quy chế có ấn định.

Mỗi nhóm = (danh sách id câu hỏi, đáp án, trích dẫn). Câu thủ tục chưa có nhóm dùng đáp án dự phòng (hỏi Văn phòng Tư vấn
và hỗ trợ sinh viên). Ghi đè trực tiếp vào các file data/raw_question_drafts*.json.
Chạy:  python scripts/tailor_procedural_answers.py  rồi scripts/verify_drafts.py
"""

from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_"
PB = "17_Thong_tin_phong_ban_fixed_"
TSNN = "15_2018_Quy_dinh_ve_hoat_dong_tap_su_nghe_nghiep_dieu"
MOS5 = "Q_o_t_o_c_c_h_c_ph_n_C_s_tin_h_c_TS_n_m_2022_dieu5_khoan"
APTIS = "Quy_t_nh_b_sung_danh_m_c_ch_ng_ch_ti_ng_Anh_2023_Aptis_Esol_dieu"


def Q(c, q):
    return {"chunk_id": c, "quote": q}


# ---- đơn vị (trích từ tài liệu thông tin phòng ban) ----
TVHS = "Văn phòng Tư vấn và hỗ trợ sinh viên (Phòng E0001, tuvanhocduong@tdtu.edu.vn, ĐT (028) 22477215)"
PDH = "Phòng Đại học (Phòng A0005, phongdaihoc@tdtu.edu.vn, ĐT (028) 37755051)"
PCTSV = "Phòng Công tác học sinh - sinh viên (Phòng A0003, desa@tdtu.edu.vn, ĐT (028) 37755054)"
PTC = "Phòng Tài chính (Phòng A0007, ĐT (028) 37755070)"
PKT = "Phòng Khảo thí và Kiểm định chất lượng (Phòng A0302, dtqa@tdtu.edu.vn, ĐT (028) 37755042)"
GDQP = "Trung tâm Giáo dục Quốc phòng an ninh (Phòng M003, gdqp-an@tdtu.edu.vn, ĐT (028) 37755109)"
FSS = "Khoa Khoa học thể thao (Phòng 107A Nhà Thi đấu, fss@tdtu.edu.vn, ĐT (028) 37755026)"
LIFE = "Bộ môn Kỹ năng (Lầu 10A, lifeskills@tdtu.edu.vn, ĐT (028) 37755049)"
HTDN = "Trung tâm hợp tác Doanh nghiệp và cựu sinh viên (Phòng C003, htdn@tdtu.edu.vn, ĐT (028) 37761042)"
DT = "Phòng Điện toán – Máy tính (Phòng A0404, phongdientoan@tdtu.edu.vn, ĐT (028) 37755056)"

E_TVHS = [Q(PB + "0002", "đăng ký kế hoạch học tập, đăng ký môn học, thời khóa biểu, lịch thi"), Q(PB + "0003", "Phòng E0001")]
E_DH = [Q(PB + "0002", "Giải quyết các trường hợp trở ngại trong các ngày thi, cấp các loại bảng điểm")]
E_CTSV = [Q(PB + "0004", "Đánh giá rèn luyện của sinh viên."), Q(PB + "0004", "Cấp các loại giấy xác nhận thông tin sinh viên.")]
E_GDQP = [Q(PB + "0009", "Trung tâm Giáo dục Quốc phòng an ninh M003")]
E_FSS = [Q(PB + "0009", "Khoa học thể thao 107A-Nhà Thi đấu")]
E_LIFE = [Q(PB + "0009", "Bộ môn Kỹ năng Lầu 10A")]

Q_DKMH = Q(P + "dieu13_khoan3", "Sau thời gian trên, kết quả đăng ký môn học")
Q_THEMNHOM = Q(P + "dieu14", "Trường sẽ mở thêm nhóm môn học để sinh viên đăng ký bổ sung")
Q_15 = [Q(P + "dieu30_khoan1_1", "Từ ngày thi đến ngày công bố điểm thi trên hệ thống của Trường tối đa là 15 ngày (không tính ngày nghỉ, ngày lễ, tết)"),
        Q(P + "dieu23_khoan4", "trường hợp ngoại lệ công bố trễ hơn thời gian quy định do Hiệu trưởng quyết định")]
Q_GDQP_TN = Q(P + "dieu31_khoan2", "Có các chứng chỉ giáo dục quốc phòng và chứng chỉ giáo dục thể chất")
Q_GIAHAN_QP = Q(P + "dieu5", "trường hợp chưa đủ điều kiện tốt nghiệp do chưa đạt chứng chỉ Giáo dục quốc phòng - an ninh, giáo dục thể chất được xét gia hạn thêm 01 năm")
Q_MOS_NOP = Q(MOS5 + "1", "Sinh viên nộp chứng chỉ MOS Word, MOS Excel, MOS PowerPoint quốc tế")
Q_MOS_THI = Q(MOS5 + "1", "Sinh viên đạt điểm bài thi Cơ sở tin học (> 5,0 điểm) được miễn học")
Q_TA_MIEN = Q("Q_o_t_o_ti_ng_Anh_cho_ch_ng_tr_nh_ti_u_chu_n_TS_2022_dieu4_p1", "Mức điểm xét miễn được quy định theo Bảng 4, Bảng 5, Bảng 6")

GROUPS = []


def g(ids, answer, evidence, note=""):
    GROUPS.append((ids.split(), answer, evidence, note))


# ---------- chứng chỉ tiếng Anh ----------
g("R238",
  "Quy chế hiện hành không ấn định thời gian duyệt chứng chỉ MOS. Sinh viên nộp chứng chỉ MOS quốc tế theo thông báo của Trường và dự bài thi đánh giá học phần Cơ sở tin học tương ứng; tình trạng hồ sơ bạn hỏi tại " + PDH + ".",
  [Q_MOS_NOP, Q_MOS_THI])
g("R815 R241",
  "Quy chế hiện hành không ấn định thời gian duyệt hồ sơ miễn học phần tiếng Anh hoặc nộp chứng chỉ. Nếu bạn cần kết quả để kịp đủ điều kiện đăng ký môn (ví dụ TSNN, kỹ năng thực hành chuyên môn), hãy nộp hồ sơ sớm theo thông báo và hỏi tình trạng hồ sơ tại "
  + PDH + " hoặc " + TVHS + ".", E_DH)
g("R817 R819 R830 R824",
  "Chứng chỉ/bảng điểm tiếng Anh quốc tế còn giá trị thời hạn được xét miễn các học phần tiếng Anh theo bảng mức điểm trong quy định đào tạo tiếng Anh của khóa. Đơn miễn nộp trực tuyến theo thông báo của Phòng Đại học; mẫu đơn, nơi nộp và giấy tờ kèm theo bạn hỏi tại "
  + PDH + " hoặc " + TVHS + ".", [Q_TA_MIEN])
g("R823 R828 R167 R261",
  "Chứng chỉ Aptis ESOL đã được bổ sung vào danh mục chứng chỉ tiếng Anh quốc tế tương đương để xét miễn và chuẩn đầu ra cho sinh viên đại học khóa tuyển sinh 2022 trở về trước. Mức điểm xét miễn và yêu cầu chuẩn đầu ra (kể cả điểm từng kỹ năng) được thực hiện theo quy định đào tạo tiếng Anh của từng khóa tuyển sinh, nên bạn đối chiếu bảng mức điểm của khóa mình hoặc hỏi " + TVHS + ".",
  [Q(APTIS + "1", "chứng chỉ Aptis ESOL vào danh mục các chứng chỉ tiếng Anh quốc tế tương đương"),
   Q(APTIS + "1", "khóa tuyển sinh 2022 trở về trước"),
   Q(APTIS + "2", "được thực hiện theo quy định đào tạo tiếng Anh của từng khoá tuyển sinh")],
  "Bảng mức điểm cụ thể từng khóa không có trong dữ liệu.")
g("R262",
  "Mức điểm xét miễn học phần tiếng Anh và chuẩn đầu ra được thực hiện theo quy định đào tạo tiếng Anh của từng khóa tuyển sinh; chứng chỉ PET có được dùng cho khóa K26 hay không bạn đối chiếu bảng chứng chỉ của khóa hoặc hỏi " + TVHS + ".",
  [Q(APTIS + "2", "được thực hiện theo quy định đào tạo tiếng Anh của từng khoá tuyển sinh")])
g("R825 R246 R833",
  "Quy chế hiện hành không nêu nơi đăng ký thi hoặc cách nộp kết quả chứng chỉ này. Bạn hỏi Văn phòng Tư vấn và hỗ trợ sinh viên (Phòng E0001, tuvanhocduong@tdtu.edu.vn) hoặc Trung tâm Ngôn ngữ sáng tạo (Phòng E0012, clc@tdtu.edu.vn, ĐT (028) 37755064).",
  [Q(PB + "0009", "Trung tâm Ngôn ngữ sáng tạo (CLC) E0012")])
g("R237",
  "Hạn xét điều kiện đăng ký TSNN do Khoa và Phòng Đại học ấn định. Nếu chưa đủ chứng chỉ tiếng Anh vào thời điểm đó, bạn làm đơn đề nghị xét muộn gửi Khoa và hỏi " + TVHS + " về điều kiện ràng buộc của môn TSNN.",
  [Q(P + "dieu13_khoan2", "sinh viên chỉ được đăng ký nếu bảo đảm điều kiện")])
g("R230",
  "Môn Tập sự nghề nghiệp chỉ được đăng ký nếu sinh viên bảo đảm điều kiện ràng buộc của môn học (trong đó có thể có yêu cầu về chứng chỉ tiếng Anh theo quy định của Khoa). Bạn hỏi Khoa quản lý ngành hoặc " + TVHS + " về điều kiện cụ thể của mình.",
  [Q(P + "dieu13_khoan2", "sinh viên chỉ được đăng ký nếu bảo đảm điều kiện")])
g("R129 R134 R118 R146 R145",
  "Trường hợp tiếng Anh dự bị bị cấm thi (không đủ điều kiện dự thi) hoặc vắng thi, kết quả được ghi nhận theo điểm đặc biệt (F, V tính như điểm 0) và sinh viên học lại theo lộ trình tiếng Anh. Việc thi vượt cấp hay nộp chứng chỉ để miễn trong trường hợp này quy chế hiện hành không nêu; bạn hỏi " + TVHS + ".",
  [Q(P + "dieu24_khoan2", "Không đủ điều kiện dự thi F Tính như điểm 0")])

# ---------- MOS / Cơ sở tin học ----------
g("R233 R239 R243 R839 R837 R796",
  "Sinh viên nộp chứng chỉ MOS quốc tế (MOS Word, Excel, PowerPoint đạt chuẩn đầu ra) theo thông báo của Trường để xin xét miễn; vẫn phải nộp chi phí và dự bài thi đánh giá học phần Cơ sở tin học tương ứng, đạt trên 5,0 điểm thì được miễn học. Hồ sơ cụ thể bạn hỏi " + PDH + ".",
  [Q_MOS_NOP, Q_MOS_THI], "Văn bản khóa TS 2022; việc nhận chứng chỉ thi ở đơn vị ngoài (IIG) không được nêu.")
g("R814",
  "Còn kịp. Trong quá trình học, sinh viên đạt học phần Cơ sở tin học 1, 2, 3 và nộp chứng chỉ MOS Word, Excel, PowerPoint tương ứng thì được xét miễn đầu ra Cơ sở tin học tương ứng. Bạn nộp hồ sơ theo thông báo của " + PDH + ".",
  [Q(MOS5 + "2", "Trong quá trình học, sinh viên đạt học phần Cơ sở tin học 1, 2, 3 và nộp chứng chỉ")])
g("R387",
  "Chứng chỉ MOS nộp sau khi đã đạt học phần Cơ sở tin học dùng để xét miễn đầu ra Cơ sở tin học tương ứng; quy chế hiện hành không nêu việc nộp chứng chỉ thay thế điểm học phần đã có. Bạn hỏi " + PDH + " trước khi đi học MOS.",
  [Q(MOS5 + "2", "Trong quá trình học, sinh viên đạt học phần Cơ sở tin học 1, 2, 3 và nộp chứng chỉ")])
g("R786",
  "Sinh viên không đủ điều kiện dự thi học phần Cơ sở tin học bị ghi điểm F cuối kỳ và phải đăng ký học lại học phần này. Việc tự thi MOS rồi nộp chứng chỉ không thay cho điều đó theo quy định; bạn hỏi " + PDH + " để chắc chắn.",
  [Q("Q_o_t_o_c_c_h_c_ph_n_C_s_tin_h_c_TS_n_m_2022_dieu3_khoan2", "Sinh viên phải đăng ký học lại học phần Cơ sở tin học")])
g("R235 R244 R256",
  "Quy chế hiện hành không quy định nhà trường cấp lại chứng chỉ MOS. Chứng chỉ do đơn vị tổ chức thi cấp, nên để cấp lại hoặc lấy bản mềm bạn liên hệ đơn vị đã tổ chức kỳ thi; sau đó nộp lại cho Phòng Đại học theo thông báo.",
  [Q(MOS5 + "1", "Sinh viên nộp chứng chỉ MOS Word, MOS Excel, MOS PowerPoint quốc tế")])
g("R264",
  "Nếu bạn đã đạt đủ ba chứng chỉ mà chỉ nhận được thông báo cho hai chứng chỉ, bạn đối chiếu với " + PKT + " (đơn vị quản lý cấp phát văn bằng – chứng chỉ) để được xác nhận chứng chỉ còn lại.",
  [Q(PB + "0001", "Công tác quản lý cấp phát văn bằng – chứng chỉ")])
g("R117", "Điều kiện dự thi chứng chỉ MOS do Trường tổ chức gồm đạt điểm học phần Cơ sở tin học tương ứng và nộp đủ phí dự thi. Việc nộp bằng khi bị cấm thi môn học bạn hỏi " + PDH + ".", [])

# ---------- GDQP ----------
g("R236 R240 R245 R248 R249 R250 R255 R257 R259 R234",
  "Chứng chỉ Giáo dục quốc phòng và chứng chỉ giáo dục thể chất là điều kiện để được công nhận tốt nghiệp, và nếu chưa đạt thì được xét gia hạn thêm 01 năm. Đợt nhận, lệ phí và thời hạn nhận/đóng được thông báo theo từng đợt; nếu lỡ hạn hoặc cần cấp lại, bạn liên hệ " + GDQP + ".",
  [Q_GDQP_TN, Q_GIAHAN_QP] + E_GDQP, "Hạn nhận và lệ phí cụ thể không có trong dữ liệu.")
g("R252 R253",
  "Điều kiện công nhận tốt nghiệp gồm có chứng chỉ giáo dục quốc phòng, giáo dục thể chất, đạt chuẩn đầu ra và đăng ký dự xét tốt nghiệp trên Cổng thông tin sinh viên. Quy chế hiện hành không nêu phải nộp lại bản chứng chỉ nào khi xét; bạn hỏi " + PDH + " để biết hồ sơ xét đợt của mình.",
  [Q_GDQP_TN, Q(P + "dieu31_khoan2", "Đăng ký dự xét tốt nghiệp trên Cổng thông tin sinh viên")])

# ---------- bơi / thể chất ----------
g("R600 R794 R818 R820 R821 R822 R827 R831 R832 R834 R835 R838 R975 R458 R062",
  "Môn bơi thuộc giáo dục thể chất, một điều kiện tốt nghiệp. Hồ sơ xin miễn hoặc đổi hình thức thi (kèm giấy xác nhận y tế hợp lệ), mẫu đơn, nơi nộp và thời hạn khám bạn hỏi trực tiếp " + FSS + "; quy chế hiện hành không quy định mẫu giấy hay thời hạn.",
  [Q_GDQP_TN] + E_FSS, "Cho rằng Khoa Khoa học thể thao phụ trách môn bơi là suy luận từ danh sách đơn vị; reviewer xác nhận.")

# ---------- kỹ năng mềm ----------
g("R154 R161 R171 R172 R175 R177 R180 R183",
  "Yêu cầu bài báo cáo, định dạng và cách nộp bài của môn kỹ năng do giảng viên môn học công bố (thường trên hệ thống học tập); quy chế chung không quy định chi tiết. Bạn hỏi giảng viên/trợ giảng hoặc " + LIFE + ".", E_LIFE)
g("R173",
  "Lịch học môn kỹ năng do Bộ môn xếp; quy chế chung không nêu cách dời lịch. Bạn nộp đơn xin vắng hoặc xin đổi lớp kèm lý do cho " + LIFE + " trước ngày học.", E_LIFE)
g("R170 R176 R182 R155 R185",
  "Việc môn kỹ năng đã học nhưng sơ đồ đào tạo chưa chuyển màu xanh phụ thuộc kết quả được cập nhật vào hệ thống sau khi có điểm; điểm thi được công bố tối đa 15 ngày kể từ ngày thi. Nếu quá thời gian này chưa cập nhật, bạn hỏi " + LIFE + " hoặc " + TVHS + ".",
  Q_15 + E_LIFE)

# ---------- kỹ năng thực hành chuyên môn ----------
g("R159 R179",
  "Điểm thi được công bố trên Cổng thông tin sinh viên trong tối đa 15 ngày kể từ ngày thi (không tính ngày nghỉ, ngày lễ, tết); trường hợp ngoại lệ do Hiệu trưởng quyết định. Quá thời hạn mà chưa có điểm, bạn hỏi " + PKT + ".", Q_15)
g("R158 R166 R157",
  "Kỹ năng thực hành chuyên môn được kiểm tra song song với TSNN và được xét riêng như điều kiện đủ để bảo đảm chuẩn đầu ra, nên chưa đạt thì phải thực hiện lại. Lịch thi lại, nội dung ôn tập do Khoa tổ chức công bố; bạn hỏi Khoa quản lý ngành hoặc " + TVHS + ".",
  [Q(TSNN + "6_khoan2", "Song song TSNN, SV còn phải được kiểm tra Kỹ năng thực hành chuyên môn"),
   Q(TSNN + "6_khoan4", "Điểm kỹ năng thực hành chuyên môn được xét riêng như là điều kiện đủ")])
g("R156",
  "Lệ phí dự thi do Phòng Tài chính thu theo thông báo; nếu lỡ nộp, bạn hỏi " + PTC + " và Khoa về việc nộp bổ sung hoặc đăng ký đợt thi sau.", [])

# ---------- TSNN ----------
g("R081 R088 R094 R106 R112 R115 R103",
  "Sinh viên đủ điều kiện TSNN đăng ký trên hệ thống thông tin sinh viên; các trường hợp ngoại lệ (đăng ký muộn, hoãn...) do Phòng Đại học nhận và xử lý đơn. Sau đó sinh viên đóng học phí học phần TSNN. Bạn nộp đơn qua Khoa kèm lý do và hỏi thêm tại " + PDH + ".",
  [Q(TSNN + "7", "SV đủ điều kiện TSNN đăng ký TSNN trên trang hệ thống thông tin sinh viên"),
   Q(TSNN + "7", "Phòng đại học nhận và xử lý đơn đăng ký TSSN cho các trường hợp ngoại lệ")])
g("R086 R076",
  "Thời gian TSNN tối thiểu 02 tháng liên tục và tối đa là nguyên một học kỳ; mốc bắt đầu/kết thúc cụ thể của từng đợt do Khoa và đơn vị tiếp nhận thông báo. Thời gian ghi trên giấy tiếp nhận, nhật ký và báo cáo bạn thống nhất với đơn vị tiếp nhận và giảng viên giám sát.",
  [Q(TSNN + "2", "tháng liên tục; tối đa là nguyên 1 học kỳ")])
g("R104",
  "Quy định TSNN yêu cầu sinh viên làm việc thực tế như một nhân viên tại đơn vị tiếp nhận, tối thiểu 02 tháng liên tục. Việc vừa TSNN vừa học môn khác không được quy chế chung nêu rõ; bạn hỏi Khoa quản lý ngành hoặc " + TVHS + ".",
  [Q(TSNN + "2", "tháng liên tục; tối đa là nguyên 1 học kỳ")])
g("R078 R101 R085 R109",
  "Đề tài, nội dung và hình thức báo cáo TSNN do Khoa và giảng viên giám sát hướng dẫn; hệ số và tiêu chí đánh giá nằm trong đề cương chi tiết môn học. Sinh viên liên hệ thường xuyên với giảng viên giám sát để báo cáo và được hỗ trợ trong quá trình TSNN.",
  [Q(TSNN + "6_khoan1_1", "Hệ số và tiêu chí đánh giá của các cột điểm thành phần được quy định cụ thể trong Đề cương"),
   Q(TSNN + "11", "liên hệ thường xuyên với giảng viên giám sát để báo cáo và được hỗ trợ trong quá trình TSNN")])
g("R089",
  "Môn TSNN chỉ được đăng ký nếu sinh viên bảo đảm điều kiện ràng buộc của môn học; khi còn nợ môn ràng buộc, bạn hỏi Khoa về khả năng đăng ký hoặc học trước.",
  [Q(P + "dieu13_khoan2", "sinh viên chỉ được đăng ký nếu bảo đảm điều kiện")])
g("R092 R074",
  "Khối lượng đăng ký tối đa mỗi học kỳ chính không vượt quá 3/2 khối lượng trung bình một học kỳ theo kế hoạch học tập chuẩn; học kỳ hè không quá 18 tín chỉ. Việc dồn nhiều môn (KTCN, kỹ năng thực hành chuyên môn, TSNN, đồ án) trong cùng kỳ còn phụ thuộc điều kiện ràng buộc của Khoa.",
  [Q(P + "dieu12_khoan2", "không vượt quá 3/2 khối lượng trung bình một học kỳ theo kế hoạch học tập chuẩn"),
   Q(P + "dieu12_khoan2", "Trong học kỳ hè, sinh viên chỉ được đăng ký khối lượng học tập không vượt quá 18 tín chỉ")])

# ---------- đăng ký môn ----------
g("R020 R025 R060 R135 R267 R162 R069 R083",
  "Việc đăng ký môn học thực hiện theo kế hoạch và thời gian do Trường công bố. Sau thời gian đăng ký, kết quả được cố định và chỉ được điều chỉnh khi có lý do chính đáng như nhóm môn học bị hủy; nếu nhiều sinh viên có nguyện vọng và Khoa/Bộ môn chấp thuận, Trường có thể mở thêm nhóm để đăng ký bổ sung. Bạn theo dõi thông báo đợt đăng ký bổ sung và hỏi " + TVHS + ".",
  [Q_DKMH, Q_THEMNHOM] + E_TVHS[:1])
g("R022",
  "Điểm môn học được Phòng Khảo thí và Kiểm định chất lượng cập nhật và công bố trên Cổng thông tin sinh viên trong tối đa 15 ngày kể từ ngày thi; ô môn học đổi màu khi hệ thống ghi nhận đạt. Nếu quá thời hạn mà chưa cập nhật, bạn hỏi " + PKT + " hoặc " + TVHS + ".", Q_15)

# ---------- bảo lưu ----------
g("R192 R203 R204 R216",
  "Sinh viên nộp đơn Nghỉ học tạm thời cho Trường ít nhất 02 tuần trước khi học kỳ bắt đầu. Việc tư vấn học vụ về nghỉ học tạm thời do " + TVHS + " hỗ trợ; bạn liên hệ để biết mẫu đơn, giấy tờ kèm theo (ví dụ giấy chứng nhận sức khỏe) và nơi nộp.",
  [Q(P + "dieu16_khoan2", "Sinh viên nộp đơn Nghỉ học tạm thời cho Trường ít nhất 02 tuần trước khi học kỳ"),
   Q(PB + "0002", "việc quản lý học vụ như: nghỉ học tạm thời")])
g("R209",
  "Chuyển trường không làm bằng đơn bảo lưu. Sinh viên được xem xét chuyển trường khi đủ điều kiện (không đang là sinh viên năm nhất hoặc năm cuối, đạt điều kiện trúng tuyển của ngành tại nơi chuyển đến, nơi đến đủ điều kiện đào tạo) và được hiệu trưởng hai trường đồng ý. Thủ tục cụ thể bạn hỏi " + TVHS + ".",
  [Q(P + "dieu18_khoan2", "Được sự đồng ý của hiệu trưởng Trường xin chuyển đi và Trường xin chuyển đến")])
g("R196 R214",
  "Quy chế hiện hành không nêu việc Trường thông báo cho phụ huynh khi sinh viên nghỉ học tạm thời hay xử lý các học phần/chứng chỉ đang học dở (MOS, tiếng Anh). Bạn hỏi " + TVHS + " để được tư vấn trước khi làm đơn.", [])

# ---------- học bổng / khen thưởng ----------
g("R014 R038 R045 R021 R031",
  "Học bổng được cấp vào cuối học kỳ/năm học tùy từng loại học bổng khi sinh viên có kết quả học tập xét từ 5.0 và kết quả rèn luyện từ 50 trở lên. Ngày công bố kết quả và ngày nhận tiền không có trong quy chế; bạn theo dõi thông báo kết quả xét và hỏi " + PCTSV + ".",
  [Q("H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0021", "kết quả rèn luyện từ 50 trở lên"),
   Q("Quy_ch_C_ng_t_c_sinh_vi_n_dieu12", "Tổ chức thực hiện việc xét học bổng, khen thưởng, hỗ trợ sinh viên theo quy định của Trường")])
g("R049 R050 R058 R063",
  "Việc xét học bổng, khen thưởng và thư khen do Phòng Công tác học sinh - sinh viên tổ chức cùng Khoa. Thư khen xem ở mục nào trên Cổng thông tin sinh viên, hạn mức theo hệ đào tạo hoặc số suất của từng Khoa quy chế chung không nêu; bạn hỏi " + PCTSV + ".",
  [Q("Quy_ch_C_ng_t_c_sinh_vi_n_dieu12", "Tổ chức thực hiện việc xét học bổng, khen thưởng, hỗ trợ sinh viên theo quy định của Trường")])

# ---------- rèn luyện / kỷ luật nhẹ ----------
g("R272 R279 R280 R287 R290 R275 R043 R292 R293",
  "Điểm rèn luyện và hoạt động được ghi nhận do " + PCTSV + " cùng Khoa đánh giá. Hoạt động đang mở, hạn tổng kết điểm hoặc thắc mắc/khiếu nại điểm chưa được ghi nhận bạn gửi Khoa hoặc Phòng này kèm minh chứng tham gia.",
  E_CTSV[:1])
g("R282 R273 R274",
  "Mức xử lý vi phạm nội quy từ nhắc nhở đến cảnh cáo tùy mức độ; nhắc nhở bị trừ 05 điểm rèn luyện, cảnh cáo trừ 15 điểm. Học bổng yêu cầu không bị xử lý kỷ luật từ mức khiển trách trở lên, và loại Giỏi/Xuất sắc chỉ bị giảm một mức khi đã bị kỷ luật từ mức cảnh cáo trở lên. Hình thức xử lý thực tế của bạn bạn xác nhận với " + PCTSV + ".",
  [Q("N_i_dung_v_thang_i_m_nh_gi_r_n_luy_n_tr_nh_i_h_c_fixed_0000", "Nhắc nhở - 05 điểm"),
   Q(P + "dieu31_khoan6", "Sinh viên đã bị kỷ luật từ mức cảnh cáo trở lên trong thời gian học")])

# ---------- học phí ----------
g("R053 R091",
  "Phòng Tài chính tính và thông báo học phí, thời gian nộp và hướng dẫn cách nộp theo học kỳ hoặc theo đợt đăng ký môn học; số đợt và hạn nộp cụ thể xem thông báo học phí trên Cổng thông tin sinh viên hoặc hỏi " + PTC + ". Học phần nộp muộn có thể được gia hạn qua Phòng Công tác học sinh - sinh viên.",
  [Q(P + "dieu35", "Phòng Tài chính của Trường có trách nhiệm tính và thông báo học phí theo quy định")])
g("R100",
  "Sinh viên đóng học phí học phần TSNN sau khi đăng ký TSNN trong quy trình tổ chức; thời điểm đóng cụ thể do Phòng Tài chính thông báo theo từng đợt. Bạn xem thông báo học phí hoặc hỏi " + PTC + ".",
  [Q(TSNN + "7", "SV đóng học phí của Học phần TSNN")])
g("R150",
  "Thông tin về bảo hiểm y tế do Phòng Tổ chức hành chính giải đáp; điểm sơ cứu và thông tin bảo hiểm y tế tại tầng trệt Nhà Thi đấu, ĐT (028) 22137081. Bạn hỏi đơn vị này về khoản phí BHYT hiển thị trong mục học phí.",
  [Q(PB + "0000", "Sơ cứu, thông tin bảo hiểm y tế: Tầng trệt Nhà Thi đấu")])
g("R163 R676",
  "Học phí các học phần do Phòng Tài chính tính và thông báo; mức thu từng môn và khoản còn thừa bạn hỏi trực tiếp " + PTC + ".",
  [Q(P + "dieu35", "Phòng Tài chính của Trường có trách nhiệm tính và thông báo học phí theo quy định")])

# ---------- lễ tốt nghiệp ----------
g("R001 R003 R004 R006 R009 R010 R011 R012 R016 R024",
  "Lịch, giờ làm lễ, nhận đồ tốt nghiệp, chụp ảnh và các thủ tục liên quan do Khoa và " + PCTSV + " thông báo cho từng đợt tốt nghiệp. Bạn theo dõi thông báo của Khoa hoặc hỏi văn phòng Khoa để biết giờ và hồ sơ cụ thể.", [])

# ---------- khác ----------
g("R266 R263",
  "Giấy xác nhận thông tin sinh viên do " + PCTSV + " cấp. Bạn liên hệ phòng này để hỏi cách đăng ký loại giấy xác nhận cần dùng khi hệ thống chưa hiển thị lựa chọn.",
  [Q(PB + "0004", "Cấp các loại giấy xác nhận thông tin sinh viên.")])
g("R041",
  "E001 là Phòng E0001 của Văn phòng Tư vấn và hỗ trợ sinh viên (tư vấn học vụ), điện thoại học vụ (028) 22477215. Giờ làm việc không có trong quy chế; bạn gọi điện hoặc nhắn email tuvanhocduong@tdtu.edu.vn để hỏi.",
  [Q(PB + "0003", "Phòng E0001")])
g("R035",
  "Việc thu hồi hay giữ tài khoản/email sinh viên sau khi tốt nghiệp quy chế đào tạo không quy định; bạn hỏi " + DT + ", đơn vị quản lý hệ thống thông tin.", [])
g("R039",
  "Điều kiện thực hiện dự án/đồ án chuyên ngành do Khoa Công nghệ thông tin quy định; bạn hỏi Khoa (Phòng C004, khoacntt@tdtu.edu.vn, ĐT (028) 37755046).",
  [Q(PB + "0008", "Công nghệ thông tin C004")])
g("R124 R139",
  "Quy chế hiện hành chỉ quy định Trường thông báo về gia đình chậm nhất một tháng sau quyết định buộc thôi học; việc báo kết quả cho phụ huynh trong các trường hợp khác không được nêu. Bạn hỏi " + PCTSV + ".",
  [Q(P + "dieu17_khoan3", "Chậm nhất là một tháng sau khi sinh viên có quyết định buộc thôi học, Trường sẽ ra thông báo gửi về gia đình nơi sinh viên có hộ khẩu thường trú")])
g("R033",
  "Màu bằng tốt nghiệp theo từng hạng quy chế đào tạo không quy định; bạn hỏi " + PKT + " (đơn vị quản lý cấp phát văn bằng – chứng chỉ).",
  [Q(PB + "0001", "Công tác quản lý cấp phát văn bằng – chứng chỉ")])
g("R048",
  "Học cải thiện là đăng ký học lại môn đã đạt, điểm cao nhất là điểm chính thức; việc đăng ký thực hiện trong đợt đăng ký môn học theo kế hoạch của Trường. Khi chưa kịp đăng ký kế hoạch học tập, bạn theo dõi đợt đăng ký bổ sung và hỏi " + TVHS + ".",
  [Q(P + "dieu15", "sinh viên có thể đăng ký học lại để cải thiện kết quả"), Q_DKMH])

# ---------- buộc thôi học ----------
g("R608 R646 R653 R654",
  "Sinh viên bị buộc thôi học có thể làm đơn cứu xét trình Hiệu trưởng xem xét, hoặc làm đơn chuyển xuống chương trình đào tạo trình độ thấp hơn / vừa học vừa làm (nếu Trường có đào tạo) và được xem xét bảo lưu một phần kết quả học tập. Chậm nhất một tháng sau khi có quyết định buộc thôi học, Trường sẽ gửi thông báo về gia đình nơi sinh viên có hộ khẩu thường trú. Hồ sơ cứu xét bạn hỏi " + TVHS + " (hỗ trợ danh sách xử lý học vụ) hoặc Khoa.",
  [Q(P + "dieu17_khoan3", "có thể làm đơn cứu xét trình Hiệu trưởng xem xét"),
   Q(P + "dieu17_khoan3", "Chậm nhất là một tháng sau khi sinh viên có quyết định buộc thôi học, Trường sẽ ra thông báo gửi về gia đình nơi sinh viên có hộ khẩu thường trú")])

DEFAULT = ("Bạn có thể hỏi " + TVHS + " (nơi tư vấn học vụ: đăng ký môn học, lịch thi, tốt nghiệp, nghỉ học tạm thời...) hoặc Khoa quản lý ngành, "
           "đồng thời theo dõi thông báo trên Cổng thông tin sinh viên để biết đúng thời hạn của thủ tục này.")


def main() -> int:
    by_id = {}
    for ids, ans, ev, note in GROUPS:
        for i in ids:
            if i in by_id:
                print("[cảnh báo] id nằm trong nhiều nhóm:", i)
            by_id[i] = (ans, ev, note)
    n_group = n_default = 0
    for path in sorted(glob.glob(str(ROOT / "data/raw_question_drafts*.json"))):
        data = json.load(open(path, encoding="utf-8"))
        dirty = False
        for d in data:
            i = d["id"]
            if i in by_id:
                ans, ev, note = by_id[i]
                if d.get("type") not in ("thủ tục", "ngoài phạm vi"):
                    continue                      # không đè đáp án tra cứu đã có
                d.update({"type": "thủ tục", "status_suggest": "sửa", "answer": ans, "evidence": ev,
                          "note": ("Thủ tục. " + note).strip()})
                n_group += 1
                dirty = True
            elif d.get("type") == "thủ tục":
                d.update({"answer": DEFAULT, "evidence": E_TVHS, "note": "Thủ tục (đáp án dự phòng)."})
                n_default += 1
                dirty = True
        if dirty:
            json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"Đã viết lại {n_group} đáp án theo nhóm và {n_default} đáp án dự phòng.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
