"""Hội thoại xã giao (chào hỏi, cảm ơn...): trả lời cố định, không qua RAG/LLM."""

from typing import Optional


def check_conversational_intent(question: str) -> Optional[str]:
    """Nhận diện intent xã giao / chào hỏi / cảm ơn để phản hồi thân thiện,
    tránh việc RAG truy xuất rác ngữ cảnh cho các câu không mang tính học vụ.
    """
    import re
    q = question.strip().lower()

    # 1. Chào hỏi
    if re.match(r"^(hi|hello|hey|alo|chào|xin chào|chào bạn|chào ad|chào bot|hé lô|halo)(\s*|\W*)$", q, re.IGNORECASE):
        return (
            "Xin chào bạn! Tôi là trợ lý ảo hỗ trợ Quy chế Đào tạo & Học vụ của Trường Đại học Tôn Đức Thắng (TDTU). "
            "Bạn cần tôi giải đáp thông tin gì về quy chế học tập, đăng ký môn học, điểm rèn luyện hay học bổng không?"
        )

    # 2. Cảm ơn
    if re.match(r"^(cảm ơn|cám ơn|thank you|thanks|tks|tkss)(\s*|\W*)$", q, re.IGNORECASE):
        return "Không có chi! Rất vui được hỗ trợ bạn. Chúc bạn học tập và rèn luyện thật tốt tại TDTU!"

    # 3. Danh tính bot
    if re.match(r"^(bạn là ai|bot là ai|mày là ai|em là ai|trợ lý là ai)(\s*|\W*)$", q, re.IGNORECASE):
        return (
            "Tôi là trợ lý AI học vụ TDTU, được xây dựng trên mô hình ngôn ngữ lớn kết hợp cơ chế RAG "
            "để hỗ trợ sinh viên Trường Đại học Tôn Đức Thắng tra cứu các văn bản quy chế chính xác và nhanh chóng."
        )

    # 4. Tạm biệt
    if re.match(r"^(tạm biệt|bye|bye bye|gbye)(\s*|\W*)$", q, re.IGNORECASE):
        return "Tạm biệt bạn! Chúc bạn học tập tốt. Nếu có thắc mắc về quy chế học vụ TDTU, hãy quay lại hỏi tôi nhé!"

    # 5. Ngoài phạm vi học vụ TDTU (Thuế TNCN, tiền lương, BHXH, tài chính ngoài trường)
    tax_salary_kws = [
        "thuế thu nhập", "thuế tncn", "tính thuế", "thuế cá nhân",
        "người phụ thuộc", "giảm trừ gia cảnh", "lương của em",
        "tiền lương", "tính lương", "bảo hiểm xã hội", "bhxh",
        "hoàn thuế", "quyết toán thuế", "mã số thuế", "thuế phải nộp",
    ]
    if any(kw in q for kw in tax_salary_kws):
        return (
            "Xin lỗi bạn, tôi là trợ lý ảo AI chuyên hỗ trợ tra cứu **Quy chế Đào tạo & Học vụ của Trường Đại học Tôn Đức Thắng (TDTU)**.\n\n"
            "Câu hỏi của bạn về **thuế thu nhập cá nhân (TNCN) / tiền lương** nằm ngoài phạm vi học vụ của Nhà trường. "
            "Bạn vui lòng tham khảo các văn bản pháp luật về Thuế của Bộ Tài chính hoặc liên hệ cơ quan Thuế / bộ phận nhân sự, kế toán nơi làm việc để được hướng dẫn chi tiết nhé!"
        )

    # 6. Các chủ đề ngoài luồng khác (Crypto, chứng khoán, bất động sản, nấu ăn, cá cược)
    other_ood_kws = [
        "chứng khoán", "cổ phiếu", "tiền ảo", "bitcoin", "crypto",
        "bất động sản", "nhà đất", "công thức nấu", "cách nấu món",
        "kèo bóng đá", "tỷ số bóng đá"
    ]
    if any(kw in q for kw in other_ood_kws):
        return (
            "Xin lỗi bạn, tôi là trợ lý ảo chuyên hỗ trợ tra cứu **Quy chế Đào tạo & Học vụ của Trường Đại học Tôn Đức Thắng (TDTU)**. "
            "Câu hỏi này nằm ngoài phạm vi học vụ nhà trường nên tôi không thể hỗ trợ bạn được. "
            "Nếu bạn có thắc mắc về đăng ký môn học, điểm số, học bổng, tốt nghiệp hay học phí tại TDTU, hãy đặt câu hỏi cho tôi nhé!"
        )

    # 7. Thủ tục hành chính công / Pháp luật ngoài trường (CCCD, tạm trú, bằng lái, luật giao thông)
    civic_ood_kws = [
        "căn cước công dân", "làm cccd", "đăng ký tạm trú", "hộ chiếu",
        "bằng lái xe", "thi bằng lái", "phạt giao thông", "luật giao thông", "nồng độ cồn"
    ]
    if any(kw in q for kw in civic_ood_kws):
        return (
            "Xin lỗi bạn, tôi là trợ lý ảo AI chuyên hỗ trợ tra cứu **Quy chế Đào tạo & Học vụ của Trường Đại học Tôn Đức Thắng (TDTU)**.\n\n"
            "Câu hỏi của bạn thuộc về **thủ tục hành chính công / pháp luật ngoài trường**. "
            "Bạn vui lòng liên hệ cơ quan Công an địa phương, Cổng Dịch vụ công Quốc gia hoặc tra cứu các văn bản Luật liên quan để được giải đáp chính xác nhất nhé!"
        )

    # 8. Yêu cầu lập trình / Giải bài tập học phần cụ thể
    code_ood_kws = [
        "viết code", "viết chương trình", "code python", "code java", "code c++",
        "giải bài tập", "giải giúp bài", "bài tập về nhà"
    ]
    if any(kw in q for kw in code_ood_kws):
        return (
            "Xin lỗi bạn, tôi là trợ lý chuyên giải đáp và tra cứu **Văn bản Quy chế - Quy định Đào tạo của TDTU**, "
            "không hỗ trợ làm bài tập về nhà hoặc viết mã nguồn lập trình cho môn học cụ thể. "
            "Nếu bạn cần giải đáp về quy chế thi cử, điều kiện bảo lưu, cách tính điểm hay học bổng tại TDTU, hãy đặt câu hỏi cho tôi nhé!"
        )

    return None
