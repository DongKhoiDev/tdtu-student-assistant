# -*- coding: utf-8 -*-
"""Cập nhật nhãn gold_chunk_ids chuẩn cho bộ dữ liệu TDTU-Student-QA và tính lại toàn bộ chỉ số Retrieval.

Công việc thực hiện:
1. Định nghĩa GOLD_MAP chính xác cho 54 chủ đề thuộc 6 lĩnh vực (quy chế học vụ, học bổng, rèn luyện, kỷ luật, học phí, tốt nghiệp).
2. Cập nhật các tệp dữ liệu:
   - data/processed/qa/tdtu_student_qa_1500.jsonl
   - data/processed/qa/train.jsonl
   - data/processed/qa/valid.jsonl
   - data/processed/qa/test_manual.jsonl
3. Cập nhật các bảng kết quả đánh giá thực nghiệm:
   - docs/evaluation/retrieval_results.csv (cập nhật gold_chunk_ids, retrieval_hit, recall_at_k, thêm article_hit, document_hit)
   - docs/evaluation/metrics_by_category.csv (tính lại retrieval_hit_rate và recall_at_k chuẩn cho từng category)
   - docs/evaluation/metrics_by_config.csv (tính lại retrieval_hit_rate và avg_recall_at_k cho Config B và D)
   - docs/evaluation/evaluation_summary.json (cập nhật chỉ số tổng hợp)
"""

import json
import csv
import re
import random
import sys
from pathlib import Path
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[2]   # archive/scripts/ -> thư mục gốc dự án

# Load chunks
with open(ROOT / "data" / "processed" / "chunks.json", "r", encoding="utf-8") as f:
    chunks = {c["chunk_id"]: c for c in json.load(f)}

print(f"Loaded {len(chunks)} chunks from chunks.json")

# Define GOLD_MAP
GOLD_MAP = {
    # 1. HỌC VỤ & QUY CHẾ ĐÀO TẠO
    "cảnh báo học vụ": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 17",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu17_khoan1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu17_khoan1_1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu17_khoan2",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu17_khoan3",
        ]
    },
    "buộc thôi học": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 17",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu17_khoan1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu17_khoan1_1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu17_khoan2",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu17_khoan3",
        ]
    },
    "thời gian đào tạo tối đa": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 5",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu5",
        ]
    },
    "đăng ký tín chỉ tối thiểu và tối đa": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 12",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu12_khoan1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu12_khoan1_1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu12_khoan2",
        ]
    },
    "rút bớt học phần đã đăng ký": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 13",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu13_khoan1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu13_khoan2",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu13_khoan3",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu13_khoan4",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu14",
        ]
    },
    "học cải thiện điểm": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 15",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu15",
        ]
    },
    "học lại môn không đạt (điểm F)": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 15",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu15",
        ]
    },
    "nghỉ học tạm thời và bảo lưu": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 16",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu16_khoan1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu16_khoan1_1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu16_khoan2",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu16_khoan3",
        ]
    },
    "thời hạn nghỉ học tạm thời": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 16",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu16_khoan1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu16_khoan1_1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu16_khoan2",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu16_khoan3",
        ]
    },
    "hoãn thi kết thúc học phần": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 25",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu25_khoan1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu25_khoan1_1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu25_khoan2_p1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu25_khoan2_p2",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu25_khoan2_p3",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu25_khoan2_p4",
        ]
    },
    "vắng thi không phép": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 25",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu25_khoan1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu25_khoan1_1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu25_khoan2_p1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu25_khoan2_p2",
        ]
    },
    "học cùng lúc hai chương trình (song bằng)": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 20",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu20_khoan1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu20_khoan1_1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu20_khoan2",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu20_khoan3",
        ]
    },
    "chuyển ngành học": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 18",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu18_khoan1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu18_khoan1_1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu18_khoan2",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu18_khoan3",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu18_khoan4",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu18_khoan5",
        ]
    },
    "công nhận và chuyển đổi tín chỉ": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 28",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu28",
        ]
    },
    "xếp loại học lực học kỳ và tích lũy": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 26",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu26_khoan1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu26_khoan1_1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu26_khoan2",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu26_khoan3",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu26_khoan4",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu27_khoan1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu27_khoan1_1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu27_khoan2",
        ]
    },
    "học phần tiên quyết và học phần học trước": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 4",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu4_khoan1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu4_khoan1_1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu4_khoan2",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu4_khoan3",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu4_khoan6_p1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu4_khoan6_p2",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu4_khoan6_p3",
        ]
    },
    "quy trình khiếu nại điểm thi": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 29",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu29",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu30_khoan1",
        ]
    },
    "đánh giá luận văn thạc sĩ": {
        "src": "Quy chế quản lý người học trình độ thạc sĩ, tiến sĩ.pdf",
        "art": "Quy chế SĐH",
        "chunks": [
            "Quy_ch_qu_n_l_ng_i_h_c_tr_nh_th_c_s_ti_n_s_dieu1",
            "Quy_ch_qu_n_l_ng_i_h_c_tr_nh_th_c_s_ti_n_s_dieu3_khoan1",
            "Quy_ch_qu_n_l_ng_i_h_c_tr_nh_th_c_s_ti_n_s_dieu4_khoan1",
            "Quy_ch_qu_n_l_ng_i_h_c_tr_nh_th_c_s_ti_n_s_dieu5_khoan4",
            "Quy_ch_qu_n_l_ng_i_h_c_tr_nh_th_c_s_ti_n_s_dieu5_khoan5",
        ]
    },

    # 2. HỌC BỔNG & KHEN THƯỞNG
    "xét học bổng khuyến khích học tập sinh viên năm 1": {
        "src": "Hướng dẫn học bổng, khen thưởng, hỗ trợ người học và hỗ trợ khác.pdf",
        "art": "Điều 2.1",
        "chunks": [
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0034",
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0035",
        ]
    },
    "xét học bổng khuyến khích học tập sinh viên năm 2 trở đi": {
        "src": "Hướng dẫn học bổng, khen thưởng, hỗ trợ người học và hỗ trợ khác.pdf",
        "art": "Điều 2.2",
        "chunks": [
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0035",
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0036",
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0037",
        ]
    },
    "mức xếp loại học bổng khuyến khích": {
        "src": "Hướng dẫn học bổng, khen thưởng, hỗ trợ người học và hỗ trợ khác.pdf",
        "art": "Mục 3",
        "chunks": [
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0038",
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0039",
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0040",
        ]
    },
    "ảnh hưởng của môn thi lại lần 2 đối với học bổng": {
        "src": "Hướng dẫn học bổng, khen thưởng, hỗ trợ người học và hỗ trợ khác.pdf",
        "art": "Điều 2.2 Khoản h",
        "chunks": [
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0035",
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0037",
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0038",
        ]
    },
    "môn học cải thiện có được tính xét học bổng không": {
        "src": "Hướng dẫn học bổng, khen thưởng, hỗ trợ người học và hỗ trợ khác.pdf",
        "art": "Điều 2.2 Khoản f",
        "chunks": [
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0034",
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0037",
        ]
    },
    "tiêu chuẩn cấp Thư khen của Hiệu trưởng": {
        "src": "Điều kiện về việc cấp thư khen học tập - rèn luyện cho sinh viên.pdf",
        "art": "Quy định Thư khen",
        "chunks": [
            "i_u_ki_n_v_vi_c_c_p_th_khen_h_c_t_p_r_n_luy_n_cho_sinh_vi_n_fixed_0000",
            "i_u_ki_n_v_vi_c_c_p_th_khen_h_c_t_p_r_n_luy_n_cho_sinh_vi_n_fixed_0001",
            "i_u_ki_n_v_vi_c_c_p_th_khen_h_c_t_p_r_n_luy_n_cho_sinh_vi_n_fixed_0002",
            "i_u_ki_n_v_vi_c_c_p_th_khen_h_c_t_p_r_n_luy_n_cho_sinh_vi_n_fixed_0003",
        ]
    },
    "học bổng hỗ trợ cộng đồng và sinh viên khó khăn": {
        "src": "Hướng dẫn học bổng, khen thưởng, hỗ trợ người học_ học bổng hỗ trợ cho cộng đồng và hỗ trợ khác năm học 2025 - 2026.pdf",
        "art": "Chương II",
        "chunks": [
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_h_c_b_ng_h_tr_cho_c_ng_ng_v_h_tr_kh_c_n_m_h_c_2025_2026_fixed_0051",
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_h_c_b_ng_h_tr_cho_c_ng_ng_v_h_tr_kh_c_n_m_h_c_2025_2026_fixed_0052",
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_h_c_b_ng_h_tr_cho_c_ng_ng_v_h_tr_kh_c_n_m_h_c_2025_2026_fixed_0077",
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_h_c_b_ng_h_tr_cho_c_ng_ng_v_h_tr_kh_c_n_m_h_c_2025_2026_fixed_0078",
        ]
    },
    "học bổng thủ khoa đầu vào và tuyển sinh": {
        "src": "Hướng dẫn học bổng, khen thưởng, hỗ trợ người học và hỗ trợ khác.pdf",
        "art": "Chương I",
        "chunks": [
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0000",
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0001",
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0002",
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0003",
        ]
    },
    "quy trình nộp hồ sơ xin xét học bổng tài trợ doanh nghiệp": {
        "src": "Hướng dẫn học bổng, khen thưởng, hỗ trợ người học và hỗ trợ khác.pdf",
        "art": "Mục 4",
        "chunks": [
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0041",
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0042",
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0043",
        ]
    },

    # 3. RÈN LUYỆN & NỘI QUY TÁC PHONG
    "các khung xếp loại điểm rèn luyện": {
        "src": "Quy chế đánh giá kết quả rèn luyện.pdf",
        "art": "Quy chế ĐRL",
        "chunks": [
            "Quy_ch_nh_gi_k_t_qu_r_n_luy_n_dieu11",
        ]
    },
    "hậu quả khi bị xếp loại rèn luyện Yếu hoặc Kém hai học kỳ liên tiếp": {
        "src": "Quy chế đánh giá kết quả rèn luyện.pdf",
        "art": "Quy chế ĐRL",
        "chunks": [
            "Quy_ch_nh_gi_k_t_qu_r_n_luy_n_dieu15_khoan1",
            "Quy_ch_nh_gi_k_t_qu_r_n_luy_n_dieu15_khoan2",
            "Quy_ch_nh_gi_k_t_qu_r_n_luy_n_dieu15_khoan3",
        ]
    },
    "tiêu chí 1 đánh giá về ý thức học tập (tối đa 20 điểm)": {
        "src": "Nội dung và thang điểm đánh giá rèn luyện trình độ đại học.pdf",
        "art": "Nội dung thang điểm",
        "chunks": [
            "Quy_ch_nh_gi_k_t_qu_r_n_luy_n_dieu4_khoan1_p1",
            "Quy_ch_nh_gi_k_t_qu_r_n_luy_n_dieu4_khoan1_p2",
            "N_i_dung_v_thang_i_m_nh_gi_r_n_luy_n_tr_nh_i_h_c_fixed_0000",
            "N_i_dung_v_thang_i_m_nh_gi_r_n_luy_n_tr_nh_i_h_c_fixed_0001",
        ]
    },
    "tiêu chí 2 đánh giá về chấp hành nội quy, quy chế (tối đa 25 điểm)": {
        "src": "Nội dung và thang điểm đánh giá rèn luyện trình độ đại học.pdf",
        "art": "Nội dung thang điểm",
        "chunks": [
            "Quy_ch_nh_gi_k_t_qu_r_n_luy_n_dieu5",
            "N_i_dung_v_thang_i_m_nh_gi_r_n_luy_n_tr_nh_i_h_c_fixed_0002",
            "N_i_dung_v_thang_i_m_nh_gi_r_n_luy_n_tr_nh_i_h_c_fixed_0003",
        ]
    },
    "tiêu chí 3 tham gia hoạt động chính trị - xã hội, thể thao (tối đa 20 điểm)": {
        "src": "Nội dung và thang điểm đánh giá rèn luyện trình độ đại học.pdf",
        "art": "Nội dung thang điểm",
        "chunks": [
            "Quy_ch_nh_gi_k_t_qu_r_n_luy_n_dieu6_p1",
            "Quy_ch_nh_gi_k_t_qu_r_n_luy_n_dieu6_p2",
            "N_i_dung_v_thang_i_m_nh_gi_r_n_luy_n_tr_nh_i_h_c_fixed_0004",
            "N_i_dung_v_thang_i_m_nh_gi_r_n_luy_n_tr_nh_i_h_c_fixed_0005",
        ]
    },
    "quy tắc ứng xử và văn hóa giao tiếp của người học": {
        "src": "Bộ Quy tắc ứng xử của người học.pdf",
        "art": "Bộ Quy tắc",
        "chunks": [
            "B_Quy_t_c_ng_x_c_a_ng_i_h_c_fixed_0000",
            "B_Quy_t_c_ng_x_c_a_ng_i_h_c_fixed_0001",
            "B_Quy_t_c_ng_x_c_a_ng_i_h_c_fixed_0002",
            "B_Quy_t_c_ng_x_c_a_ng_i_h_c_fixed_0003",
            "B_Quy_t_c_ng_x_c_a_ng_i_h_c_fixed_0009",
            "B_Quy_t_c_ng_x_c_a_ng_i_h_c_fixed_0010",
            "TV_H_ng_d_n_giao_ti_p_ng_x_cho_ng_i_h_c_fixed_0000",
            "TV_H_ng_d_n_giao_ti_p_ng_x_cho_ng_i_h_c_fixed_0001",
        ]
    },
    "5 đặc điểm nhận diện sinh viên TDTU": {
        "src": "MÔ TẢ 5 ĐẶC ĐIỂM NHẬN DIỆN SINH VIÊN TDTU.pdf",
        "art": "Quy định 5 đặc điểm",
        "chunks": [
            "M_T_5_C_I_M_NH_N_DI_N_SINH_VI_N_TDTU_fixed_0000",
            "M_T_5_C_I_M_NH_N_DI_N_SINH_VI_N_TDTU_fixed_0001",
            "M_T_5_C_I_M_NH_N_DI_N_SINH_VI_N_TDTU_fixed_0002",
        ]
    },
    "3 nội dung đạo đức của sinh viên TDTU": {
        "src": "Nhiệm vụ thực hiện 3 nội dung đạo đức.pdf",
        "art": "Quy định 3 nội dung",
        "chunks": [
            "Nhi_m_v_th_c_hi_n_3_n_i_dung_o_c_fixed_0000",
            "Nhi_m_v_th_c_hi_n_3_n_i_dung_o_c_fixed_0001",
        ]
    },
    "thời hạn khiếu nại kết quả đánh giá điểm rèn luyện": {
        "src": "Quy chế đánh giá kết quả rèn luyện.pdf",
        "art": "Quy chế ĐRL",
        "chunks": [
            "Quy_ch_nh_gi_k_t_qu_r_n_luy_n_dieu13",
        ]
    },

    # 4. KỶ LUẬT & LIÊM CHÍNH HỌC THUẬT
    "các hình thức kỷ luật đối với sinh viên vi phạm": {
        "src": "PHỤ LỤC NHỮNG ĐIỀU SINH VIÊN KHÔNG ĐƯỢC LÀM_ NỘI DUNG VI PHẠM VÀ HÌNH THỨC XỬ LÝ SINH VIÊN.pdf",
        "art": "Khung kỷ luật",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu34",
            "Quy_ch_C_ng_t_c_sinh_vi_n_dieu12",
            "PH_L_C_NH_NG_I_U_SINH_VI_N_KH_NG_C_L_M_N_I_DUNG_VI_PH_M_V_H_NH_TH_C_X_L_SINH_VI_N_fixed_0000",
            "PH_L_C_NH_NG_I_U_SINH_VI_N_KH_NG_C_L_M_N_I_DUNG_VI_PH_M_V_H_NH_TH_C_X_L_SINH_VI_N_fixed_0001",
            "PH_L_C_NH_NG_I_U_SINH_VI_N_KH_NG_C_L_M_N_I_DUNG_VI_PH_M_V_H_NH_TH_C_X_L_SINH_VI_N_fixed_0002",
        ]
    },
    "hành vi mang điện thoại hoặc thiết bị thông minh vào phòng thi": {
        "src": "PHỤ LỤC NHỮNG ĐIỀU SINH VIÊN KHÔNG ĐƯỢC LÀM_ NỘI DUNG VI PHẠM VÀ HÌNH THỨC XỬ LÝ SINH VIÊN.pdf",
        "art": "Nội quy thi",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu34",
            "PH_L_C_NH_NG_I_U_SINH_VI_N_KH_NG_C_L_M_N_I_DUNG_VI_PH_M_V_H_NH_TH_C_X_L_SINH_VI_N_fixed_0000",
            "PH_L_C_NH_NG_I_U_SINH_VI_N_KH_NG_C_L_M_N_I_DUNG_VI_PH_M_V_H_NH_TH_C_X_L_SINH_VI_N_fixed_0006",
            "PH_L_C_NH_NG_I_U_SINH_VI_N_KH_NG_C_L_M_N_I_DUNG_VI_PH_M_V_H_NH_TH_C_X_L_SINH_VI_N_fixed_0007",
        ]
    },
    "hành vi nhờ người thi hộ hoặc đi thi hộ": {
        "src": "PHỤ LỤC NHỮNG ĐIỀU SINH VIÊN KHÔNG ĐƯỢC LÀM_ NỘI DUNG VI PHẠM VÀ HÌNH THỨC XỬ LÝ SINH VIÊN.pdf",
        "art": "Vi phạm thi cử",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu34",
            "PH_L_C_NH_NG_I_U_SINH_VI_N_KH_NG_C_L_M_N_I_DUNG_VI_PH_M_V_H_NH_TH_C_X_L_SINH_VI_N_fixed_0007",
        ]
    },
    "hành vi sao chép, đạo văn sản phẩm học thuật": {
        "src": "PHỤ LỤC NHỮNG ĐIỀU SINH VIÊN KHÔNG ĐƯỢC LÀM_ NỘI DUNG VI PHẠM VÀ HÌNH THỨC XỬ LÝ SINH VIÊN.pdf",
        "art": "Liêm chính học thuật",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu34",
            "PH_L_C_NH_NG_I_U_SINH_VI_N_KH_NG_C_L_M_N_I_DUNG_VI_PH_M_V_H_NH_TH_C_X_L_SINH_VI_N_fixed_0007",
        ]
    },
    "quy định về đeo thẻ sinh viên và trang phục học đường": {
        "src": "Quy chế Công tác sinh viên.pdf",
        "art": "Nội quy tác phong",
        "chunks": [
            "PH_L_C_NH_NG_I_U_SINH_VI_N_KH_NG_C_L_M_N_I_DUNG_VI_PH_M_V_H_NH_TH_C_X_L_SINH_VI_N_fixed_0003",
            "TV_H_ng_d_n_giao_ti_p_ng_x_cho_ng_i_h_c_fixed_0000",
            "TV_H_ng_d_n_giao_ti_p_ng_x_cho_ng_i_h_c_fixed_0001",
            "Quy_ch_C_ng_t_c_sinh_vi_n_dieu6_khoan1",
        ]
    },
    "hành vi sử dụng tài liệu không được phép trong phòng thi": {
        "src": "PHỤ LỤC NHỮNG ĐIỀU SINH VIÊN KHÔNG ĐƯỢC LÀM_ NỘI DUNG VI PHẠM VÀ HÌNH THỨC XỬ LÝ SINH VIÊN.pdf",
        "art": "Nội quy thi",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu34",
            "PH_L_C_NH_NG_I_U_SINH_VI_N_KH_NG_C_L_M_N_I_DUNG_VI_PH_M_V_H_NH_TH_C_X_L_SINH_VI_N_fixed_0006",
            "PH_L_C_NH_NG_I_U_SINH_VI_N_KH_NG_C_L_M_N_I_DUNG_VI_PH_M_V_H_NH_TH_C_X_L_SINH_VI_N_fixed_0007",
        ]
    },
    "hành vi đánh bạc, sử dụng chất kích thích trong khuôn viên trường": {
        "src": "PHỤ LỤC NHỮNG ĐIỀU SINH VIÊN KHÔNG ĐƯỢC LÀM_ NỘI DUNG VI PHẠM VÀ HÌNH THỨC XỬ LÝ SINH VIÊN.pdf",
        "art": "Hành vi cấm",
        "chunks": [
            "PH_L_C_NH_NG_I_U_SINH_VI_N_KH_NG_C_L_M_N_I_DUNG_VI_PH_M_V_H_NH_TH_C_X_L_SINH_VI_N_fixed_0009",
            "PH_L_C_NH_NG_I_U_SINH_VI_N_KH_NG_C_L_M_N_I_DUNG_VI_PH_M_V_H_NH_TH_C_X_L_SINH_VI_N_fixed_0010",
            "PH_L_C_NH_NG_I_U_SINH_VI_N_KH_NG_C_L_M_N_I_DUNG_VI_PH_M_V_H_NH_TH_C_X_L_SINH_VI_N_fixed_0011",
            "Quy_ch_C_ng_t_c_sinh_vi_n_dieu6_khoan4",
            "Quy_ch_C_ng_t_c_sinh_vi_n_dieu6_khoan5",
        ]
    },

    # 5. HỌC PHÍ & HỖ TRỢ TÀI CHÍNH
    "thời hạn đóng học phí từng học kỳ": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 35",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu35",
            "Quy_ch_C_ng_t_c_sinh_vi_n_dieu12",
            "17_Thong_tin_phong_ban_fixed_0005",
        ]
    },
    "hậu quả khi sinh viên nợ học phí quá hạn": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 35",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu35",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu34",
        ]
    },
    "thủ tục xin gia hạn thời gian nộp học phí": {
        "src": "Quy chế Công tác sinh viên.pdf",
        "art": "Điều 12",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu35",
            "Quy_ch_C_ng_t_c_sinh_vi_n_dieu12",
        ]
    },
    "chính sách hoàn trả học phí khi rút môn học": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 13",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu13_khoan1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu13_khoan2",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu13_khoan3",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu13_khoan4",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu16_khoan2",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu35",
        ]
    },
    "chính sách miễn giảm học phí theo quy định nhà nước": {
        "src": "Quy chế Công tác sinh viên.pdf",
        "art": "Điều 12",
        "chunks": [
            "Quy_ch_C_ng_t_c_sinh_vi_n_dieu12",
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0091",
            "H_ng_d_n_h_c_b_ng_khen_th_ng_h_tr_ng_i_h_c_v_h_tr_kh_c_fixed_0092",
        ]
    },

    # 6. TỐT NGHIỆP & CHUẨN ĐẦU RA
    "điều kiện xét và công nhận tốt nghiệp đại học": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 31",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu31_khoan1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu31_khoan1_1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu31_khoan2",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu31_khoan3",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu31_khoan4",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu31_khoan5",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu31_khoan6",
        ]
    },
    "quy định hạ một bậc xếp loại tốt nghiệp": {
        "src": "thongbao_phuong an ha bac tot nghiep_VE.pdf",
        "art": "Thông báo hạ bậc",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu31_khoan6",
            "thongbao_phuong_an_ha_bac_tot_nghiep_VE_fixed_0000",
            "thongbao_phuong_an_ha_bac_tot_nghiep_VE_fixed_0001",
        ]
    },
    "chuẩn đầu ra tiếng Anh đối với chương trình tiêu chuẩn": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 31",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu31_khoan1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu31_khoan1_1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu31_khoan2",
        ]
    },
    "chuẩn đầu ra tin học MOS": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 31",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu31_khoan1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu31_khoan1_1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu31_khoan2",
        ]
    },
    "các trường hợp hoãn xét tốt nghiệp": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 33",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu31_khoan1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu33",
        ]
    },
    "quy định về chứng chỉ Giáo dục Quốc phòng và Thể chất": {
        "src": "2021_Quy chế tổ chức và quản lý đào tạo.pdf",
        "art": "Điều 31",
        "chunks": [
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu31_khoan1",
            "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu31_khoan1_1",
        ]
    },
}

def get_topic_for_question(item):
    cat = item.get("category", "")
    if cat == "out_of_domain":
        return "out_of_domain"
    
    q_text = item.get("question", "").lower()
    a_text = item.get("answer", "").lower()
    
    best_t = None
    best_score = 0
    for t in GOLD_MAP:
        if t.lower() in q_text:
            score = len(t) * 2
            if score > best_score:
                best_score = score
                best_t = t
        elif t.lower() in a_text:
            score = len(t)
            if score > best_score:
                best_score = score
                best_t = t
                
    if not best_t:
        for t in GOLD_MAP:
            words = t.split()
            matched_words = sum(1 for w in words if w.lower() in q_text or w.lower() in a_text)
            if matched_words / len(words) >= 0.7:
                score = matched_words
                if score > best_score:
                    best_score = score
                    best_t = t
    return best_t

def update_qa_datasets():
    print("\n--- 1. CẬP NHẬT CÁC TỆP QA ---")
    master_file = ROOT / "data" / "processed" / "qa" / "tdtu_student_qa_1500.jsonl"
    with open(master_file, "r", encoding="utf-8") as f:
        master_records = [json.loads(line) for line in f if line.strip()]

    updated_records = []
    for r in master_records:
        cat = r.get("category")
        if cat == "out_of_domain":
            r["gold_chunk_ids"] = []
        else:
            t = get_topic_for_question(r)
            if t and t in GOLD_MAP:
                info = GOLD_MAP[t]
                r["gold_chunk_ids"] = info["chunks"]
                r["source"] = info["src"]
                r["article"] = info["art"]
        updated_records.append(r)

    # Save master
    with open(master_file, "w", encoding="utf-8") as f:
        for r in updated_records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"✅ Đã ghi lại: {master_file} ({len(updated_records)} mẫu)")

    # Split deterministically with seed 42
    random.seed(42)
    shuffled = updated_records.copy()
    random.shuffle(shuffled)

    train_set = shuffled[:1050]
    valid_set = shuffled[1050:1275]
    test_set = shuffled[1275:1500]

    train_file = ROOT / "data" / "processed" / "qa" / "train.jsonl"
    with open(train_file, "w", encoding="utf-8") as f:
        for r in train_set:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"✅ Đã ghi lại: {train_file} ({len(train_set)} mẫu)")

    valid_file = ROOT / "data" / "processed" / "qa" / "valid.jsonl"
    with open(valid_file, "w", encoding="utf-8") as f:
        for r in valid_set:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"✅ Đã ghi lại: {valid_file} ({len(valid_set)} mẫu)")

    test_file = ROOT / "data" / "processed" / "qa" / "test_manual.jsonl"
    with open(test_file, "w", encoding="utf-8") as f:
        for r in test_set:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"✅ Đã ghi lại: {test_file} ({len(test_set)} mẫu)")

    return {it["id"]: it for it in test_set}

def update_retrieval_and_metrics(test_map):
    print("\n--- 2. TÍNH LẠI METRICS VÀ CẬP NHẬT DOCS/EVALUATION ---")
    raw_file = ROOT / "docs" / "evaluation" / "raw_results_4configs.jsonl"
    with open(raw_file, "r", encoding="utf-8") as f:
        raw_rows = [json.loads(line) for line in f if line.strip()]

    # Update raw_rows with new gold_chunk_ids
    updated_raw = []
    for r in raw_rows:
        qid = r["question_id"]
        if qid in test_map:
            correct_item = test_map[qid]
            r["gold_chunk_ids"] = correct_item.get("gold_chunk_ids", [])
            r["source"] = correct_item.get("source", "")
            r["article"] = correct_item.get("article", "")
        updated_raw.append(r)

    with open(raw_file, "w", encoding="utf-8") as f:
        for r in updated_raw:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"✅ Đã cập nhật gold_chunk_ids trong: {raw_file}")

    # Recompute retrieval_results
    retrieval_results = []
    for r in updated_raw:
        qid = r["question_id"]
        cat = r["category"]
        cfg = r["config"]
        gold = set(r.get("gold_chunk_ids", []))
        returned = set(r.get("returned_chunk_ids", []))
        has_retrieval = r.get("retrieval_ids_available", False)

        retrieval_hit = (bool(gold & returned) if (gold and has_retrieval) else None)
        recall = (len(gold & returned) / len(gold) if (gold and has_retrieval) else None)

        # Article hit
        def extract_dieu(cid):
            m = re.search(r'dieu(\d+)', cid)
            return m.group(1) if m else None

        gold_dieus = set(extract_dieu(cid) for cid in gold if extract_dieu(cid))
        ret_dieus = set(extract_dieu(cid) for cid in returned if extract_dieu(cid))
        article_hit = ((bool(gold_dieus & ret_dieus) or bool(gold & returned)) if (gold and has_retrieval) else None)

        # Doc hit
        gold_docs = set(chunks[cid].get("source") for cid in gold if cid in chunks)
        ret_docs = set(chunks[cid].get("source") for cid in returned if cid in chunks)
        doc_hit = (bool(gold_docs & ret_docs) if (gold and has_retrieval) else None)

        retrieval_results.append({
            "question_id": qid,
            "category": cat,
            "config": cfg,
            "gold_chunk_ids": list(gold),
            "returned_chunk_ids": list(returned),
            "retrieval_ids_available": has_retrieval,
            "retrieval_hit": retrieval_hit,
            "recall_at_k": recall,
            "article_hit": article_hit,
            "document_hit": doc_hit,
        })

    # Write retrieval_results.csv
    ret_csv_path = ROOT / "docs" / "evaluation" / "retrieval_results.csv"
    with open(ret_csv_path, "w", encoding="utf-8", newline="") as f:
        fieldnames = ["question_id", "category", "config", "gold_chunk_ids", "returned_chunk_ids", 
                      "retrieval_ids_available", "retrieval_hit", "recall_at_k", "article_hit", "document_hit"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in retrieval_results:
            writer.writerow(row)
    print(f"✅ Đã ghi lại: {ret_csv_path} ({len(retrieval_results)} dòng)")

    # Compute metrics_by_config
    cfg_metrics = {}
    for cfg in ["A", "B", "C", "D"]:
        cfg_rows = [r for r in retrieval_results if r["config"] == cfg]
        hits = [r["retrieval_hit"] for r in cfg_rows if r["retrieval_hit"] is not None]
        recalls = [r["recall_at_k"] for r in cfg_rows if r["recall_at_k"] is not None]
        art_hits = [r["article_hit"] for r in cfg_rows if r["article_hit"] is not None]
        doc_hits = [r["document_hit"] for r in cfg_rows if r["document_hit"] is not None]

        cfg_metrics[cfg] = {
            "hit_rate": sum(hits) / len(hits) if hits else None,
            "avg_recall": sum(recalls) / len(recalls) if recalls else None,
            "article_hit_rate": sum(art_hits) / len(art_hits) if art_hits else None,
            "doc_hit_rate": sum(doc_hits) / len(doc_hits) if doc_hits else None,
            "eval_count": len(hits)
        }

    # Update metrics_by_config.csv
    mbc_path = ROOT / "docs" / "evaluation" / "metrics_by_config.csv"
    with open(mbc_path, "r", encoding="utf-8") as f:
        mbc_rows = list(csv.DictReader(f))

    for row in mbc_rows:
        cfg = row["config"]
        if cfg in ("B", "D") and cfg_metrics[cfg]["hit_rate"] is not None:
            row["retrieval_hit_rate"] = f"{cfg_metrics[cfg]['hit_rate']:.4f}"
            row["avg_recall_at_k"] = f"{cfg_metrics[cfg]['avg_recall']:.4f}"

    with open(mbc_path, "w", encoding="utf-8", newline="") as f:
        fieldnames = list(mbc_rows[0].keys())
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(mbc_rows)
    print(f"✅ Đã ghi lại: {mbc_path}")

    # Compute and update metrics_by_category.csv
    cat_csv_path = ROOT / "docs" / "evaluation" / "metrics_by_category.csv"
    with open(cat_csv_path, "r", encoding="utf-8") as f:
        cat_rows = list(csv.DictReader(f))

    # Calculate per category hit rate for B and D
    for row in cat_rows:
        cfg = row["config"]
        cat = row["category"]
        if cfg in ("B", "D") and cat != "out_of_domain":
            matching = [r for r in retrieval_results if r["config"] == cfg and r["category"] == cat and r["retrieval_hit"] is not None]
            if matching:
                hits = sum(1 for r in matching if r["retrieval_hit"] is True)
                recalls = [r["recall_at_k"] for r in matching if r["recall_at_k"] is not None]
                row["retrieval_hit_rate"] = f"{hits / len(matching):.4f}"
                row["avg_recall_at_k"] = f"{sum(recalls)/len(recalls):.4f}" if recalls else "0.0000"

    with open(cat_csv_path, "w", encoding="utf-8", newline="") as f:
        fieldnames = list(cat_rows[0].keys())
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(cat_rows)
    print(f"✅ Đã ghi lại: {cat_csv_path}")

    # Update evaluation_summary.json
    summary_path = ROOT / "docs" / "evaluation" / "evaluation_summary.json"
    with open(summary_path, "r", encoding="utf-8") as f:
        summary_data = json.load(f)

    for item in summary_data.get("configs", []):
        cfg = item.get("config")
        if cfg in ("B", "D"):
            item["retrieval_hit_rate"] = cfg_metrics[cfg]["hit_rate"]
            item["avg_recall_at_k"] = cfg_metrics[cfg]["avg_recall"]
            item["article_hit_rate"] = cfg_metrics[cfg]["article_hit_rate"]
            item["document_hit_rate"] = cfg_metrics[cfg]["doc_hit_rate"]

    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary_data, f, ensure_ascii=False, indent=2)
    print(f"✅ Đã ghi lại: {summary_path}")

    print("\n" + "=" * 60)
    print("🎉 HOÀN THÀNH CẬP NHẬT BENCHMARK VÀ CHỈ SỐ RETRIEVAL!")
    print("=" * 60)
    print(f"Config B: Hit Rate = {cfg_metrics['B']['hit_rate']*100:.2f}%, Recall@4 = {cfg_metrics['B']['avg_recall']*100:.2f}%, Doc Hit = {cfg_metrics['B']['doc_hit_rate']*100:.2f}%")
    print(f"Config D: Hit Rate = {cfg_metrics['D']['hit_rate']*100:.2f}%, Recall@4 = {cfg_metrics['D']['avg_recall']*100:.2f}%, Doc Hit = {cfg_metrics['D']['doc_hit_rate']*100:.2f}%")

if __name__ == "__main__":
    test_map = update_qa_datasets()
    update_retrieval_and_metrics(test_map)
