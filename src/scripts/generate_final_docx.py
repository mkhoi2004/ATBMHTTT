"""Generate 'Bao_cao_cuoi_ki_DT081.docx' based on Document/Mẫu.docx,
Báo cáo cuối kì v1.pptx, results/full/, and reference PDFs in Document/.
Written in explanatory / oral-defense narrative style ("văn bản nói / giải trình").
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

SRC_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = SRC_ROOT.parent
TEMPLATE_DOCX = PROJECT_ROOT / "Document" / "Mẫu.docx"
FIG_DIR = SRC_ROOT / "results" / "full" / "figures"
OUT_DOCX = PROJECT_ROOT / "Bao_cao_cuoi_ki_DT081.docx"

NEW_TITLE = "PHÂN LOẠI MALWARE PE TỪ EMBER VÀ KIỂM TRA DRIFT THEO THỜI GIAN"
NEW_GVHD = "ThS. Phạm Trọng Huynh"
OLD_GVHD = "ThS. Đinh Thị Hồng Loan"


def _replace_para_text(para, new_text: str) -> None:
    """Replace full paragraph text while preserving the first run's formatting."""
    if not para.runs:
        para.text = new_text
        return
    para.runs[0].text = new_text
    for r in para.runs[1:]:
        r.text = ""


def _add_body_para(doc: Document, text: str, bold_prefix: str | None = None, space_after: int = 6) -> None:
    p = doc.add_paragraph(style="Normal")
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Inches(0.35)
    p.paragraph_format.line_spacing = 1.35
    p.paragraph_format.space_after = Pt(space_after)
    if bold_prefix:
        r_b = p.add_run(bold_prefix)
        r_b.bold = True
        r_b.font.name = "Times New Roman"
        r_b.font.size = Pt(13)
        r_t = p.add_run(text)
        r_t.font.name = "Times New Roman"
        r_t.font.size = Pt(13)
    else:
        r_t = p.add_run(text)
        r_t.font.name = "Times New Roman"
        r_t.font.size = Pt(13)


def _add_plain_heading(doc: Document, text: str, centered: bool = False, page_break: bool = False, size: int = 13) -> None:
    """Add a bold Normal-styled heading (used in MỞ ĐẦU so Heading 1/2 auto-numbering starts at CHƯƠNG 1)."""
    p = doc.add_paragraph(style="Normal")
    p.paragraph_format.page_break_before = page_break
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER if centered else WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text)
    r.bold = True
    r.font.name = "Times New Roman"
    r.font.size = Pt(size)
    r.font.color.rgb = RGBColor(0x0B, 0x22, 0x53)


def _add_heading(doc: Document, text: str, level: int) -> None:
    style_name = f"Heading {level}"
    p = doc.add_paragraph(style=style_name)
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    if level == 1:
        p.paragraph_format.page_break_before = True
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r.bold = True
        r.font.size = Pt(15)
        r.font.color.rgb = RGBColor(0x0B, 0x22, 0x53)
    elif level == 2:
        r.bold = True
        r.font.size = Pt(13.5)
        r.font.color.rgb = RGBColor(0x0B, 0x22, 0x53)
    else:
        r.bold = True
        r.font.size = Pt(13)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(6)


def _add_seq_caption(doc: Document, label: str, seq_name: str, number: int, text: str, space_before: int = 4, space_after: int = 8) -> None:
    """Insert a native Word SEQ caption (Insert Caption compatible)."""
    p = doc.add_paragraph(style="Caption")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)

    def _run(txt: str | None = None, fld_type: str | None = None, instr: str | None = None):
        r = p.add_run()
        r.italic = True
        r.font.name = "Times New Roman"
        r.font.size = Pt(11.5)
        if txt is not None:
            t_el = r._r.makeelement(qn("w:t"))
            t_el.set(qn("xml:space"), "preserve")
            t_el.text = txt
            r._r.append(t_el)
        if fld_type is not None:
            fc = r._r.makeelement(qn("w:fldChar"))
            fc.set(qn("w:fldCharType"), fld_type)
            r._r.append(fc)
        if instr is not None:
            it = r._r.makeelement(qn("w:instrText"))
            it.set(qn("xml:space"), "preserve")
            it.text = instr
            r._r.append(it)

    _run(txt=f"{label} ")
    _run(fld_type="begin")
    _run(instr=f" SEQ {seq_name} \\* ARABIC ")
    _run(fld_type="separate")
    _run(txt=str(number))
    _run(fld_type="end")
    _run(txt=f": {text}")


_FIG_COUNTER = 0
_TBL_COUNTER = 0


def _add_figure(doc: Document, fig_name: str, caption: str, width_in: float = 6.2) -> None:
    global _FIG_COUNTER
    fig_path = FIG_DIR / fig_name
    if not fig_path.exists():
        return
    _FIG_COUNTER += 1
    p_img = doc.add_paragraph(style="Normal")
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.add_run().add_picture(str(fig_path), width=Inches(width_in))

    clean_cap = caption.split(":", 1)[1].strip() if ":" in caption else caption
    _add_seq_caption(doc, "Hình minh họa", "Hình_minh_họa", _FIG_COUNTER, clean_cap, space_before=3, space_after=8)


def _add_table(doc: Document, caption: str, headers: list[str], rows: list[list[str]]) -> None:
    global _TBL_COUNTER
    _TBL_COUNTER += 1
    clean_cap = caption.split(".", 1)[1].strip() if "." in caption else caption
    _add_seq_caption(doc, "Bảng", "Bảng", _TBL_COUNTER, clean_cap, space_before=8, space_after=4)

    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"

    for j, h in enumerate(headers):
        cell = tbl.cell(0, j)
        shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="0B2253"/>')
        cell._tc.get_or_add_tcPr().append(shading)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        r.bold = True
        r.font.name = "Times New Roman"
        r.font.size = Pt(11)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for i, row_vals in enumerate(rows, start=1):
        for j, val in enumerate(row_vals):
            cell = tbl.cell(i, j)
            if i % 2 == 0:
                shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F4F6FA"/>')
                cell._tc.get_or_add_tcPr().append(shading)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(val)
            r.font.name = "Times New Roman"
            r.font.size = Pt(11)

    sp = doc.add_paragraph(style="Normal")
    sp.paragraph_format.space_after = Pt(4)


def build_report() -> None:
    doc = Document(str(TEMPLATE_DOCX))

    # 1. Update cover pages, acknowledgements, declaration, and abbreviations in-place
    for idx, p in enumerate(doc.paragraphs[:172]):
        txt = p.text
        if "ĐỒ ÁN TỐT NGHIỆP" in txt:
            _replace_para_text(p, txt.replace("ĐỒ ÁN TỐT NGHIỆP", "BÁO CÁO CUỐI KÌ — ĐỀ TÀI DT081"))
        elif "NGÀNH CÔNG NGHỆ THÔNG TIN" in txt:
            _replace_para_text(p, "MÔN: AN TOÀN VÀ BẢO MẬT HỆ THỐNG THÔNG TIN")
        elif "NGHIÊN CỨU VÀ XÂY DỰNG HỆ THỐNG QUẢN LÝ PHÒNG KHÁM NHA KHOA" in txt:
            _replace_para_text(p, NEW_TITLE)
        elif OLD_GVHD in txt and idx < 38:
            _replace_para_text(p, txt.replace(OLD_GVHD, NEW_GVHD))
        elif idx == 40:
            _replace_para_text(
                p,
                f"Em xin chân thành cảm ơn thầy {NEW_GVHD}, giảng viên hướng dẫn môn An toàn và Bảo mật Hệ thống Thông tin, đã tận tình định hướng, góp ý phương pháp thực nghiệm và tạo điều kiện để em hoàn thành đề tài DT081 đúng tiến độ.",
            )
        elif idx == 50:
            _replace_para_text(
                p,
                "Em xin cam đoan đây là báo cáo nghiên cứu và thực nghiệm của riêng em cho đề tài DT081. Mọi số liệu, mã nguồn, kết quả kiểm thử và biểu đồ trình bày trong báo cáo đều được trích xuất trung thực từ quá trình chạy thực nghiệm trên tập dữ liệu công khai EMBER 2017–2018; các tài liệu tham khảo đều được trích dẫn đầy đủ.",
            )

    # Clear old TOC/LOF entries (paragraphs 64..167) and insert clean note
    for idx in range(64, 168):
        if idx < len(doc.paragraphs) and doc.paragraphs[idx].text.strip():
            _replace_para_text(doc.paragraphs[idx], "")
    if len(doc.paragraphs) > 65:
        _replace_para_text(
            doc.paragraphs[65],
            "[Mục lục và Danh mục hình sẽ tự động cập nhật khi mở bằng Microsoft Word: Chuột phải → Update Field]",
        )

    # Update Table 0 (weekly progress log) and Table 1 (abbreviations) from Mẫu.docx
    if len(doc.tables) >= 2:
        t0 = doc.tables[0]
        dt081_weeks = [
            ("Tuần 1–2", "Đọc bài báo nền Q1 (10.1016/j.cose.2024.104082), lập phiếu tái lập & thiết kế khung DT081", "Trực tuyến / Phòng lab", ""),
            ("Tuần 3–4", "Tải EMBER 2017v2 & 2018, sửa lỗi FeatureHasher, vector hóa Parquet & làm sạch chống rò rỉ", "Máy trạm cục bộ", ""),
            ("Tuần 5–6", "Xây dựng Strict Temporal Split, Threat Model, kiểm thử pytest (12/12) & chạy 3 seeds", "Máy trạm cục bộ", ""),
            ("Tuần 7–8", "Phân tích ROC/Youden/Cost, Calibration, PSI/KS, SHAP, avclass & hoàn thiện báo cáo", "Trực tuyến / HCMUNRE", ""),
        ]
        for r_idx in range(1, len(t0.rows)):
            if r_idx - 1 < len(dt081_weeks):
                vals = dt081_weeks[r_idx - 1]
                for c_idx, val in enumerate(vals):
                    if c_idx < len(t0.rows[r_idx].cells):
                        t0.rows[r_idx].cells[c_idx].text = val
            else:
                for cell in t0.rows[r_idx].cells:
                    cell.text = ""

        t1 = doc.tables[1]
        abbrs = [
            ("1", "AST", "Abstract Syntax Tree (Cây cú pháp trừu tượng)"),
            ("2", "AUC", "Area Under the ROC Curve (Diện tích dưới đường cong ROC)"),
            ("3", "AUT", "Area Under Time (Diện tích dưới đường cong thời gian — TESSERACT)"),
            ("4", "DDM", "Drift Detection Method (Phương pháp phát hiện trôi dạt khái niệm)"),
            ("5", "ECE", "Expected Calibration Error (Sai số hiệu chuẩn kỳ vọng)"),
            ("6", "EMBER", "Elastic Malware Benchmark for Empowering Researchers"),
            ("7", "FNR / FPR", "False Negative Rate / False Positive Rate"),
            ("8", "KS-test", "Kiểm định phi tham số Kolmogorov-Smirnov"),
            ("9", "LightGBM", "Light Gradient Boosting Machine"),
            ("10", "LogReg", "Logistic Regression (Hồi quy Logistic)"),
            ("11", "PE", "Portable Executable (Định dạng tệp thực thi Windows)"),
            ("12", "PSI", "Population Stability Index (Chỉ số ổn định phân phối)"),
            ("13", "RF", "Random Forest (Rừng ngẫu nhiên)"),
            ("14", "SHAP", "SHapley Additive exPlanations"),
            ("15", "SOC / EDR", "Security Operations Center / Endpoint Detection and Response"),
            ("16", "TPR", "True Positive Rate (Độ nhạy / Recall)"),
        ]
        # Remove extra rows in t1 beyond len(abbrs) + 1
        while len(t1.rows) > len(abbrs) + 1:
            t1._tbl.remove(t1.rows[-1]._tr)
        for idx_a, (stt, sym, meaning) in enumerate(abbrs, start=1):
            t1.rows[idx_a].cells[0].text = stt
            t1.rows[idx_a].cells[1].text = sym
            t1.rows[idx_a].cells[2].text = meaning

    if len(doc.paragraphs) > 170:
        _replace_para_text(doc.paragraphs[170], "")

    # 2. Remove all body elements from paragraph [172] (MỞ ĐẦU) onward up to sectPr
    body = doc._body._body
    anchor_el = doc.paragraphs[172]._element
    children = list(body)
    start_idx = children.index(anchor_el)
    for child in children[start_idx:]:
        if child.tag.endswith("sectPr"):
            continue
        body.remove(child)

    # ==================================================================
    # MỞ ĐẦU (Dùng Normal bold giống Mẫu.docx để không nhảy số Heading 1/2)
    # ==================================================================
    _add_plain_heading(doc, "MỞ ĐẦU", centered=True, page_break=True, size=15)

    _add_plain_heading(doc, "1. Lý do chọn đề tài", size=13.5)
    _add_body_para(
        doc,
        "Trong công tác bảo đảm an toàn thông tin hiện đại, mã độc nhắm vào tệp thực thi Windows PE (Portable Executable) vẫn là một trong những mối đe dọa phổ biến và gây thiệt hại nghiêm trọng nhất. Các phương pháp phát hiện dựa trên chữ ký (signature) truyền thống vốn mang tính bị động vì luôn đòi hỏi mẫu mã độc phải được phát hiện và phân tích trước khi tạo luật nhận diện. Do đó, học máy (Machine Learning) đã trở thành hướng tiếp cận chủ đạo nhờ khả năng tổng quát hóa trên các đặc trưng tĩnh của tệp PE [2], [4].",
    )
    _add_body_para(
        doc,
        "Tuy nhiên, khi đưa mô hình học máy vào vận hành thực tế tại các trung tâm giám sát an toàn mạng (SOC) hay hệ thống phát hiện điểm cuối (EDR), một thách thức lớn nảy sinh là hiện tượng trôi dạt khái niệm theo thời gian (Concept Drift / Temporal Degradation). Cụ thể, các họ mã độc mới liên tục xuất hiện, trong khi các họ cũ thay đổi kỹ thuật đóng gói (packing) và làm rối (obfuscation) để né tránh bộ phân loại tĩnh [3], [5]. Nếu mô hình chỉ được đánh giá bằng cách chia ngẫu nhiên (random split) trên dữ liệu tĩnh mà bỏ qua trục thời gian, kết quả thu được thường lạc quan giả tạo và sụt giảm mạnh khi triển khai thực tế.",
    )
    _add_body_para(
        doc,
        "Xuất phát từ bài báo Q1 được giao làm tài liệu nền — nghiên cứu của Anthony J. Rose và cộng sự (2025) trên tạp chí Computers & Security về phân loại mã độc bằng Abstract Syntax Tree (AST) và L-moments [1] — kết hợp với các nghiên cứu thực nghiệm về suy giảm theo thời gian trên EMBER [2], [3], đề tài DT081 được thực hiện nhằm tái lập có chọn lọc phương pháp luận của bài báo nền, mở rộng sang bài toán phân loại PE malware quy mô lớn trên EMBER 2017–2018, đồng thời tích hợp hiệu chỉnh xác suất, bộ phát hiện drift (DDM) và giải thích mô hình (PSI, SHAP, avclass).",
    )

    _add_plain_heading(doc, "2. Mục tiêu của đề tài", size=13.5)
    _add_body_para(
        doc,
        "Mục tiêu tổng quát của đề tài là xây dựng và đánh giá một khung thực nghiệm tái lập được (reproducible pipeline) cho bài toán phân loại mã độc PE từ dữ liệu EMBER dưới tác động của sự biến thiên theo thời gian. Cụ thể, báo cáo giải quyết bốn mục tiêu trọng tâm sau:",
    )
    _add_body_para(doc, "Tải dữ liệu gốc EMBER 2017v2 và EMBER 2018 từ nguồn chính thức, vector hóa sang định dạng Parquet (2.381 đặc trưng), lập manifest kiểm tra mã băm SHA256 và làm sạch chống rò rỉ dữ liệu xuyên năm.", bold_prefix="Mục tiêu 1 (Quản trị dữ liệu & chống leakage): ")
    _add_body_para(doc, "Tái lập có chọn lọc tư duy của bài báo nền Q1 [1] (Logistic Regression, chuẩn hóa StandardScaler, tối ưu ngưỡng Youden's Index và hàm chi phí bất đối xứng) làm baseline đối chiếu với các mô hình cây mạnh (LightGBM, Random Forest) trên phân chia thời gian nghiêm ngặt.", bold_prefix="Mục tiêu 2 (Tái lập có chọn lọc & mở rộng mô hình): ")
    _add_body_para(doc, "Bổ sung cơ chế hiệu chỉnh xác suất hậu kiểm (Platt Sigmoid Calibration) để cải thiện độ tin cậy xác suất (Brier Score, ECE) và cơ chế tái huấn luyện kích hoạt theo drift (DDM) chỉ sử dụng 5% ngân sách nhãn khi có cảnh báo.", bold_prefix="Mục tiêu 3 (Hiệu chỉnh & thích nghi Drift): ")
    _add_body_para(doc, "Đánh giá đa seed (3 seeds độc lập) với các chỉ số vận hành chặt chẽ (AUT-F1 kèm 95% Bootstrap CI, ROC-AUC, TPR@1%FPR, TPR@0.1%FPR), kết hợp phân tích Feature Drift (PSI, KS-test), giải thích SHAP và phân tích tỷ lệ bỏ sót (FNR) theo từng họ mã độc.", bold_prefix="Mục tiêu 4 (Đánh giá công bằng & giải thích): ")

    _add_plain_heading(doc, "3. Đối tượng và phạm vi nghiên cứu", size=13.5)
    _add_body_para(
        doc,
        "Đối tượng nghiên cứu của đề tài là tệp thực thi Windows PE được biểu diễn qua 2.381 đặc trưng tĩnh theo chuẩn EMBER v2 [2], cùng với diễn biến phân phối đặc trưng và hiệu năng mô hình qua 12 tháng liên tiếp của năm 2018. Về phạm vi dữ liệu, nghiên cứu sử dụng toàn bộ dữ liệu công khai EMBER 2017v2 (1,1 triệu mẫu gốc, sau làm sạch còn 800.000 mẫu có nhãn) làm tập huấn luyện/hiệu chỉnh và EMBER 2018 (1,0 triệu mẫu gốc, sau làm sạch và khử trùng lặp còn 750.000 mẫu) làm tập kiểm tra theo từng tháng. Toàn bộ thực nghiệm được thực hiện an toàn trên dữ liệu công khai trong môi trường cục bộ cô lập.",
    )

    _add_plain_heading(doc, "4. Phương pháp thực hiện", size=13.5)
    _add_body_para(
        doc,
        "Về mặt lý thuyết, em khảo sát và đối chiếu ba nhóm tài liệu cốt lõi: bài báo nền Q1 về AST và L-moments [1], các công trình về phân loại PE và suy giảm theo thời gian trên EMBER/TESSERACT [2], [3], [4], [5], và các phương pháp nền tảng về phát hiện drift (DDM) [6], giải thích mô hình (SHAP) [7], hiệu chỉnh xác suất [8] và tối ưu ngưỡng theo chi phí [9], [10]. Về mặt thực nghiệm, toàn bộ mã nguồn được xây dựng bằng Python (LightGBM, scikit-learn, PyArrow, SHAP, pytest) với quy trình kiểm thử tự động (unit, negative và integration tests) trước khi chạy ma trận thí nghiệm 3 seeds và tổng hợp biểu đồ.",
    )

    _add_plain_heading(doc, "5. Bố cục của báo cáo", size=13.5)
    _add_body_para(doc, "Ngoài phần Mở đầu, Kết luận và Tài liệu tham khảo, nội dung chính của báo cáo được trình bày theo ba chương với giọng văn giải trình chi tiết từng bước thực hiện và ý nghĩa từng kết quả:")
    _add_body_para(doc, "Trình bày tổng quan bài toán phát hiện malware PE, hiện tượng Concept Drift, phân tích phương pháp của bài báo nền Q1 [1] cùng 6 hạn chế cần khắc phục và bảng ánh xạ sang đề tài DT081.", bold_prefix="- Chương 1. Tổng quan tài liệu: ")
    _add_body_para(doc, "Giải trình chi tiết quy trình tải dữ liệu, vector hóa sang Parquet, làm sạch streaming chống rò rỉ, chiến lược Strict Temporal Split, mô hình hóa mối đe dọa (Threat Model), thiết kế các mô hình, hiệu chuẩn Platt, DDM và bộ chỉ số đánh giá.", bold_prefix="- Chương 2. Phương pháp thực hiện: ")
    _add_body_para(doc, "Báo cáo cấu hình phần cứng/phần mềm, kết quả tổng hợp đa mô hình qua 3 seeds, giải thích chi tiết từng biểu đồ (Temporal Degradation, ROC với Youden/Cost, Confusion Matrix, Reliability Diagram, PSI Feature Drift, SHAP, Family FNR, Chi phí tính toán) và các tình huống phản biện kỹ thuật.", bold_prefix="- Chương 3. Cài đặt thử nghiệm, kết quả và đánh giá: ")

    # ==================================================================
    # CHƯƠNG 1. TỔNG QUAN TÀI LIỆU
    # ==================================================================
    _add_heading(doc, "CHƯƠNG 1. TỔNG QUAN TÀI LIỆU", 1)

    _add_heading(doc, "Tổng quan về bài toán phân loại Malware PE và Concept Drift", 2)
    _add_heading(doc, "Thực trạng mối đe dọa PE Malware và hạn chế của phát hiện dựa trên chữ ký", 3)
    _add_body_para(
        doc,
        "Trong công tác bảo đảm an toàn thông tin, tệp thực thi Windows PE (Portable Executable) vẫn là mục tiêu tấn công phổ biến nhất. Các phương pháp phát hiện dựa trên chữ ký truyền thống mang tính bị động vì luôn đòi hỏi mẫu mã độc mới phải được thu thập và phân tích trước khi tạo luật nhận diện. Do đó, học máy đã trở thành hướng tiếp cận chủ đạo nhờ khả năng tổng quát hóa trên các đặc trưng tĩnh của tệp PE [2], [4].",
    )
    _add_heading(doc, "Hiện tượng trôi dạt khái niệm (Concept Drift) và suy giảm theo thời gian", 3)
    _add_body_para(
        doc,
        "Khi một hệ thống học máy được huấn luyện để phân loại tệp thực thi PE (gồm hai lớp: lành tính — benign và mã độc — malware), giả định ngầm định truyền thống là dữ liệu trong quá khứ (tập huấn luyện) và dữ liệu trong tương lai (tập kiểm tra/triển khai) tuân theo cùng một phân phối xác suất đồng nhất (i.i.d.). Trong an toàn thông tin, giả định này bị phá vỡ liên tục [3], [5]. Kẻ tấn công chủ động thay đổi cấu trúc tệp PE, thêm các đoạn mã đệm, mã hóa payload hoặc sử dụng packer mới, trong khi phần mềm hợp pháp cũng thay đổi trình biên dịch và thư viện hệ thống theo thời gian. Sự thay đổi phân phối đầu vào P(X) (Covariate/Feature Drift) và sự thay đổi ranh giới quyết định P(Y|X) (Concept Drift) làm tỷ lệ bỏ sót mã độc (False Negative Rate — FNR) tăng cao nếu mô hình không được giám sát và cập nhật kịp thời.",
    )

    _add_heading(doc, "Các nghiên cứu và hệ thống liên quan", 2)
    _add_heading(doc, "Bài báo nền Q1: Phân loại PowerShell bằng AST và L-moments (Rose et al., 2025)", 3)
    _add_body_para(
        doc,
        "Bài báo nền chính của đề tài DT081 là công trình \"Malware classification through Abstract Syntax Trees and L-moments\" đăng trên Computers & Security (2025) [1]. Trong nghiên cứu này, nhóm tác giả giải quyết bài toán phát hiện script PowerShell (.ps1) độc hại trên tập dữ liệu gồm 7.014 script (5.085 độc hại từ GitHub/MalwareBazaar và 1.929 lành tính). Quy trình của bài báo đi qua bốn bước: (1) dùng PowerShell Parser chuyển mã nguồn thành cây cú pháp trừu tượng (AST) và tuần tự hóa ra XML; (2) nạp XML vào thư viện NetworkX để dựng đồ thị vô hướng và tính ba độ đo centrality cho từng nút (Degree, Closeness, Betweenness); (3) tóm tắt phân phối các độ đo centrality bằng bốn L-moments và L-moment ratios (λ1, λ2, τ3, τ4) [11] kết hợp số lượng nút; (4) cân bằng tập train bằng SMOTE, chuẩn hóa StandardScaler và huấn luyện Logistic Regression (L1 penalty, C=10, solver newton-cholesky), sau đó tối ưu ngưỡng quyết định bằng Youden's Index (đạt ngưỡng 0.67, ROC-AUC = 0.84, F1 = 0.79) và hàm chi phí bất đối xứng (ngưỡng 0.82), cho hiệu năng vượt trội Windows Defender (chỉ đạt Recall = 0.20, F1 = 0.33).",
    )
    _add_heading(doc, "Các nghiên cứu phát hiện Malware PE trên Header và bộ dữ liệu EMBER", 3)
    _add_body_para(
        doc,
        "Bên cạnh bài báo nền [1], các nghiên cứu về tệp PE nhị phân cho thấy việc khai thác đặc trưng tĩnh từ header và cấu trúc PE mang lại tốc độ xử lý rất cao [4]. Đặc biệt, bộ dữ liệu chuẩn EMBER do Anderson và Roth công bố [2] cung cấp 2.381 đặc trưng trích xuất bằng LIEF, giúp chuẩn hóa việc so sánh các mô hình trên quy mô hàng triệu tệp.",
    )
    _add_heading(doc, "Khung đánh giá TESSERACT và nghiên cứu Temporal Degradation", 3)
    _add_body_para(
        doc,
        "Tiếp nối hướng đánh giá thực tế, Pendlebury và cộng sự [5] đề xuất khung đánh giá TESSERACT cùng chỉ số Area Under Time (AUT) để loại bỏ thiên lệch thời gian (temporal bias), còn nghiên cứu thực nghiệm đa tập dữ liệu của Quỳnh và cộng sự [3] chứng minh sự suy giảm hiệu năng mang tính bất đối xứng khi huấn luyện trên dữ liệu cũ (2017) và kiểm tra trên dữ liệu mới (2018–2020), đồng thời chỉ ra hiệu quả tiết kiệm nhãn của các bộ phát hiện trôi dạt như DDM [6].",
    )

    _add_heading(doc, "Cơ sở lý thuyết nền tảng", 2)
    _add_heading(doc, "Không gian 2.381 đặc trưng tĩnh EMBER v2", 3)
    _add_body_para(
        doc,
        "Mỗi mẫu PE trong không gian EMBER v2 được biểu diễn bởi vector 2.381 chiều số thực (float32) chia thành 8 nhóm: Byte Histogram (256 chiều), Byte-Entropy Histogram (256 chiều), String Extractor (104 chiều), General & Header (72 chiều), Section Info (255 chiều) và Imports/Exports/DataDirectories (1.438 chiều) [2].",
    )
    _add_heading(doc, "Các thuật toán phân loại: Logistic Regression, Random Forest và LightGBM", 3)
    _add_body_para(
        doc,
        "Đề tài đối chiếu ba họ mô hình: Logistic Regression (tái lập lớp mô hình tuyến tính và cơ chế tối ưu ngưỡng Youden/Cost-Weighted của bài báo [1]), Random Forest (bagging cây quyết định) và LightGBM (Gradient Boosted Decision Trees tối ưu cho dữ liệu bảng nhiều chiều).",
    )
    _add_heading(doc, "Hiệu chuẩn xác suất (Platt Sigmoid) và phát hiện trôi dạt (DDM)", 3)
    _add_body_para(
        doc,
        "Platt Sigmoid Calibration [8] sử dụng một hàm logistic một chiều học trên tập hiệu chỉnh riêng biệt (2017-11..12) để ánh xạ đầu ra thô của mô hình về xác suất hiệu chuẩn tốt, đo lường bằng Brier Score và Expected Calibration Error (ECE). Song song đó, thuật toán DDM (Drift Detection Method) [6] theo dõi chuỗi lỗi dự báo nhị phân theo từng tháng; khi tỷ lệ lỗi p_t cộng độ lệch chuẩn s_t vượt ngưỡng cảnh báo p_min + 3·s_min, mô hình được kích hoạt tái huấn luyện với chỉ 5% mẫu có nhãn của tháng hiện tại.",
    )
    _add_heading(doc, "Phân tích Feature Drift (PSI, KS-test) và giải thích mô hình (SHAP)", 3)
    _add_body_para(
        doc,
        "Population Stability Index (PSI) và kiểm định phi tham số Kolmogorov-Smirnov (KS-test) giúp phát hiện sớm những đặc trưng PE bị dịch chuyển phân phối, trong khi SHAP (SHapley Additive exPlanations) [7] dựa trên lý thuyết trò chơi giải thích mức độ đóng góp của từng đặc trưng trong mô hình LightGBM.",
    )

    _add_heading(doc, "Nhận xét và định hướng của đề tài", 2)
    _add_heading(doc, "Sáu hạn chế của bài báo nền cần khắc phục", 3)
    _add_body_para(
        doc,
        "Khi đọc và lập phiếu tái lập bài báo [1], em ghi nhận sáu hạn chế cốt lõi cần khắc phục khi chuyển sang bài toán phân loại PE malware: (1) bài báo không công khai mã nguồn đầy đủ và bộ dữ liệu ghép sẵn ('Data available on request'); (2) phương pháp phụ thuộc hoàn toàn vào PowerShell AST SDK nên không thể áp dụng trực tiếp cho tệp thực thi PE nhị phân đã biên dịch (EMBER chỉ cung cấp vector 2.381 chiều để tránh phát tán mã độc gốc); (3) bài báo chỉ chia ngẫu nhiên stratified 80/20, bỏ qua hoàn toàn kiểm tra suy giảm theo thời gian (temporal drift); (4) chi phí trích xuất AST và tính centrality đồ thị rất lớn, trung bình mất 40,26 giây cho một script độc hại và cá biệt lên tới 8.689,13 giây (~2,4 giờ); (5) chỉ đánh giá một mô hình tuyến tính đơn lẻ và thiếu chỉ số vận hành ở vùng báo động giả thấp (TPR@1%FPR, TPR@0.1%FPR); (6) chỉ báo cáo trên một lần chia duy nhất, thiếu kiểm định đa seed và thiếu đánh giá hiệu chuẩn xác suất (Brier/ECE).",
    )
    _add_heading(doc, "Định hướng giải quyết và điểm mới của đề tài DT081", 3)
    _add_body_para(
        doc,
        "Từ sáu hạn chế trên, đề tài DT081 định hướng kế thừa có chọn lọc tư duy phân loại và tối ưu ngưỡng của bài báo nền, đồng thời mở rộng sang bộ dữ liệu EMBER PE quy mô lớn với Strict Temporal Split, Platt Calibration, DDM Retraining và giải thích PSI/SHAP/avclass như tổng hợp ở Bảng 1.",
    )

    _add_table(
        doc,
        "Bảng 1. Ánh xạ phương pháp từ bài báo nền Q1 (Rose et al., 2025) sang khung thực nghiệm DT081",
        ["Thành phần", "Bài báo nền Q1 (2025)", "Khung thực nghiệm DT081 (EMBER)", "Lý do kế thừa / điều chỉnh"],
        [
            ["Đối tượng & Dữ liệu", "7.014 PowerShell (.ps1)", "1,55 triệu PE sạch (EMBER 2017–2018)", "Mở rộng sang PE quy mô lớn, có manifest SHA256"],
            ["Chia tập", "Stratified 80/20 ngẫu nhiên", "Strict Temporal Split (2017 → 12 tháng 2018)", "Khắc phục thiếu đánh giá thời gian & rò rỉ"],
            ["Mô hình", "Logistic Regression (L1, C=10)", "LogReg (baseline paper), RF, LightGBM", "So sánh tuyến tính vs. mô hình cây 2.381 chiều"],
            ["Ngưỡng & Hiệu chuẩn", "Youden's Index & Cost-Weighted", "Youden/Cost + Platt Sigmoid (Brier/ECE)", "Giữ tư duy ngưỡng bài báo, thêm hiệu chuẩn"],
            ["Thích nghi Drift", "Không có (tĩnh)", "DDM Drift-Triggered Retraining (5% nhãn)", "Giảm suy giảm theo thời gian, tiết kiệm nhãn"],
            ["Giải thích & Chi phí", "L-moments AST (40.26s/script)", "PSI/KS + SHAP + avclass (40.83 ms/1k)", "Tốc độ đáp ứng triển khai SOC/EDR thực tế"],
        ],
    )

    # ==================================================================
    # CHƯƠNG 2. PHƯƠNG PHÁP THỰC HIỆN
    # ==================================================================
    _add_heading(doc, "CHƯƠNG 2. PHƯƠNG PHÁP THỰC HIỆN", 1)

    _add_heading(doc, "Chuẩn bị dữ liệu EMBER và kiểm soát chất lượng", 2)
    _add_heading(doc, "Thu thập, vector hóa JSONL sang Parquet và manifest SHA256", 3)
    _add_body_para(
        doc,
        "Để đảm bảo tính tái lập và minh bạch nguồn dữ liệu, toàn bộ hai kho lưu trữ chuẩn được clone và kiểm chứng trong thư mục src/external/, bao gồm kho dữ liệu/trích xuất đặc trưng chính thức elastic/ember [2] và mã nguồn tham chiếu thực nghiệm temporal degradation [3]. Hai tệp nén gốc ember_dataset_2017_2.tar.bz2 (1.670,11 MB) và ember_dataset_2018_2.tar.bz2 (1.617,95 MB) được tải về trực tiếp từ máy chủ công khai của Elastic. Trong quá trình chuyển đổi các tệp JSONL sang dạng bảng bằng PEFeatureExtractor(2), mã nguồn gốc của elastic/ember gặp lỗi không tương thích với scikit-learn phiên bản mới (>= 1.3) tại phép biến đổi FeatureHasher đối với chuỗi ký tự đơn lẻ (dòng 192 tệp features.py). Nhóm đã khắc phục triệt để lỗi này và xây dựng script vectorize_to_parquet.py chạy song song 10 tiến trình (workers), ghi theo từng lô 25.000 dòng ra hai tệp Parquet nén Snappy: ember2017_raw.parquet (1.100.000 mẫu) và ember2018_raw.parquet (1.000.000 mẫu).",
    )
    _add_body_para(
        doc,
        "Mỗi mẫu PE trong bảng dữ liệu gồm 2.381 đặc trưng số thực (float32) chia thành 8 nhóm theo chuẩn EMBER v2 (từ feature_0000 đến feature_2380), đi kèm bốn trường siêu dữ liệu là sha256, appeared (tháng-năm xuất hiện), label (0: benign, 1: malware, -1: unlabeled) và avclass (tên họ mã độc). Toàn bộ mã băm SHA256 của tệp, thông tin giấy phép và thống kê chất lượng được ghi nhận tự động trong data_manifest.json.",
    )

    _add_heading(doc, "Làm sạch dữ liệu streaming (PyArrow) và khử trùng lặp chống rò rỉ", 3)
    _add_body_para(
        doc,
        "Một thách thức kỹ thuật thực tế khi làm việc với 2,1 triệu mẫu x 2.381 đặc trưng là dung lượng bảng trên bộ nhớ RAM vượt quá 20 GB nếu nạp đồng thời bằng Pandas, trong khi máy thử nghiệm có 15,73 GB RAM vật lý. Để giải quyết triệt để mà không cắt giảm quy trình kiểm tra toàn vẹn, script data_cleaning.py được thiết kế theo cơ chế streaming từng row-group bằng PyArrow (tiêu tốn dưới 1 GB RAM). Quy trình làm sạch thực hiện ba bước nghiêm ngặt: (1) loại bỏ toàn bộ mẫu chưa gán nhãn (label == -1) — cụ thể loại 300.000 mẫu ở EMBER 2017 và 200.000 mẫu ở EMBER 2018; (2) khử trùng lặp mã băm sha256 trong nội bộ từng tập và xuyên năm theo thứ tự thời gian (giữ lại mẫu ở năm cũ 2017 và loại bản trùng ở năm mới 2018), qua đó phát hiện và loại bỏ chính xác 50.000 mẫu bị rò rỉ giữa 2017 và 2018; (3) xác minh không có bất kỳ giá trị NaN hay Inf nào. Kết quả thu được tập sạch chuẩn gồm 800.000 mẫu EMBER 2017 (400.000 benign, 400.000 malware) và 750.000 mẫu EMBER 2018 (350.000 benign, 400.000 malware).",
    )

    _add_heading(doc, "Thiết kế phân chia dữ liệu và mô hình hóa mối đe dọa", 2)
    _add_heading(doc, "Chiến lược phân chia thời gian nghiêm ngặt (Strict Temporal Split)", 3)
    _add_body_para(
        doc,
        "Khác với cách chia ngẫu nhiên của bài báo nền [1], đề tài áp dụng chiến lược phân chia thời gian nghiêm ngặt (Strict Temporal Split) thông qua bộ nạp load_ember_temporal_pooled() lấy mẫu reservoir theo từng row-group để đảm bảo phân bố đồng đều trên giới hạn RAM. Cụ thể: các mẫu thuộc giai đoạn 2017-01 đến 2017-10 được dùng làm tập Huấn luyện (Train, pool 100.000 mẫu/seed); hai tháng cuối 2017-11 đến 2017-12 được tách riêng làm tập Hiệu chỉnh (Calibration, 25.000 mẫu/seed) nhằm học tham số Platt Sigmoid mà tuyệt đối không chạm vào dữ liệu năm 2018; và toàn bộ năm 2018 được chia thành 12 tập Kiểm tra độc lập theo từng tháng từ 2018-01 đến 2018-12 (25.000 mẫu/tháng).",
    )
    _add_heading(doc, "Mô hình hóa mối đe dọa (Threat Model) và ranh giới tin cậy", 3)
    _add_body_para(
        doc,
        "Về Threat Model: ranh giới tin cậy (trust boundary) chỉ cho phép xử lý trên tệp đặc trưng tĩnh công khai trong môi trường cục bộ cô lập, tuyệt đối không thực thi mã độc nhị phân thật. Trước khi chạy thí nghiệm chính thức, hàm assert_no_leakage() được gọi để kiểm chứng giao của tập sha256 giữa Train, Calibration và 12 tháng Test luôn bằng rỗng.",
    )

    _add_heading(doc, "Phương pháp huấn luyện, hiệu chuẩn và thích nghi Drift", 2)
    _add_heading(doc, "Cấu hình bảy biến thể mô hình đối chiếu", 3)
    _add_body_para(
        doc,
        "Hệ thống thực nghiệm đối chiếu bảy cấu hình thuộc ba họ mô hình: (1) LogReg (Paper Baseline) và LogReg (Calibrated) sử dụng Pipeline gồm StandardScaler và LogisticRegression (C=10, class_weight='balanced', solver='lbfgs'), đại diện cho mô hình tuyến tính từ bài báo gốc [1]; (2) Random Forest (Baseline & Calibrated) với 150 cây, max_depth=30, class_weight='balanced'; (3) LightGBM (Baseline, Calibrated Sigmoid và DDM Retrain) với 300 cây, num_leaves=64, is_unbalance=True và deterministic=True để tái lập chính xác theo từng seed.",
    )
    _add_heading(doc, "Tối ưu ngưỡng vận hành (Youden's Index & Cost-Weighted)", 3)
    _add_body_para(
        doc,
        "Kế thừa trực tiếp phương trình (12) và (13) của bài báo nền [1], báo cáo khảo sát đồng thời ngưỡng cân bằng Youden's Index (J = max(TPR - FPR)) [9] và ngưỡng chi phí bất đối xứng Cost-Weighted (C = 5·FPR + 1·FNR) [10] nhằm đánh giá sự đánh đổi giữa báo động giả (FP) và bỏ sót mã độc (FN).",
    )
    _add_heading(doc, "Cơ chế tái huấn luyện kích hoạt theo DDM (ngân sách 5% nhãn)", 3)
    _add_body_para(
        doc,
        "Với biến thể DDM Retrain, mô hình LightGBM ban đầu dự báo trên tháng t, sau đó thuật toán DDM [6] cập nhật tỷ lệ lỗi p_t và độ lệch chuẩn s_t. Nếu điều kiện trôi dạt (p_t + s_t >= p_min + 3·s_min) được kích hoạt, hệ thống giả lập quy trình SOC gán nhãn khẩn cấp chỉ 5% số mẫu của tháng t, gộp vào tập huấn luyện tích lũy và tái huấn luyện lại mô hình cho các tháng tiếp theo (t + 1). Nhờ vậy, chi phí gán nhãn giảm tới 95% so với việc cập nhật định kỳ toàn bộ hàng tháng.",
    )

    _add_heading(doc, "Phương pháp đánh giá và kế hoạch kiểm thử", 2)
    _add_heading(doc, "Bộ chỉ số đánh giá đa chiều (AUT-F1, Low-FPR, Brier/ECE)", 3)
    _add_body_para(
        doc,
        "Nhằm đánh giá công bằng và tránh bẫy chỉ báo cáo Accuracy trên dữ liệu bảo mật [5], đề tài sử dụng bốn nhóm thước đo: (1) Độ bền vững theo thời gian qua Area Under Time (AUT-F1) tính bằng tích phân hình thang qua 12 tháng kèm khoảng tin cậy 95% Bootstrap CI (2.000 lần lặp) trên 3 seeds {42, 123, 456}; (2) Chỉ số vận hành tại ngưỡng cảnh báo giả thấp gồm ROC-AUC, TPR@1%FPR và TPR@0.1%FPR; (3) Độ tin cậy xác suất qua Brier Score và Expected Calibration Error (ECE, 10 bins); (4) Giải trình nguyên nhân suy giảm qua PSI, KS-test, SHAP TreeExplainer [7] và phân tích FNR theo họ avclass.",
    )
    _add_heading(doc, "Kế hoạch kiểm thử tự động (Unit, Integration, Negative Tests)", 3)
    _add_body_para(
        doc,
        "Trước khi chạy ma trận thí nghiệm chính thức, toàn bộ pipeline được kiểm tra bằng bộ pytest gồm 12 kịch bản: unit test các hàm tính chỉ số/AUT, integration test chạy khép kín trên tập EMBER tổng hợp từ tạo manifest đến xuất artifact, và negative test cố tình đưa dữ liệu thiếu cột, chứa NaN/Inf, chứa label == -1 hoặc trùng sha256 để bảo đảm hệ thống phát hiện và chặn lỗi đúng quy định.",
    )

    # ==================================================================
    # CHƯƠNG 3. CÀI ĐẶT THỬ NGHIỆM, KẾT QUẢ VÀ ĐÁNH GIÁ
    # ==================================================================
    _add_heading(doc, "CHƯƠNG 3. CÀI ĐẶT THỬ NGHIỆM, KẾT QUẢ VÀ ĐÁNH GIÁ", 1)

    _add_heading(doc, "Môi trường cài đặt và ma trận thí nghiệm", 2)
    _add_heading(doc, "Cấu hình phần cứng và môi trường phần mềm", 3)
    _add_body_para(
        doc,
        "Toàn bộ thực nghiệm được triển khai trên hệ điều hành Windows 64-bit, CPU 20 luồng, 15,73 GB RAM, môi trường Python 3.10.21 quản lý bằng uv và khóa phiên bản thư viện trong requirements.txt (lightgbm>=4.6.0, scikit-learn>=1.6.0, pandas>=2.2.0, pyarrow>=14.0.0, shap>=0.46.0, pytest>=8.0.0).",
    )
    _add_heading(doc, "Ma trận thực nghiệm đa seed và cấu trúc lưu trữ artifact", 3)
    _add_body_para(
        doc,
        "Ma trận thí nghiệm chạy trên 3 seeds cố định (42, 123, 456) x 3 họ mô hình (LightGBM, Random Forest, LogReg) x 12 tháng kiểm tra (2018-01 đến 2018-12), đồng thời lưu đầy đủ raw_results.csv, summary_with_ci.json, drift_report.csv, shap_top_features.csv, error_analysis_family.csv và roc_and_calibration.json trong thư mục src/results/full/.",
    )

    _add_heading(doc, "Kết quả thực nghiệm các mô hình và biến thể", 2)
    _add_heading(doc, "Kết quả tổng hợp qua 12 tháng EMBER 2018 (3 seeds)", 3)
    _add_body_para(
        doc,
        "Bảng 2 dưới đây tổng hợp kết quả trung bình trên 3 seeds và 12 tháng của năm 2018. Có thể thấy rất rõ sự phân hóa theo cấu trúc mô hình: trên không gian 2.381 đặc trưng PE phi tuyến, mô hình tuyến tính LogReg (tái lập kiến trúc phân loại từ bài báo nền [1]) đạt AUT(F1) = 0.8204, Mean AUC = 0.8927 và TPR@1%FPR chỉ ở mức 0.2123. Khi chuyển sang Random Forest, AUT(F1) tăng lên 0.8630 (AUC = 0.9266, TPR@1%FPR = 0.3500). Vượt trội nhất là LightGBM Baseline với AUT(F1) = 0.8959, Mean AUC = 0.9549 và TPR@1%FPR = 0.5435.",
    )
    _add_body_para(
        doc,
        "Đặc biệt, khi tích hợp cơ chế thích nghi DDM Retrain vào LightGBM, mặc dù trong suốt 12 tháng thuật toán DDM chỉ kích hoạt tái huấn luyện đúng 2 lần ở seed 42, 1 lần ở seed 123 và 2 lần ở seed 456 (với 5% dữ liệu mới mỗi lần), AUT(F1) đã tăng lên 0.9116 (95% CI: [0.9102 – 0.9130]), Mean AUC đạt 0.9669 và điểm ấn tượng nhất là TPR@1%FPR tăng vọt thêm +14,76 điểm phần trăm lên 0.6911.",
    )

    _add_table(
        doc,
        "Bảng 2. Kết quả tổng hợp qua 12 tháng EMBER 2018 (trung bình 3 seeds: 42, 123, 456)",
        ["Mô hình / Biến thể", "AUT (F1)", "Mean AUC", "TPR@1%FPR", "Brier", "ECE", "Train (s)", "ms / 1k"],
        [
            ["LightGBM (DDM Retrain)", "0.9116", "0.9669", "0.6911", "0.0760", "0.0601", "114.6", "47.16"],
            ["LightGBM (Calibrated)", "0.8966", "0.9549", "0.5435", "0.0894", "0.0691", "114.6", "40.54"],
            ["LightGBM (Baseline)", "0.8959", "0.9549", "0.5435", "0.0921", "0.0767", "114.6", "40.83"],
            ["Random Forest (Calibrated)", "0.8657", "0.9266", "0.3500", "0.1127", "0.0842", "54.5", "16.90"],
            ["Random Forest (Baseline)", "0.8630", "0.9266", "0.3500", "0.1107", "0.0747", "54.5", "16.75"],
            ["LogReg (Calibrated)", "0.8332", "0.8927", "0.2123", "0.1399", "0.0994", "19.0", "85.66"],
            ["LogReg (Paper Baseline)", "0.8204", "0.8927", "0.2123", "0.1493", "0.1234", "19.0", "85.85"],
        ],
    )

    _add_heading(doc, "Phân tích suy giảm theo thời gian (Temporal Degradation)", 3)
    _add_figure(
        doc,
        "fig1_temporal_degradation.png",
        "Hình 1: Diễn biến hiệu năng (F1, ROC-AUC, TPR@1%FPR, TPR@0.1%FPR) qua 12 tháng EMBER 2018 (Mean ± 95% CI).",
        width_in=6.3,
    )
    _add_body_para(
        doc,
        "Quan sát Hình 1, một câu hỏi phản biện quan trọng thường được đặt ra là: vì sao các đường biểu diễn không giảm đơn điệu từ trái sang phải mà lại thấp ở tháng 2018-01, tăng dần ở giữa năm rồi sụt giảm đồng loạt tại tháng 2018-10? Lời giải trình từ dữ liệu thực tế cho thấy: tháng 2018-01 là điểm chuyển giao năm mới chứa nhiều mẫu khác biệt so với tập huấn luyện 2017 (LightGBM baseline chỉ đạt F1 = 0.8629, TPR@1%FPR = 0.2993); các tháng giữa năm tập trung nhiều họ phổ biến nên hiệu năng phục hồi; đến tháng 2018-10 lại xuất hiện một đợt dịch chuyển phân phối mạnh khiến cả 3 họ mô hình đều sụt giảm đồng thời. Nhờ đã kích hoạt tái huấn luyện trước đó, đường màu đỏ (LightGBM DDM Retrain) luôn nằm trên cùng với dải 95% CI rất hẹp.",
    )

    _add_heading(doc, "Đối chiếu đầu năm (2018-01) và cuối năm (2018-12)", 3)
    _add_table(
        doc,
        "Bảng 3. Đối chiếu hiệu năng giữa tháng đầu (2018-01) và tháng cuối (2018-12)",
        ["Mô hình / Biến thể", "F1 (01 → 12)", "AUC (01 → 12)", "TPR@1%FPR (01 → 12)", "FNR (01 → 12)"],
        [
            ["LightGBM (DDM Retrain)", "0.8629 → 0.9159", "0.9032 → 0.9724", "0.2993 → 0.7317", "0.1006 → 0.0750"],
            ["LightGBM (Calibrated)", "0.8652 → 0.9090", "0.9032 → 0.9684", "0.2993 → 0.6893", "0.0883 → 0.0663"],
            ["LightGBM (Baseline)", "0.8629 → 0.9110", "0.9032 → 0.9684", "0.2993 → 0.6893", "0.1006 → 0.0728"],
            ["Random Forest (Baseline)", "0.8422 → 0.8709", "0.8581 → 0.9343", "0.1471 → 0.3784", "0.1335 → 0.1378"],
            ["LogReg (Paper Baseline)", "0.7524 → 0.8291", "0.8278 → 0.8960", "0.0983 → 0.1784", "0.2391 → 0.1451"],
        ],
    )

    _add_heading(doc, "Phân tích đường cong ROC, ngưỡng vận hành và ma trận nhầm lẫn", 3)
    _add_heading(doc, "Ngưỡng Youden's Index và Cost-Weighted trên ROC", 4)
    _add_figure(
        doc,
        "fig2_roc_youden_cost.png",
        "Hình 2: Phân tích đường cong ROC cùng ngưỡng Youden's Index và Cost-Weighted trên 2018-01 và 2018-12 (tái lập theo mẫu Fig. 8 của bài báo [1]).",
        width_in=6.3,
    )
    _add_body_para(
        doc,
        "Hình 2 tái lập trực tiếp cách trình bày ROC (Fig. 8) của bài báo nền [1] trên hai mốc đầu năm (2018-01) và cuối năm (2018-12). Trên 2018-12, LightGBM đạt AUC = 0.968, vượt trội Random Forest (0.934) và LogReg (0.896; cao hơn mức 0.84 của bài báo gốc trên PowerShell). Tại điểm cân bằng Youden's Index (ngưỡng τ = 0.86), mô hình đạt TP = 11.137 và FP = 645. Khi chuyển sang ngưỡng Cost-Weighted (phạt báo động giả gấp 5 lần bỏ sót, w0 = 5, w1 = 1), ngưỡng được đẩy lên τ = 0.97 giúp giảm gần một nửa số ca báo động giả xuống còn FP = 360 mà vẫn giữ được TP = 10.466. Ngược lại, ở tháng 2018-01 do ảnh hưởng drift đầu năm khiến nhiều mẫu sạch có xác suất dự báo cao, hàm chi phí đẩy ngưỡng lên sát 1.00 để bảo vệ FP = 35 (chấp nhận TP = 3.702), minh họa rõ sự đánh đổi thực tế khi chọn ngưỡng.",
    )

    _add_heading(doc, "Ma trận nhầm lẫn trên tháng cuối 2018-12", 4)
    _add_figure(
        doc,
        "fig3_confusion_matrices.png",
        "Hình 3: Ma trận nhầm lẫn tại tháng cuối 2018-12 (n = 25.000 mẫu) giữa các biến thể LightGBM và LogReg.",
        width_in=6.3,
    )
    _add_body_para(
        doc,
        "Hình 3 cho thấy chi tiết số lượng TN, FP, FN, TP trên 25.000 mẫu của tháng 2018-12. LightGBM DDM Retrain đạt sự cân bằng tốt nhất với F1 = 0.917, giảm cả số ca báo động giả xuống thấp nhất (FP = 1.231) và giữ FN = 906. Trong khi đó, LightGBM Calibrated Sigmoid đạt tỷ lệ bỏ sót thấp nhất (FNR = 0.066, FN = 838) nhưng đánh đổi tăng nhẹ FP lên 1.524, còn LogReg có tới 1.833 ca bỏ sót (FNR = 0.145) và 2.620 báo động giả.",
    )

    _add_heading(doc, "Hiệu quả hiệu chuẩn xác suất (Reliability Diagram & Brier/ECE)", 3)
    _add_figure(
        doc,
        "fig4_calibration_reliability.png",
        "Hình 4: Biểu đồ Reliability Diagram (2018-12) và so sánh sai số hiệu chuẩn Brier Score / ECE.",
        width_in=6.3,
    )
    _add_body_para(
        doc,
        "Trên Hình 4, biểu đồ bên trái cho thấy đường Reliability của LightGBM trên tháng 2018-12 hơi võng xuống dưới đường chéo lý tưởng y = x ở vùng xác suất 0.6–0.85, phản ánh hiện tượng mô hình hơi tự tin quá mức (overconfident) sau 12 tháng drift. Tuy nhiên, việc áp dụng Platt Sigmoid Calibration trên tập 2017-11..12 đã kéo giảm ECE trung bình của LightGBM từ 0.0767 xuống 0.0691 (Brier từ 0.0921 xuống 0.0894), và trên LogReg từ 0.1234 xuống 0.0994. Khi kết hợp với DDM Retrain, sai số hiệu chuẩn giảm sâu nhất còn ECE = 0.0601 và Brier = 0.0760.",
    )

    _add_heading(doc, "Phân tích nguyên nhân Drift, giải thích mô hình và lỗi theo họ", 2)
    _add_heading(doc, "Phân tích Feature Drift theo PSI và kiểm định KS", 3)
    _add_figure(
        doc,
        "fig5_feature_drift_psi.png",
        "Hình 5: Top 15 đặc trưng có PSI trung bình cao nhất và quỹ đạo PSI theo tháng trong năm 2018.",
        width_in=6.3,
    )
    _add_body_para(
        doc,
        "Để giải thích nguyên nhân gốc rễ gây ra suy giảm hiệu năng, Hình 5 trình bày chỉ số Population Stability Index (PSI) so với tập train 2017. Ngưỡng PSI > 0.25 biểu thị sự trôi dạt phân phối nghiêm trọng. Đáng chú ý nhất là feature_0626 (PSI trung bình = 0.9665, KS = 0.3867) nằm trong nhóm đặc trưng Header của PE — vốn chứa các trường thông tin biên dịch rất nhạy với thời gian. Trên biểu đồ bên phải, sở dĩ chỉ có feature_0626 tạo thành đường nối liên tục 12 tháng còn bốn đặc trưng tiếp theo (feature_0589, 0093, 0211, 0247) chỉ xuất hiện dưới dạng điểm rời ở tháng 2018-10 là vì báo cáo drift_report.csv trích xuất Top 25 đặc trưng trôi mạnh nhất của từng tháng; bốn đặc trưng này đã bất ngờ tăng vọt và lọt vào Top 25 đúng vào tháng 2018-10 — trùng khớp hoàn toàn với điểm sụt giảm hiệu năng trên Hình 1.",
    )

    _add_heading(doc, "Giải thích đóng góp đặc trưng bằng SHAP TreeExplainer", 3)
    _add_figure(
        doc,
        "fig6_shap_importance.png",
        "Hình 6: Top 15 đặc trưng đóng góp lớn nhất theo SHAP TreeExplainer giữa tập Train 2017 và tháng cuối 2018-12.",
        width_in=5.8,
    )
    _add_body_para(
        doc,
        "Theo kết quả SHAP TreeExplainer trên Hình 6, ba đặc trưng đóng góp quyết định lớn nhất vào dự báo của LightGBM là feature_0637 (nhóm Header, Mean |SHAP| = 2.1162), feature_0691 (nhóm Section, 0.8054) và feature_2364 (nhóm DataDirectories, 0.5845), với thứ hạng rất ổn định giữa năm 2017 và cuối năm 2018.",
    )

    _add_heading(doc, "Phân tích tỷ lệ bỏ sót (FNR) theo họ mã độc avclass", 3)
    _add_figure(
        doc,
        "fig7_family_fnr_error.png",
        "Hình 7: Phân tích tỷ lệ bỏ sót (FNR) theo từng họ mã độc avclass trên tháng cuối 2018-12.",
        width_in=5.8,
    )
    _add_body_para(
        doc,
        "Về phân tích lỗi theo họ avclass trên tháng 2018-12 (Hình 7), các họ phổ biến như xtrat (n = 1.835, FNR = 0.00%), zbot (n = 1.492, FNR = 3.02%), sality (n = 1.269, FNR = 3.31%) và emotet (n = 683, FNR = 4.25%) được nhận diện rất tốt; ngược lại, hai họ ursnif (n = 651, FNR = 22.89%) và ramnit (n = 1.180, FNR = 16.27%) có tỷ lệ bỏ sót cao do thường xuyên sử dụng kỹ thuật đóng gói và tiêm mã làm biến đổi đặc trưng tĩnh.",
    )

    _add_heading(doc, "Kết quả kiểm thử phần mềm và chi phí tính toán", 2)
    _add_heading(doc, "Kết quả bộ kiểm thử tự động pytest (12/12 passed)", 3)
    _add_body_para(
        doc,
        "Toàn bộ 12 kịch bản kiểm thử tự động trong thư mục src/tests/ đều vượt qua 100% (12 passed), xác nhận không xảy ra rò rỉ sha256 xuyên tập, loại bỏ chính xác mẫu chưa gán nhãn và từ chối hợp lệ mọi đầu vào sai lệch lược đồ.",
    )
    _add_heading(doc, "Đánh giá chi phí huấn luyện và độ trễ suy luận", 3)
    _add_figure(
        doc,
        "fig8_cost_latency_summary.png",
        "Hình 8: So sánh AUT(F1) kèm 95% Bootstrap CI và đánh đổi giữa thời gian huấn luyện với độ trễ suy luận.",
        width_in=6.3,
    )
    _add_body_para(
        doc,
        "Hình 8 minh họa tính khả thi khi triển khai thực tế: khoảng tin cậy 95% Bootstrap CI của LightGBM DDM Retrain ([0.9102 – 0.9130]) tách biệt rõ rệt và không chồng lấn với các mô hình còn lại. Về độ trễ suy luận, Random Forest nhanh nhất (16,75 ms / 1.000 mẫu), LightGBM đạt 40,83 ms / 1.000 mẫu (tương đương ~0,04 ms mỗi tệp PE). Một chi tiết kỹ thuật đáng chú ý là tuy LogReg huấn luyện nhanh nhất (19,0 giây) nhưng độ trễ suy luận lại cao nhất (85,85 ms / 1.000 mẫu) do Pipeline phải thực hiện phép chuẩn hóa StandardScaler trên toàn bộ 2.381 chiều dense float32 trước khi nhân trọng số, trong khi mô hình cây chỉ kiểm tra vài chục ngưỡng rẽ nhánh. So với thời gian trích xuất AST và centrality của bài báo nền (trung bình 40,26 giây cho mỗi script độc hại) [1], giải pháp trên EMBER nhanh hơn hàng trăm nghìn lần ở khâu suy luận.",
    )

    # ==================================================================
    # KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN
    # ==================================================================
    _add_heading(doc, "KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN", 1)

    _add_heading(doc, "Kết luận", 2)
    _add_body_para(
        doc,
        "Đề tài DT081 đã hoàn thành đầy đủ các mục tiêu đề ra và xây dựng thành công một khung thực nghiệm sạch, có khả năng tái lập 100% cho bài toán phân loại mã độc PE dưới tác động của Temporal Drift. Từ dữ liệu thô của EMBER 2017v2 và 2018, hệ thống đã vector hóa sang Parquet, lập manifest SHA256, làm sạch streaming để giữ lại 1.550.000 mẫu sạch đồng thời ngăn chặn rò rỉ 50.000 mẫu trùng lặp xuyên năm, và vượt qua toàn bộ 12/12 kiểm thử tự động pytest.",
    )
    _add_body_para(
        doc,
        "Kết quả thực nghiệm qua 3 seeds trên 12 tháng của năm 2018 khẳng định mô hình LightGBM kết hợp hiệu chỉnh Platt Sigmoid và cơ chế tái huấn luyện kích hoạt theo drift DDM đạt hiệu năng vượt trội (AUT-F1 = 0.9116, Mean AUC = 0.9669, TPR@1%FPR = 0.6911, ECE = 0.0601), vượt xa mô hình tuyến tính LogReg tái lập từ bài báo nền (AUT-F1 = 0.8204, TPR@1%FPR = 0.2123) trong khi chỉ kích hoạt tái huấn luyện 1–2 lần/năm với ngân sách nhãn 5%. Việc kết hợp PSI, SHAP và phân tích họ avclass đã cung cấp bức tranh giải trình đầy đủ từ nguyên nhân trôi dạt ở nhóm đặc trưng Header/Section đến điểm yếu trên hai họ ursnif và ramnit.",
    )

    _add_heading(doc, "Hạn chế", 2)
    _add_body_para(
        doc,
        "Bên cạnh các kết quả đạt được, nghiên cứu vẫn còn bốn giới hạn khách quan cần lưu ý: (1) do giới hạn phần cứng 15,73 GB RAM, thực nghiệm sử dụng lấy mẫu reservoir theo pool (100.000 mẫu train, 25.000 mẫu/tháng test) thay vì nạp đồng thời toàn bộ 1,55 triệu mẫu; (2) phạm vi thời gian hiện tại dừng ở EMBER 2017–2018, chưa hợp nhất thêm bộ BODMAS (2019–2020) để kéo dài chuỗi đánh giá 4 năm như trong [3]; (3) đề tài mới kế thừa mô hình LogReg và kỹ thuật ngưỡng Youden/Cost-Weighted từ bài báo nền [1], chưa trích xuất trực tiếp các thống kê L-moments lên phân phối byte/entropy histogram của EMBER; (4) cơ chế DDM mới được đánh giá ở ngưỡng quyết định mặc định 0.5 và chưa kiểm thử khả năng chống chịu trước các mẫu PE tấn công đối kháng (adversarial evasion).",
    )

    _add_heading(doc, "Hướng phát triển", 2)
    _add_body_para(
        doc,
        "Trong giai đoạn tiếp theo, đề tài có thể mở rộng theo ba hướng: (1) tích hợp thêm tập BODMAS (2019–2020) cùng chiến lược học chủ động (Active Learning — Uncertainty Sampling) để đánh giá chuỗi thời gian dài hạn hơn; (2) thử nghiệm trích xuất thêm các đặc trưng L-moments (λ1, λ2, τ3, τ4) từ phân phối entropy và section của tệp PE nhằm kiểm chứng giả thuyết tăng tính bền vững trước obfuscation; (3) bổ sung mô-đun phát hiện mẫu ngoài phân phối (OOD detection) nhằm cảnh báo sớm các họ mã độc hoàn toàn mới như ursnif hay ramnit.",
    )

    # ==================================================================
    # TÀI LIỆU THAM KHẢO
    # ==================================================================
    _add_heading(doc, "TÀI LIỆU THAM KHẢO", 1)
    refs = [
        '[1] A. J. Rose, C. M. S. Kabban, S. R. Graham, W. C. Henry, and C. M. Rondeau, "Malware classification through Abstract Syntax Trees and L-moments," Computers & Security, vol. 148, p. 104082, 2025. DOI: 10.1016/j.cose.2024.104082.',
        '[2] H. S. Anderson and P. Roth, "EMBER: An Open Dataset for Training Static PE Malware Machine Learning Models," arXiv:1804.04637, 2018. URL: https://github.com/elastic/ember.',
        '[3] T. V. Quynh et al., "Temporal Degradation in Machine Learning-Based Malware Detection: A Multi-Dataset, Multi-Year Empirical Study," IEEE Access, 2026. URL: https://github.com/tvquynh/ember-temporal-degradation.',
        '[4] Hà Hoàng Nam (HaHN), "Phát hiện malware dựa trên header của tập tin PE sử dụng Machine Learning (Ver 1.0)," Tài liệu nghiên cứu nội bộ.',
        '[5] F. Pendlebury, F. Pierazzi, R. Jordaney, J. Kinder, and L. Cavallaro, "TESSERACT: Eliminating Experimental Bias in Malware Classification across Space and Time," USENIX Security Symposium, pp. 729–746, 2019.',
        '[6] J. Gama, P. Medas, G. Castillo, and P. Rodrigues, "Learning with Drift Detection," Advances in Artificial Intelligence – SBIA, Springer, pp. 286–295, 2004.',
        '[7] S. M. Lundberg and S.-I. Lee, "A Unified Approach to Interpreting Model Predictions," Advances in Neural Information Processing Systems (NeurIPS), vol. 30, 2017.',
        '[8] J. Platt, "Probabilistic Outputs for Support Vector Machines and Comparisons to Regularized Likelihood Methods," Advances in Large Margin Classifiers, MIT Press, pp. 61–74, 1999.',
        '[9] W. J. Youden, "Index for rating diagnostic tests," Cancer, vol. 3, no. 1, pp. 32–35, 1950.',
        '[10] C. Elkan, "The foundations of cost-sensitive learning," International Joint Conference on Artificial Intelligence (IJCAI), pp. 973–978, 2001.',
        '[11] J. R. M. Hosking, "L-moments: Analysis and estimation of distributions using linear combinations of order statistics," Journal of the Royal Statistical Society: Series B, vol. 52, no. 1, pp. 105–124, 1990.',
    ]
    for r_txt in refs:
        p = doc.add_paragraph(style="Normal")
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.25
        p.paragraph_format.space_after = Pt(5)
        r = p.add_run(r_txt)
        r.font.name = "Times New Roman"
        r.font.size = Pt(12)

    doc.save(str(OUT_DOCX))
    print(f"Saved report -> {OUT_DOCX} ({OUT_DOCX.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_report()
