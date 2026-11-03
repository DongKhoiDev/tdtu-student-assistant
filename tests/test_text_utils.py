# -*- coding: utf-8 -*-
from src.core.text_utils import clean_answer, has_cjk, normalize_math_delimiters

BS = "\\"   # một dấu gạch chéo ngược


def test_doi_ky_hieu_latex():
    src = f"Ta có {BS}(a_i{BS}) và\n{BS}[\n x = {BS}frac{{1}}{{2}}\n{BS}]\nxong"
    out = normalize_math_delimiters(src)
    assert "$a_i$" in out
    assert f"$$\nx = {BS}frac{{1}}{{2}}\n$$" in out
    assert f"{BS}(" not in out and f"{BS}[" not in out


def test_giu_nguyen_dollar_va_chuoi_rong():
    s = "Công thức $$x$$ và $y$"
    assert normalize_math_delimiters(s) == s
    assert normalize_math_delimiters("") == ""


def test_bo_nhan_noi_bo_cua_rule_guard():
    ans = "**Số liệu:**\n- Điểm V: [THAM SỐ CHƯA CHẮC CHẮN]\n- [THAM SỐ CHƯA CHẮC CHẮN] Số tín chỉ học lại chưa được cung cấp."
    out = clean_answer(ans)
    assert "THAM SỐ" not in out
    assert "- Điểm V: chưa rõ" in out and "- Số tín chỉ học lại chưa được cung cấp." in out


def test_bo_chu_trung_quoc_lan_vao():
    ans = "Chỉ khi có kết quả toàn优，才能申请保留学籍。 **Căn cứ:** Điều 16."
    assert has_cjk(ans) and not has_cjk(clean_answer(ans))
    assert clean_answer(ans) == "Chỉ khi có kết quả toàn **Căn cứ:** Điều 16."
    plain = "Điểm 8,5 thuộc loại Giỏi (từ 8,0 đến cận 9,0)."
    assert clean_answer(plain) == plain and not has_cjk(plain)
