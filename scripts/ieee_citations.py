# -*- coding: utf-8 -*-
"""Đổi trích dẫn tác giả–năm trong docs/luan_van/*.md sang dạng số IEEE khi dựng bản Word.

File .md giữ dạng (Tác giả và cs., năm) để dễ viết; danh mục IEEE nằm ở docs/luan_van/tai_lieu_ieee.json.
Số thứ tự được gán theo lần xuất hiện đầu tiên trong văn bản.
"""
import json
import re

_AUTH = r"[A-ZĐ][\w\-]*(?: [A-ZĐ][\w\-]*)*"
_YEAR = r"(?:19|20)\d\d[ab]?"
# (Yan và cs., 2024) | (Robertson và Zaragoza, 2009) | (Thanh Ma và cs., 2025, Đại học Cần Thơ)
PAREN = re.compile(rf"\(({_AUTH})(?: và cs\.| và {_AUTH})?, ({_YEAR})((?:, [^()]*)?)\)")
# Zheng và cs. (2023) | Nogueira và Cho (2019)
NARR = re.compile(rf"({_AUTH})( và cs\.| và {_AUTH})? \(({_YEAR})\)")
# [@alqac2023]
KEYED = re.compile(r"\[@([\w\-]+)\]")


class IEEECitations:
    def __init__(self, json_path):
        with open(json_path, encoding="utf-8") as f:
            self.refs = json.load(f)["refs"]
        self.key_to_ref = {}
        for i, r in enumerate(self.refs):
            for k in r["cite"]:
                self.key_to_ref[k] = i
        self.order = {}      # chỉ số ref -> số IEEE
        self.unmatched = []

    def _lookup(self, head, year):
        words = head.split()
        # Bỏ dần các chữ hoa đứng trước tên tác giả (ví dụ "Bài Chen") cho tới khi khớp
        for s in range(len(words)):
            k = " ".join(words[s:]) + "|" + year
            if k in self.key_to_ref:
                return self.key_to_ref[k], " ".join(words[:s])
        return None, None

    def _num(self, ref_idx):
        if ref_idx not in self.order:
            self.order[ref_idx] = len(self.order) + 1
        return self.order[ref_idx]

    def convert(self, text):
        def paren(m):
            idx, _ = self._lookup(m.group(1), m.group(2))
            if idx is None:
                self.unmatched.append(m.group(0))
                return m.group(0)
            rest = m.group(3)
            return f"[{self._num(idx)}]" + (f" ({rest[2:].strip()})" if rest else "")

        def narr(m):
            idx, prefix = self._lookup(m.group(1), m.group(3))
            if idx is None:
                self.unmatched.append(m.group(0))
                return m.group(0)
            head = m.group(1)[len(prefix):].strip() if prefix else m.group(1)
            lead = (prefix + " ") if prefix else ""
            return f"{lead}{head}{m.group(2) or ''} [{self._num(idx)}]"

        def keyed(m):
            k = "@" + m.group(1)
            if k not in self.key_to_ref:
                self.unmatched.append(m.group(0))
                return m.group(0)
            return f"[{self._num(self.key_to_ref[k])}]"

        # Thay theo đúng thứ tự xuất hiện trong văn bản, để số IEEE tăng dần theo lần trích đầu
        pattern = re.compile(f"{PAREN.pattern}|{NARR.pattern}|{KEYED.pattern}")
        out, pos = [], 0
        for m in pattern.finditer(text):
            s = m.group(0)
            if PAREN.fullmatch(s):
                rep = paren(PAREN.fullmatch(s))
            elif KEYED.fullmatch(s):
                rep = keyed(KEYED.fullmatch(s))
            else:
                rep = narr(NARR.fullmatch(s))
            out.append(text[pos:m.start()])
            out.append(rep)
            pos = m.end()
        out.append(text[pos:])
        return "".join(out)

    def references_markdown(self):
        lines = ["# TÀI LIỆU THAM KHẢO", ""]
        for idx, n in sorted(self.order.items(), key=lambda x: x[1]):
            lines.append(f"[{n}] {self.refs[idx]['ieee']}")
        return "\n".join(lines) + "\n"

    def uncited(self):
        return [r["cite"][0] for i, r in enumerate(self.refs) if i not in self.order]
