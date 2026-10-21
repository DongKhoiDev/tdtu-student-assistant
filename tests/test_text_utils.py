# -*- coding: utf-8 -*-
from src.core.text_utils import normalize_math_delimiters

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
