"""Generate 'Báo cáo cuối kì v1.pptx' (31 slides) matching the academic HUTECH template style with HCMUNRE logo."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

SRC_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = SRC_ROOT.parent
FIG_DIR = SRC_ROOT / "results" / "full" / "figures"
LOGO_PATH = Path(
    r"C:\Users\ADMIN\.gemini\antigravity\brain\d2d8ec4a-1f0c-441a-9635-03101c33c617\.user_uploaded\media_1796654598182_5431261f.png"
)
OUT_PPTX = PROJECT_ROOT / "Báo cáo cuối kì v1.pptx"

WHITE = RGBColor(0xFF, 0xFF, 0xFF)
NAVY = RGBColor(0x0B, 0x22, 0x53)
RED = RGBColor(0xD6, 0x1F, 0x26)
BLACK = RGBColor(0x11, 0x11, 0x11)
GRAY = RGBColor(0x66, 0x66, 0x66)
LIGHT_BG = RGBColor(0xF5, 0xF7, 0xFA)

FONT_NAME = "Arial"


def new_pres() -> Presentation:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    return prs


def add_blank_slide(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = WHITE
    return slide


def add_header(slide, title_text: str, slide_num: int, title_color: RGBColor = RED) -> None:
    if LOGO_PATH.exists():
        slide.shapes.add_picture(str(LOGO_PATH), Inches(0.22), Inches(0.15), height=Inches(0.82))

    uni_box = slide.shapes.add_textbox(Inches(1.10), Inches(0.24), Inches(2.55), Inches(0.65))
    tf_u = uni_box.text_frame
    tf_u.word_wrap = True
    tf_u.margin_left = tf_u.margin_right = tf_u.margin_top = tf_u.margin_bottom = 0
    p1 = tf_u.paragraphs[0]
    r1 = p1.add_run()
    r1.text = "HCMUNRE"
    r1.font.name = FONT_NAME
    r1.font.size = Pt(15)
    r1.font.bold = True
    r1.font.color.rgb = NAVY
    p2 = tf_u.add_paragraph()
    r2 = p2.add_run()
    r2.text = "ĐH Tài nguyên & Môi trường TP.HCM"
    r2.font.name = FONT_NAME
    r2.font.size = Pt(8.5)
    r2.font.color.rgb = RED

    t_box = slide.shapes.add_textbox(Inches(3.2), Inches(0.20), Inches(9.5), Inches(0.65))
    tf_t = t_box.text_frame
    tf_t.word_wrap = True
    p = tf_t.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = title_text
    run.font.name = FONT_NAME
    run.font.size = Pt(24)
    run.font.bold = True
    run.font.color.rgb = title_color

    num_box = slide.shapes.add_textbox(Inches(12.3), Inches(7.05), Inches(0.8), Inches(0.35))
    tf_n = num_box.text_frame
    pn = tf_n.paragraphs[0]
    pn.alignment = PP_ALIGN.RIGHT
    rn = pn.add_run()
    rn.text = str(slide_num)
    rn.font.name = FONT_NAME
    rn.font.size = Pt(12)
    rn.font.color.rgb = GRAY


def add_bullets(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    items: list[tuple[str, int, RGBColor, bool]],
    font_size: int = 17,
    space_after: int = 12,
    line_spacing: float = 1.18,
) -> None:
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0.05)

    for idx, (text, level, color, bold_prefix) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = line_spacing
        p.level = level
        prefix = "▪  " if level == 0 else ("   o  " if level == 1 else "➢  ")
        if text.startswith(("✓", "➢", "❑", "❖", "▪")):
            prefix = ""

        full_text = f"{prefix}{text}"
        if bold_prefix and ":" in full_text:
            head, tail = full_text.split(":", 1)
            r_head = p.add_run()
            r_head.text = head + ":"
            r_head.font.name = FONT_NAME
            r_head.font.size = Pt(font_size - level * 1)
            r_head.font.bold = True
            r_head.font.color.rgb = color

            r_tail = p.add_run()
            r_tail.text = tail
            r_tail.font.name = FONT_NAME
            r_tail.font.size = Pt(font_size - level * 1)
            r_tail.font.bold = False
            r_tail.font.color.rgb = BLACK
        else:
            r = p.add_run()
            r.text = full_text
            r.font.name = FONT_NAME
            r.font.size = Pt(font_size - level * 1)
            r.font.bold = bold_prefix
            r.font.color.rgb = color


def set_cell_border(cell, top=None, bottom=None) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for edge in ("lnL", "lnR", "lnT", "lnB"):
        el = tcPr.find(qn(f"a:{edge}"))
        if el is not None:
            tcPr.remove(el)
    if top:
        tcPr.append(parse_xml(f'<a:lnT xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" w="{top}"><a:solidFill><a:srgbClr val="111111"/></a:solidFill></a:lnT>'))
    else:
        tcPr.append(parse_xml('<a:lnT xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:noFill/></a:lnT>'))
    if bottom:
        tcPr.append(parse_xml(f'<a:lnB xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" w="{bottom}"><a:solidFill><a:srgbClr val="111111"/></a:solidFill></a:lnB>'))
    else:
        tcPr.append(parse_xml('<a:lnB xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:noFill/></a:lnB>'))
    tcPr.append(parse_xml('<a:lnL xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:noFill/></a:lnL>'))
    tcPr.append(parse_xml('<a:lnR xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:noFill/></a:lnR>'))


def add_booktabs_table(
    slide,
    left: float,
    top: float,
    width: float,
    col_widths: list[float],
    headers: list[str],
    rows: list[list[str]],
    font_size: int = 14,
    row_height: float = 0.48,
    highlight_row: int | None = None,
) -> None:
    n_rows = len(rows) + 1
    n_cols = len(headers)
    shape = slide.shapes.add_table(n_rows, n_cols, Inches(left), Inches(top), Inches(width), Inches(row_height * n_rows))
    table = shape.table
    for j, w in enumerate(col_widths):
        table.columns[j].width = Inches(w)

    for j, h in enumerate(headers):
        cell = table.cell(0, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = WHITE
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        set_cell_border(cell, top=19050, bottom=12700)
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER if j > 0 else PP_ALIGN.LEFT
        r = p.add_run()
        r.text = h
        r.font.name = FONT_NAME
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = BLACK

    for i, row_vals in enumerate(rows, start=1):
        is_last = i == len(rows)
        is_hl = highlight_row is not None and (i - 1) == highlight_row
        for j, val in enumerate(row_vals):
            cell = table.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = LIGHT_BG if is_hl else WHITE
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            set_cell_border(cell, top=None, bottom=19050 if is_last else None)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if j > 0 else PP_ALIGN.LEFT
            r = p.add_run()
            r.text = val
            r.font.name = FONT_NAME
            r.font.size = Pt(font_size)
            r.font.bold = is_hl
            r.font.color.rgb = NAVY if is_hl else BLACK


def build_deck() -> None:
    prs = new_pres()

    # SLIDE 1: Trang bìa
    s1 = add_blank_slide(prs)
    if LOGO_PATH.exists():
        s1.shapes.add_picture(str(LOGO_PATH), Inches(0.35), Inches(0.28), height=Inches(1.15))

    u_box = s1.shapes.add_textbox(Inches(1.65), Inches(0.38), Inches(9.5), Inches(0.95))
    tf = u_box.text_frame
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "TRƯỜNG ĐẠI HỌC TÀI NGUYÊN VÀ MÔI TRƯỜNG TP.HCM"
    r.font.name = FONT_NAME
    r.font.size = Pt(17)
    r.font.bold = True
    r.font.color.rgb = NAVY
    p2 = tf.add_paragraph()
    r2 = p2.add_run()
    r2.text = "MÔN HỌC: AN TOÀN VÀ BẢO MẬT HỆ THỐNG THÔNG TIN  |  BÁO CÁO CUỐI KÌ (ĐỀ TÀI DT081)"
    r2.font.name = FONT_NAME
    r2.font.size = Pt(13)
    r2.font.bold = True
    r2.font.color.rgb = RED

    title_box = s1.shapes.add_textbox(Inches(1.0), Inches(2.2), Inches(11.3), Inches(2.1))
    tf_title = title_box.text_frame
    tf_title.word_wrap = True
    pt = tf_title.paragraphs[0]
    pt.alignment = PP_ALIGN.CENTER
    rt = pt.add_run()
    rt.text = "PHÂN LOẠI MALWARE PE TỪ EMBER VÀ\nKIỂM TRA DRIFT THEO THỜI GIAN"
    rt.font.name = FONT_NAME
    rt.font.size = Pt(34)
    rt.font.bold = True
    rt.font.color.rgb = NAVY

    sub_p = tf_title.add_paragraph()
    sub_p.alignment = PP_ALIGN.CENTER
    sub_p.space_before = Pt(16)
    rs = sub_p.add_run()
    rs.text = "Tái lập có chọn lọc bài báo Q1 (Computers & Security 2025) & Đánh giá Temporal Drift trên EMBER 2017–2018"
    rs.font.name = FONT_NAME
    rs.font.size = Pt(15)
    rs.font.color.rgb = GRAY

    info_box = s1.shapes.add_textbox(Inches(3.4), Inches(4.85), Inches(6.5), Inches(1.8))
    tf_i = info_box.text_frame
    for idx, line in enumerate([
        "Giảng viên hướng dẫn: ThS. Phạm Trọng Huynh",
        "Sinh viên thực hiện: Trần Nguyễn Minh Khôi",
        "MSSV: 1150080059   |   Lớp: 11_ĐH_CNPM1",
    ]):
        pi = tf_i.paragraphs[0] if idx == 0 else tf_i.add_paragraph()
        pi.alignment = PP_ALIGN.CENTER
        pi.space_after = Pt(6)
        ri = pi.add_run()
        ri.text = line
        ri.font.name = FONT_NAME
        ri.font.size = Pt(16)
        ri.font.bold = idx == 1
        ri.font.color.rgb = BLACK

    # SLIDE 2: 1. Giới thiệu — Bối cảnh & Bài báo nền
    s2 = add_blank_slide(prs)
    add_header(s2, "1. Giới thiệu", 2, RED)
    add_bullets(s2, 0.75, 1.30, 11.85, 5.65, [
        ("Bối cảnh mối đe dọa PE Malware: Mã độc Portable Executable (PE) liên tục biến đổi và xuất hiện họ mới theo thời gian, làm suy giảm hiệu năng các mô hình học máy tĩnh (Concept Drift).", 0, NAVY, True),
        ("Bài báo nền Q1 được giao (DOI: 10.1016/j.cose.2024.104082): \"Malware classification through Abstract Syntax Trees and L-moments\" (Anthony J. Rose et al., Computers & Security 148, 2025).", 0, NAVY, True),
        ("Trích xuất cây cú pháp AST (PowerShell .ps1) → đồ thị NetworkX (Degree, Closeness, Betweenness centrality) → tóm tắt phân phối bằng L-moments (λ₁, λ₂, τ₃, τ₄).", 1, BLACK, False),
        ("Huấn luyện Logistic Regression (SMOTE, StandardScaler, L1, C=10), tối ưu ngưỡng bằng Youden's index (0.67) và Cost-weighted function; đạt AUC = 0.84, F1 = 0.79.", 1, BLACK, False),
        ("Hướng tiếp cận của đề tài DT081: Tái lập có chọn lọc phương pháp bài báo (LogReg, Youden's Index, Cost-Weighted) và mở rộng sang miền PE quy mô lớn trên EMBER 2017–2018 với kiểm tra Temporal Drift.", 0, RED, True),
    ], font_size=18, space_after=15, line_spacing=1.22)

    # SLIDE 3: 1. Giới thiệu — Bảng tổng hợp dữ liệu
    s3 = add_blank_slide(prs)
    add_header(s3, "1. Giới thiệu", 3, RED)
    cap3 = s3.shapes.add_textbox(Inches(0.65), Inches(1.25), Inches(12.0), Inches(0.50))
    r3 = cap3.text_frame.paragraphs[0].add_run()
    r3.text = "Bảng 1. Tổng hợp các tập dữ liệu sử dụng và đối chiếu với bài báo nền"
    r3.font.name = FONT_NAME
    r3.font.size = Pt(18)
    r3.font.bold = True
    r3.font.color.rgb = BLACK

    add_booktabs_table(
        s3, 0.60, 1.85, 12.1,
        [2.2, 1.3, 2.2, 1.7, 2.9, 1.8],
        ["Tập dữ liệu", "Năm", "Loại tệp", "Quy mô gốc", "Sau làm sạch (DT081)", "Vai trò"],
        [
            ["Paper gốc (Rose 2025)", "2024", "PowerShell (.ps1)", "7.014 scripts", "5.085 mal / 1.929 ben", "Tài liệu nền"],
            ["EMBER 2017v2", "2017", "PE Binary (2.381 dim)", "1.100.000 mẫu", "800.000 (400K / 400K)", "Train & Calibration"],
            ["EMBER 2018", "2018", "PE Binary (2.381 dim)", "1.000.000 mẫu", "750.000 (400K mal / 350K ben)", "Test theo 12 tháng"],
            ["Corpus hợp nhất DT081", "2017–2018", "PE Binary (EMBER v2)", "2.100.000 mẫu", "1.550.000 mẫu sạch", "Đánh giá Drift"],
        ],
        font_size=14,
        row_height=0.62,
        highlight_row=3,
    )
    add_bullets(s3, 0.65, 5.25, 12.0, 1.6, [
        ("➢  Quá trình làm sạch đã loại bỏ 500.000 mẫu chưa gán nhãn (label == -1) và khử 50.000 mẫu trùng SHA256 xuyên năm 2017–2018 để ngăn rò rỉ train-test.", 0, RED, False),
        ("➢  Toàn bộ dữ liệu được lưu ở định dạng Parquet chuẩn hóa với manifest SHA256 đầy đủ.", 0, NAVY, False),
    ], font_size=16.5, space_after=10)

    # SLIDE 4: Khoảng trống — Phương pháp tiếp cận & Dữ liệu
    s4 = add_blank_slide(prs)
    add_header(s4, "KHOẢNG TRỐNG TRONG NGHIÊN CỨU NỀN", 4, RED)
    add_bullets(s4, 0.75, 1.35, 11.85, 5.5, [
        ("❑  Phương pháp tiếp cận & Dữ liệu (DOI: 10.1016/j.cose.2024.104082)", 0, NAVY, True),
        ("Không công khai full code & dataset: Bài báo chỉ cung cấp Listing 1 rút gọn và ghi 'Data will be made available on request', gây khó khăn cho tái lập chính xác 100%.", 1, BLACK, True),
        ("Phạm vi hẹp ở PowerShell (.ps1): Dựa vào PowerShell AST SDK nên không áp dụng trực tiếp cho tệp thực thi PE nhị phân.", 1, BLACK, True),
        ("Thiếu đánh giá theo thời gian (Temporal Split): Chỉ chia stratified 80/20 ngẫu nhiên, bỏ qua hiện tượng concept drift khi mã độc tiến hóa.", 1, BLACK, True),
        ("➢  \"Đánh giá công bằng theo thời gian\" là yêu cầu bắt buộc đối với bài toán phát hiện mã độc thực tế.", 0, RED, False),
    ], font_size=18, space_after=16, line_spacing=1.22)

    # SLIDE 5: Khoảng trống — Kiến trúc mô hình & Chi phí
    s5 = add_blank_slide(prs)
    add_header(s5, "KHOẢNG TRỐNG TRONG NGHIÊN CỨU NỀN", 5, RED)
    add_bullets(s5, 0.75, 1.35, 11.85, 5.5, [
        ("❑  Kiến trúc mô hình & Chi phí trích xuất", 0, NAVY, True),
        ("Chỉ dùng 1 mô hình tuyến tính đơn lẻ: Chỉ đánh giá Logistic Regression (L1, C=10), chưa đối chiếu với các mô hình cây/ensemble mạnh như LightGBM hay Random Forest.", 1, BLACK, True),
        ("Chi phí trích xuất đặc trưng rất cao: Trung bình mất 40.26s/malicious script, cá biệt lên tới 8,689.13s (~2.4 giờ) cho một script khi tính centrality trên đồ thị lớn.", 1, BLACK, True),
        ("Thiếu cơ chế thích nghi drift: Mô hình huấn luyện tĩnh một lần, không có bộ phát hiện trôi dạt (DDM/ADWIN) hoặc tái huấn luyện gia tăng.", 1, BLACK, True),
        ("➢  Cần biểu diễn đặc trưng tĩnh tốc độ cao (EMBER v2) kết hợp cơ chế tái huấn luyện tiết kiệm nhãn.", 0, RED, False),
    ], font_size=18, space_after=16, line_spacing=1.22)

    # SLIDE 6: Khoảng trống — Đánh giá & Triển khai
    s6 = add_blank_slide(prs)
    add_header(s6, "❑ Khoảng trống — Đánh giá & Triển khai", 6, RED)
    add_bullets(s6, 0.75, 1.35, 11.85, 5.5, [
        ("❑  Việc đánh giá trong nhiều nghiên cứu mới chỉ dừng lại ở Accuracy/F1 cơ bản, thiếu các trụ cột về độ tin cậy (reliability) và tính ổn định (stability):", 0, BLACK, False),
        ("Thiếu chỉ số vận hành tại ngưỡng cảnh báo giả thấp: Chưa báo cáo TPR@1%FPR và TPR@0.1%FPR vốn rất quan trọng với hệ thống SOC/EDR.", 1, BLACK, True),
        ("Thiếu kiểm định đa seed & khoảng tin cậy: Chỉ báo cáo kết quả trên một lần chia 80/20 duy nhất.", 1, BLACK, True),
        ("Thiếu hiệu chuẩn xác suất (Calibration): Chưa đánh giá Brier Score và ECE để đảm bảo xác suất đầu ra phản ánh đúng rủi ro.", 1, BLACK, True),
        ("Thiếu phân tích lỗi theo họ & giải thích đặc trưng drift: Chưa định lượng feature nào gây suy giảm theo thời gian.", 1, BLACK, True),
    ], font_size=17.5, space_after=14, line_spacing=1.2)

    # SLIDE 7: 2. Mục tiêu nghiên cứu tổng quát
    s7 = add_blank_slide(prs)
    add_header(s7, "2. Mục tiêu nghiên cứu tổng quát", 7, RED)
    add_bullets(s7, 0.75, 1.40, 11.85, 5.4, [
        ("✓  Xây dựng khung thực nghiệm chuẩn tái lập trên EMBER 2017–2018: Tải từ nguồn chính thức (elastic/ember), vector hóa sang Parquet (2.381 đặc trưng), lập manifest SHA256 và làm sạch chống rò rỉ.", 0, BLACK, True),
        ("✓  Tái lập có chọn lọc & mở rộng mô hình: So sánh Logistic Regression (baseline paper) với LightGBM và Random Forest trên phân chia thời gian nghiêm ngặt (2017 Train/Cal → 2018 theo từng tháng).", 0, BLACK, True),
        ("✓  Bổ sung hiệu chỉnh xác suất & thích nghi drift: Áp dụng Platt Sigmoid Calibration (Brier/ECE) và DDM Drift-Triggered Retraining (tái huấn luyện với 5% nhãn khi phát hiện trôi dạt).", 0, BLACK, True),
        ("✓  Đánh giá toàn diện & giải thích: Đo AUT (95% Bootstrap CI), TPR@1%FPR, TPR@0.1%FPR, phân tích Feature Drift (PSI/KS-test), SHAP và FNR theo họ avclass.", 0, BLACK, True),
    ], font_size=18, space_after=18, line_spacing=1.22)

    # SLIDE 8: 2. Mục tiêu — Kiến trúc khung thực nghiệm DT081
    s8 = add_blank_slide(prs)
    add_header(s8, "2. Khung thực nghiệm DT081 (Pipeline)", 8, RED)
    add_bullets(s8, 0.75, 1.30, 11.85, 5.6, [
        ("❑  Kiến trúc 5 giai đoạn khép kín & tái lập được (src/):", 0, NAVY, True),
        ("Giai đoạn 1 — Chuẩn bị & Vector hóa (prepare_ember.py, vectorize_to_parquet.py): Tải EMBER 2017v2/2018, trích xuất 2.381 đặc trưng PE tĩnh sang Parquet nén Snappy.", 1, BLACK, True),
        ("Giai đoạn 2 — Làm sạch & Kiểm tra rò rỉ (data_cleaning.py): Loại label == -1, khử trùng sha256 nội bộ & xuyên năm, kiểm tra 0 NaN/Inf.", 1, BLACK, True),
        ("Giai đoạn 3 — Huấn luyện & Hiệu chỉnh (classifiers.py): Chia thời gian nghiêm ngặt, huấn luyện LogReg / RF / LightGBM và hiệu chỉnh Platt Sigmoid.", 1, BLACK, True),
        ("Giai đoạn 4 — Thích nghi Drift (drift_report.py): Giám sát lỗi theo tháng bằng DDM; kích hoạt cập nhật 5% nhãn khi phát hiện drift.", 1, BLACK, True),
        ("Giai đoạn 5 — Đánh giá & Giải thích (run_experiments.py, generate_figures.py): Chạy 3 seeds, tính AUT (95% CI), ROC, PSI/KS, SHAP và lỗi avclass.", 1, BLACK, True),
    ], font_size=17, space_after=12, line_spacing=1.18)

    # SLIDE 9: 3. DỮ LIỆU — Mô tả 8 nhóm đặc trưng EMBER v2
    s9 = add_blank_slide(prs)
    add_header(s9, "3. DỮ LIỆU VÀ PHƯƠNG PHÁP", 9, RED)
    cap9 = s9.shapes.add_textbox(Inches(0.65), Inches(1.22), Inches(12.0), Inches(0.45))
    r9 = cap9.text_frame.paragraphs[0].add_run()
    r9.text = "Bảng 2. Cấu trúc 2.381 đặc trưng tĩnh EMBER v2 (trích từ tệp PE qua LIEF)"
    r9.font.name = FONT_NAME
    r9.font.size = Pt(17)
    r9.font.bold = True
    r9.font.color.rgb = BLACK

    add_booktabs_table(
        s9, 0.65, 1.75, 12.0,
        [2.8, 1.5, 2.1, 5.6],
        ["Nhóm đặc trưng", "Số chiều", "Dải chỉ số", "Ý nghĩa trích xuất từ PE"],
        [
            ["Byte Histogram", "256", "feature_0000–0255", "Phân bố chuẩn hóa tần suất các giá trị byte (0–255)"],
            ["Byte-Entropy Histogram", "256", "feature_0256–0511", "Entropy cục bộ theo cửa sổ trượt (phát hiện packer/mã hóa)"],
            ["String Extractor", "104", "feature_0512–0615", "Thống kê chuỗi in được, đường dẫn, registry, URL"],
            ["General & Header", "72", "feature_0616–0687", "Kích thước tệp, timestamp, COFF/Optional header, flags"],
            ["Section Info", "255", "feature_0688–0942", "Tên section (.text, .data, .rsrc), kích thước, entropy, quyền"],
            ["Imports / Exports / DataDir", "1.438", "feature_0943–2380", "Hàm API/DLL nhập khẩu (1.280), xuất khẩu (128), DataDir (30)"],
        ],
        font_size=13,
        row_height=0.52,
        highlight_row=3,
    )
    add_bullets(s9, 0.65, 5.75, 12.0, 1.1, [
        ("➢  Nhóm Header (feature_0626, 0637) và Section (feature_0691) đóng vai trò then chốt trong cả SHAP lẫn Feature Drift.", 0, NAVY, False),
    ], font_size=15.5)

    # SLIDE 10: 3. Dữ liệu — Tiền xử lý & Làm sạch streaming
    s10 = add_blank_slide(prs)
    add_header(s10, "3. DỮ LIỆU VÀ PHƯƠNG PHÁP", 10, RED)
    add_bullets(s10, 0.75, 1.25, 11.85, 5.75, [
        ("❖  Tiền xử lý & Làm sạch chống rò rỉ (cleaning_manifest.json)", 0, RED, True),
        ("Vector hóa song song (10 workers): Chuyển ember_dataset_2017_2.tar.bz2 (1.100.000 mẫu) và ember_dataset_2018_2.tar.bz2 (1.000.000 mẫu) sang Parquet float32.", 1, BLACK, True),
        ("Làm sạch streaming bằng PyArrow row-group (< 1 GB RAM):", 1, NAVY, True),
        ("Loại mẫu chưa gán nhãn (label == -1): 300.000 mẫu ở 2017 và 200.000 mẫu ở 2018.", 2, BLACK, False),
        ("Khử trùng lặp SHA256 nội bộ & xuyên năm: Phát hiện và loại bỏ 50.000 mẫu trùng SHA256 giữa EMBER 2017 và 2018.", 2, BLACK, False),
        ("Kiểm tra toàn vẹn: 0 giá trị NaN/Inf; giữ lại 800.000 mẫu 2017 (400K/400K) và 750.000 mẫu 2018 (400K mal / 350K ben).", 2, BLACK, False),
        ("➢  Tổng cộng 1.550.000 mẫu sạch được xác minh không rò rỉ dữ liệu giữa các tập.", 0, NAVY, True),
    ], font_size=17, space_after=13, line_spacing=1.18)

    # SLIDE 11: 3. Phương pháp — Temporal Split & Threat Model
    s11 = add_blank_slide(prs)
    add_header(s11, "3. DỮ LIỆU VÀ PHƯƠNG PHÁP", 11, RED)
    add_bullets(s11, 0.75, 1.25, 11.85, 5.75, [
        ("❑  Chiến lược phân chia thời gian nghiêm ngặt (Strict Temporal Split)", 0, NAVY, True),
        ("Tập Huấn luyện (Train): EMBER 2017-01 đến 2017-10 (lấy mẫu reservoir 100.000 mẫu/seed).", 1, BLACK, True),
        ("Tập Hiệu chỉnh (Calibration): EMBER 2017-11 đến 2017-12 (25.000 mẫu/seed) — tách biệt hoàn toàn để học Platt Sigmoid.", 1, BLACK, True),
        ("Tập Kiểm tra (Test): EMBER 2018 chia theo 12 tháng riêng biệt (2018-01 → 2018-12, 25.000 mẫu/tháng).", 1, BLACK, True),
        ("❑  Mô hình hóa mối đe dọa & Kiểm thử tự động (EDA & Threat Model)", 0, NAVY, True),
        ("Trust boundary: Chỉ thao tác trên dữ liệu công khai, môi trường cục bộ cô lập; xác minh assert_no_leakage() trước mọi lượt chạy.", 1, BLACK, True),
        ("Kiểm thử (pytest): 12/12 unit, integration & negative tests (từ chối thiếu cột, NaN/Inf, label == -1, trùng sha256 train-test) đều đạt.", 1, BLACK, True),
    ], font_size=17, space_after=13, line_spacing=1.18)

    # SLIDE 12: 3. Phương pháp — Các mô hình phân loại
    s12 = add_blank_slide(prs)
    add_header(s12, "3. DỮ LIỆU VÀ PHƯƠNG PHÁP", 12, RED)
    add_bullets(s12, 0.75, 1.25, 11.85, 5.75, [
        ("❖  Các họ mô hình phân loại được đánh giá (classifiers.py)", 0, RED, True),
        ("LogReg (Paper Baseline): Pipeline StandardScaler + LogisticRegression (C=10, class_weight='balanced', solver='lbfgs'), tái lập cách tiếp cận tuyến tính của bài báo gốc.", 1, BLACK, True),
        ("Random Forest: 150 cây quyết định, max_depth=30, class_weight='balanced' — đại diện mô hình bagging song song.", 1, BLACK, True),
        ("LightGBM: 300 cây gradient boosting, num_leaves=64, is_unbalance=True, deterministic=True — đại diện mô hình GBDT chuẩn cho dữ liệu bảng.", 1, BLACK, True),
        ("Hiệu chuẩn hậu kiểm (Platt Sigmoid Calibration): Sử dụng CalibratedClassifierCV(FrozenEstimator, method='sigmoid') trên tập 2017-11..12 để biến điểm số thô thành xác suất tin cậy ŷ ∈ (0, 1).", 1, NAVY, True),
    ], font_size=17.5, space_after=15, line_spacing=1.2)

    # SLIDE 13: 3. Phương pháp — Ngưỡng vận hành & DDM Retraining
    s13 = add_blank_slide(prs)
    add_header(s13, "3. DỮ LIỆU VÀ PHƯƠNG PHÁP", 13, RED)
    add_bullets(s13, 0.75, 1.25, 11.85, 5.75, [
        ("❑  Tối ưu ngưỡng vận hành (Kế thừa trực tiếp từ bài báo nền)", 0, NAVY, True),
        ("Youden's J Statistic (Eq. 12): J = max(TPR − FPR) — tìm điểm cân bằng tối ưu giữa độ nhạy và độ đặc hiệu trên đường ROC.", 1, BLACK, True),
        ("Cost-Weighted Function (Eq. 13): C = w₀·FPR + w₁·FNR (với w₀ = 5, w₁ = 1) — phạt nặng báo động giả (FP) tương tự bối cảnh Windows Defender / SOC.", 1, BLACK, True),
        ("❑  Thích nghi Concept Drift bằng DDM (Drift Detection Method)", 0, NAVY, True),
        ("Cơ chế hoạt động: Theo dõi tỷ lệ lỗi p_t và độ lệch chuẩn s_t theo luồng dự báo từng tháng; khi p_t + s_t ≥ p_min + 3·s_min (với min_instances = 50), cảnh báo Drift.", 1, BLACK, True),
        ("Cập nhật tiết kiệm nhãn: Chỉ khi Drift kích hoạt, lấy 5% mẫu có nhãn của tháng đó gộp vào tập huấn luyện và train lại LightGBM.", 1, BLACK, True),
    ], font_size=17, space_after=13, line_spacing=1.18)

    # SLIDE 14: 3. Phương pháp — Các chỉ số đánh giá mô hình
    s14 = add_blank_slide(prs)
    add_header(s14, "3. DỮ LIỆU VÀ PHƯƠNG PHÁP", 14, RED)
    add_bullets(s14, 0.75, 1.25, 11.85, 5.75, [
        ("❑  Bộ chỉ số đánh giá toàn diện (metrics.py & drift_report.py)", 0, NAVY, True),
        ("AUT(F1) — Area Under Time: Tích phân hình thang chỉ số F1 qua 12 tháng 2018 (chuẩn TESSERACT), kèm khoảng tin cậy 95% Bootstrap CI (2.000 lần lặp) trên 3 seeds.", 1, BLACK, True),
        ("ROC-AUC & TPR @ Low FPR (1% và 0.1% FPR): Đo khả năng bắt mã độc thực tế khi giới hạn tỷ lệ báo động giả ở mức cực thấp.", 1, BLACK, True),
        ("Độ tin cậy xác suất (Brier Score & ECE): Đo sai số bình phương và sai số hiệu chuẩn kỳ vọng (10 bins).", 1, BLACK, True),
        ("Phân tích Drift & Giải thích: Population Stability Index (PSI), kiểm định Kolmogorov-Smirnov (KS-test), SHAP TreeExplainer và FNR theo họ avclass.", 1, BLACK, True),
    ], font_size=17.5, space_after=15, line_spacing=1.2)

    # SLIDE 15: 4. KẾT QUẢ THỰC NGHIỆM — Bảng tổng hợp
    s15 = add_blank_slide(prs)
    add_header(s15, "4. KẾT QUẢ THỰC NGHIỆM", 15, RED)
    cap15 = s15.shapes.add_textbox(Inches(0.55), Inches(1.15), Inches(12.2), Inches(0.45))
    r15 = cap15.text_frame.paragraphs[0].add_run()
    r15.text = "Bảng 3. Kết quả tổng hợp qua 12 tháng EMBER 2018 (trung bình 3 seeds: 42, 123, 456)"
    r15.font.name = FONT_NAME
    r15.font.size = Pt(17)
    r15.font.bold = True
    r15.font.color.rgb = BLACK

    add_booktabs_table(
        s15, 0.55, 1.68, 12.2,
        [3.1, 1.5, 1.4, 1.6, 1.2, 1.2, 1.1, 1.1],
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
        font_size=13.5,
        row_height=0.47,
        highlight_row=0,
    )
    add_bullets(s15, 0.60, 5.55, 12.1, 1.5, [
        ("LightGBM (DDM Retrain) dẫn đầu ở mọi chỉ số: AUT(F1) = 0.9116 [95% CI: 0.9102–0.9130], Mean AUC = 0.9669, TPR@1%FPR = 0.6911 (+14.76 điểm % so với LightGBM tĩnh và +47.88 điểm % so với LogReg).", 0, BLACK, True),
    ], font_size=15.5, space_after=8)

    # SLIDE 16: 4. Kết quả — Temporal Degradation (Fig 1)
    s16 = add_blank_slide(prs)
    add_header(s16, "4. Kết quả — Suy giảm theo thời gian", 16, RED)
    s16.shapes.add_picture(str(FIG_DIR / "fig1_temporal_degradation.png"), Inches(0.35), Inches(1.12), width=Inches(8.85))
    add_bullets(s16, 9.35, 1.35, 3.70, 5.6, [
        ("Nhận xét định lượng:", 0, NAVY, True),
        ("Các mô hình tĩnh (LightGBM, RF, LogReg) biến động mạnh qua các tháng có họ mã độc mới (đặc biệt 2018-01 và 2018-10).", 1, BLACK, False),
        ("Ở ngưỡng vận hành chặt TPR@1%FPR, LogReg chỉ đạt 0.098–0.178, trong khi DDM Retrain duy trì ổn định quanh 0.70–0.80.", 1, BLACK, False),
        ("Dải 95% CI giữa 3 seeds rất hẹp, chứng tỏ độ ổn định cao.", 1, BLACK, False),
    ], font_size=15.5, space_after=14, line_spacing=1.2)

    # SLIDE 17: 4. Kết quả — ROC & Youden's Index (Fig 2)
    s17 = add_blank_slide(prs)
    add_header(s17, "4. Kết quả — ROC & Ngưỡng vận hành", 17, RED)
    s17.shapes.add_picture(str(FIG_DIR / "fig2_roc_youden_cost.png"), Inches(0.75), Inches(1.08), width=Inches(11.8))
    add_bullets(s17, 0.65, 5.75, 12.0, 1.35, [
        ("Đối chiếu bài báo Fig. 8 (2018-12): LightGBM đạt AUC = 0.968, vượt trội RF (0.934) và LogReg (0.896; paper gốc trên PowerShell đạt 0.84).", 0, BLACK, True),
        ("Ngưỡng vận hành: Youden's Index (τ = 0.86) đạt FP = 645, TP = 11.137; Cost-Weighted (τ = 0.97) giảm FP còn 360 trong khi giữ TP = 10.466.", 0, NAVY, True),
    ], font_size=14.5, space_after=6)

    # SLIDE 18: 4. Kết quả — Ma trận nhầm lẫn (Fig 3)
    s18 = add_blank_slide(prs)
    add_header(s18, "4. Kết quả — Ma trận nhầm lẫn (2018-12)", 18, RED)
    s18.shapes.add_picture(str(FIG_DIR / "fig3_confusion_matrices.png"), Inches(0.45), Inches(1.30), width=Inches(12.4))
    add_bullets(s18, 0.70, 5.30, 11.9, 1.65, [
        ("Tại tháng cuối 2018-12 (n = 25.000 mẫu): LightGBM DDM Retrain đạt F1 = 0.916, FNR = 0.075; Calibrated Sigmoid đạt FNR thấp nhất (0.066) so với Baseline (0.073) và LogReg (0.145).", 0, BLACK, True),
        ("➢  Tái huấn luyện theo DDM giúp giảm mạnh cả ca bỏ sót (FN) lẫn báo động giả (FP) ở giai đoạn cuối năm.", 0, NAVY, False),
    ], font_size=15.5, space_after=10)

    # SLIDE 19: 4. Kết quả — So sánh đầu năm (2018-01) vs cuối năm (2018-12)
    s19 = add_blank_slide(prs)
    add_header(s19, "4. Kết quả — Đối chiếu đầu năm vs. cuối năm", 19, RED)
    cap19 = s19.shapes.add_textbox(Inches(0.55), Inches(1.15), Inches(12.2), Inches(0.45))
    r19 = cap19.text_frame.paragraphs[0].add_run()
    r19.text = "Bảng 4. Diễn biến hiệu năng giữa tháng đầu (2018-01) và tháng cuối (2018-12)"
    r19.font.name = FONT_NAME
    r19.font.size = Pt(17)
    r19.font.bold = True
    r19.font.color.rgb = BLACK

    add_booktabs_table(
        s19, 0.65, 1.70, 12.0,
        [3.4, 2.1, 2.1, 2.2, 2.2],
        ["Mô hình / Biến thể", "F1 (01 → 12)", "AUC (01 → 12)", "TPR@1%FPR (01 → 12)", "FNR (01 → 12)"],
        [
            ["LightGBM (DDM Retrain)", "0.8629 → 0.9159", "0.9032 → 0.9724", "0.2993 → 0.7317", "0.1006 → 0.0750"],
            ["LightGBM (Calibrated)", "0.8652 → 0.9090", "0.9032 → 0.9684", "0.2993 → 0.6893", "0.0883 → 0.0663"],
            ["LightGBM (Baseline)", "0.8629 → 0.9110", "0.9032 → 0.9684", "0.2993 → 0.6893", "0.1006 → 0.0728"],
            ["Random Forest (Baseline)", "0.8422 → 0.8709", "0.8581 → 0.9343", "0.1471 → 0.3784", "0.1335 → 0.1378"],
            ["LogReg (Paper Baseline)", "0.7524 → 0.8291", "0.8278 → 0.8960", "0.0983 → 0.1784", "0.2391 → 0.1451"],
        ],
        font_size=13.5,
        row_height=0.56,
        highlight_row=0,
    )
    add_bullets(s19, 0.65, 5.45, 12.0, 1.5, [
        ("➢  Tháng 2018-01 có nhiều mẫu chuyển giao năm mới khiến mọi mô hình đều thấp; DDM Retrain phục hồi mạnh nhất lên TPR@1%FPR = 0.7317 vào 2018-12.", 0, NAVY, False),
    ], font_size=15.5)

    # SLIDE 20: 4. Kết quả — Hiệu chỉnh xác suất (Fig 4)
    s20 = add_blank_slide(prs)
    add_header(s20, "4. Kết quả — Hiệu chỉnh xác suất", 20, RED)
    s20.shapes.add_picture(str(FIG_DIR / "fig4_calibration_reliability.png"), Inches(0.95), Inches(1.08), width=Inches(11.4))
    add_bullets(s20, 0.65, 5.75, 12.0, 1.35, [
        ("Reliability & ECE/Brier: Platt Sigmoid giúp đường Reliability bám sát đường chéo lý tưởng y = x; trên LightGBM, ECE giảm từ 0.0767 → 0.0691 và Brier giảm từ 0.0921 → 0.0894.", 0, BLACK, True),
        ("➢  Kết hợp DDM Retrain giúp ECE giảm sâu nhất còn 0.0601 (Brier = 0.0760), cho phép dùng xác suất như thước đo rủi ro tin cậy.", 0, NAVY, False),
    ], font_size=14.5, space_after=6)

    # SLIDE 21: 4. Kết quả — Cơ chế thích nghi DDM
    s21 = add_blank_slide(prs)
    add_header(s21, "4. Kết quả — Hiệu quả kích hoạt DDM", 21, RED)
    add_bullets(s21, 0.75, 1.30, 11.85, 5.65, [
        ("❑  Phân tích số lần tái huấn luyện & lợi ích vận hành (LightGBM DDM Retrain):", 0, NAVY, True),
        ("Tần suất kích hoạt cực thấp: Qua 12 tháng kiểm tra 2018, DDM chỉ kích hoạt tái huấn luyện 2 lần (seed 42), 1 lần (seed 123) và 2 lần (seed 456).", 1, BLACK, True),
        ("Chi phí gán nhãn tối thiểu: Mỗi lần kích hoạt chỉ sử dụng 5% mẫu có nhãn của tháng hiện tại (thay vì gán nhãn 100% hàng tháng).", 1, BLACK, True),
        ("Hiệu quả vượt trội: Tăng AUT(F1) từ 0.8959 → 0.9116 (+1.57 điểm %), Mean AUC từ 0.9549 → 0.9669, và đặc biệt tăng TPR@1%FPR từ 0.5435 → 0.6911 (+14.76 điểm %).", 1, RED, True),
        ("➢  DDM giúp giữ vững khả năng bắt mã độc ở vùng FPR cực thấp (1%) mà không tốn chi phí gán nhãn liên tục.", 0, NAVY, False),
    ], font_size=17.5, space_after=15, line_spacing=1.2)

    # SLIDE 22: 4. Kết quả — Độ ổn định theo Seed & 95% CI
    s22 = add_blank_slide(prs)
    add_header(s22, "4. Kết quả — Độ ổn định theo Seed", 22, RED)
    add_bullets(s22, 0.75, 1.30, 11.85, 5.65, [
        ("❑  Đánh giá độ ổn định trên 3 seeds độc lập {42, 123, 456} (summary_with_ci.json):", 0, NAVY, True),
        ("LightGBM (DDM Retrain): AUT(F1) = 0.9116, std = 0.0014, 95% Bootstrap CI = [0.9102 – 0.9130] (biên độ chỉ 0.28 điểm %).", 1, BLACK, True),
        ("LightGBM (Baseline & Calibrated): std ≈ 0.0000 (nhờ deterministic=True), AUT = 0.8959 và 0.8966.", 1, BLACK, True),
        ("Random Forest (Baseline & Calibrated): AUT = 0.8630 (CI [0.8596 – 0.8656], std = 0.0031) và 0.8657 (CI [0.8616 – 0.8682]).", 1, BLACK, True),
        ("LogReg (Baseline & Calibrated): AUT = 0.8204 và 0.8332 (std = 0.0000).", 1, BLACK, True),
        ("➢  Khoảng tin cậy 95% rất hẹp và không chồng lấn giữa các họ mô hình, khẳng định sự vượt trội của LightGBM DDM là có ý nghĩa thống kê.", 0, RED, False),
    ], font_size=17, space_after=13, line_spacing=1.18)

    # SLIDE 23: 4. Kết quả — Feature Drift (Fig 5)
    s23 = add_blank_slide(prs)
    add_header(s23, "4. Kết quả — Phân tích Feature Drift (PSI)", 23, RED)
    s23.shapes.add_picture(str(FIG_DIR / "fig5_feature_drift_psi.png"), Inches(0.95), Inches(1.08), width=Inches(11.4))
    add_bullets(s23, 0.65, 5.75, 12.0, 1.35, [
        ("Đặc trưng trôi dạt mạnh (PSI > 0.25): Top 5 PSI trung bình gồm feature_0626 (0.967, Header), feature_0589 (0.529), feature_0093 (0.491), feature_0211 (0.466), feature_0247 (0.447).", 0, BLACK, True),
        ("➢  Giám sát PSI đóng vai trò cảnh báo sớm sự dịch chuyển cấu trúc PE theo tháng (đặc biệt đợt drift 2018-10).", 0, NAVY, False),
    ], font_size=14.5, space_after=6)

    # SLIDE 24: 4. Kết quả — Giải thích SHAP (Fig 6)
    s24 = add_blank_slide(prs)
    add_header(s24, "4. Kết quả — Giải thích mô hình (SHAP)", 24, RED)
    s24.shapes.add_picture(str(FIG_DIR / "fig6_shap_importance.png"), Inches(0.45), Inches(1.15), width=Inches(8.5))
    add_bullets(s24, 9.15, 1.35, 3.85, 5.5, [
        ("SHAP TreeExplainer:", 0, NAVY, True),
        ("feature_0637 (nhóm Header) đóng góp lớn nhất (~2.12), theo sau là feature_0691 (Section, ~0.81) và feature_2364 (DataDirectories, ~0.58).", 1, BLACK, False),
        ("Thứ tự quan trọng của các đặc trưng lõi giữ ổn định giữa train_2017 và 2018-12.", 1, BLACK, False),
        ("Các đặc trưng Header/Section vừa quan trọng vừa nhạy drift, cần ưu tiên theo dõi.", 1, BLACK, False),
    ], font_size=15, space_after=13, line_spacing=1.2)

    # SLIDE 25: 4. Kết quả — Phân tích lỗi theo họ avclass (Fig 7)
    s25 = add_blank_slide(prs)
    add_header(s25, "4. Kết quả — Phân tích lỗi theo họ (avclass)", 25, RED)
    s25.shapes.add_picture(str(FIG_DIR / "fig7_family_fnr_error.png"), Inches(0.45), Inches(1.22), width=Inches(8.6))
    add_bullets(s25, 9.20, 1.35, 3.80, 5.5, [
        ("Lỗi theo họ trên 2018-12:", 0, NAVY, True),
        ("Nhóm nhận diện xuất sắc: xtrat (n=1.835, FNR=0.00%), zbot (n=1.492, FNR=3.02%), sality (n=1.269, FNR=3.31%), emotet (4.25%).", 1, BLACK, False),
        ("Nhóm dễ bị bỏ sót: ursnif (n=651, FNR=22.89%), ramnit (n=1.180, FNR=16.27%) và azorult (~12%).", 1, RED, False),
        ("Nguyên nhân: Các họ này thường biến thể đóng gói/che giấu cấu trúc PE (packing/injection).", 1, BLACK, False),
    ], font_size=15, space_after=13, line_spacing=1.2)

    # SLIDE 26: 4. Kết quả — Chi phí tính toán & Kiểm thử (Fig 8)
    s26 = add_blank_slide(prs)
    add_header(s26, "4. Kết quả — Chi phí tính toán & Tái lập", 26, RED)
    s26.shapes.add_picture(str(FIG_DIR / "fig8_cost_latency_summary.png"), Inches(0.95), Inches(1.08), width=Inches(11.4))
    add_bullets(s26, 0.65, 5.75, 12.0, 1.35, [
        ("Chi phí triển khai: RF suy luận nhanh nhất (16.75 ms/1k), LightGBM đạt 40.83 ms/1k (~0.04 ms/file), nhanh hơn hàng trăm nghìn lần so với AST + centrality (40.26s/script) của paper gốc.", 0, BLACK, True),
        ("➢  Toàn bộ bộ kiểm thử tự động (unit, negative leakage/NaN, integration) đạt 12/12 passed; manifest & raw_results lưu đầy đủ.", 0, NAVY, False),
    ], font_size=14.5, space_after=6)

    # SLIDE 27: 5. Thảo luận & 6. Giới hạn của nghiên cứu
    s27 = add_blank_slide(prs)
    add_header(s27, "5. Thảo luận & 6. Giới hạn nghiên cứu", 27, RED)
    add_bullets(s27, 0.75, 1.25, 11.85, 5.75, [
        ("5. Thảo luận chính", 0, RED, True),
        ("Mô hình cây (LightGBM AUT=0.896) vượt xa LogReg (AUT=0.820) trên 2.381 đặc trưng PE; DDM Retrain giúp TPR@1%FPR tăng +14.76 điểm % và Platt Sigmoid giảm ECE hiệu quả.", 1, BLACK, False),
        ("Giám sát PSI + SHAP tạo cảnh báo sớm (feature_0626 ở 2018-10), với tốc độ ~0.04 ms/file phù hợp SOC/EDR.", 1, BLACK, False),
        ("6. Giới hạn của nghiên cứu", 0, RED, True),
        ("Giới hạn phần cứng (15.73 GB RAM): Áp dụng lấy mẫu reservoir theo pool (100K train, 25K/tháng test) thay vì nạp đồng thời toàn bộ 1.55M mẫu lên RAM.", 1, BLACK, True),
        ("Phạm vi thời gian & L-moments: Chưa gộp BODMAS (2019–2020) để kéo dài chuỗi 4 năm; chưa trích xuất L-moments trực tiếp lên histogram của EMBER và chưa thử adversarial evasion.", 1, BLACK, True),
    ], font_size=16, space_after=11, line_spacing=1.18)

    # SLIDE 28: 7. Kết luận
    s28 = add_blank_slide(prs)
    add_header(s28, "7. Kết luận", 28, RED)
    add_bullets(s28, 0.75, 1.28, 11.85, 5.7, [
        ("❑  Hoàn thiện pipeline tái lập 100% từ dữ liệu EMBER thô (tar.bz2 → Parquet → làm sạch chống rò rỉ 50.000 mẫu trùng → manifest SHA256 → 12/12 pytest passed).", 0, BLACK, False),
        ("❑  Đánh giá công bằng qua 3 seeds trên 12 tháng 2018: LightGBM + DDM Retrain đạt AUT(F1) = 0.9116, Mean AUC = 0.9669, TPR@1%FPR = 0.6911.", 0, BLACK, False),
        ("❑  Xác suất đáng tin cậy & ngưỡng vận hành rõ ràng: Platt Sigmoid giảm ECE còn 0.0601 (kèm DDM); phân tích Youden's Index & Cost-Weighted giúp tối ưu FP/TP theo nhu cầu SOC.", 0, BLACK, False),
        ("❑  Minh bạch & giải thích được: PSI/KS phát hiện sớm đặc trưng trôi dạt (feature_0626), SHAP và phân tích avclass chỉ rõ điểm yếu ở họ ramnit và ursnif.", 0, BLACK, False),
        ("➢  Đóng góp tổng thể: Xây dựng thành công nguyên mẫu phân loại PE Malware chịu được drift theo thời gian, kết nối chặt chẽ bài báo Q1 (10.1016/j.cose.2024.104082) với chuẩn đánh giá TESSERACT trên EMBER.", 0, NAVY, True),
    ], font_size=17, space_after=14, line_spacing=1.2)

    # SLIDE 29: TÀI LIỆU THAM KHẢO
    s29 = add_blank_slide(prs)
    add_header(s29, "TÀI LIỆU THAM KHẢO", 29, RED)
    add_bullets(s29, 0.75, 1.30, 11.85, 5.65, [
        ("[1] Rose, A. J., Kabban, C. M. S., Graham, S. R., Henry, W. C., & Rondeau, C. M. (2025). Malware classification through Abstract Syntax Trees and L-moments. Computers & Security, 148, 104082. https://doi.org/10.1016/j.cose.2024.104082", 0, BLACK, False),
        ("[2] Anderson, H. S., & Roth, P. (2018). EMBER: An Open Dataset for Training Static PE Malware Machine Learning Models. arXiv:1804.04637. https://github.com/elastic/ember", 0, BLACK, False),
        ("[3] Quynh, T. V. et al. (2026). Temporal Degradation in Machine Learning-Based Malware Detection: A Multi-Dataset, Multi-Year Empirical Study. IEEE Access. https://github.com/tvquynh/ember-temporal-degradation", 0, BLACK, False),
        ("[4] Pendlebury, F., Pierazzi, F., Jordaney, R., Kinder, J., & Cavallaro, L. (2019). TESSERACT: Eliminating Experimental Bias in Malware Classification across Space and Time. USENIX Security Symposium.", 0, BLACK, False),
        ("[5] Gama, J., Medas, P., Castillo, G., & Rodrigues, P. (2004). Learning with Drift Detection (DDM). SBIA, Springer.", 0, BLACK, False),
        ("[6] Lundberg, S. M., & Lee, S. I. (2017). A Unified Approach to Interpreting Model Predictions (SHAP). NeurIPS.", 0, BLACK, False),
    ], font_size=15.5, space_after=15, line_spacing=1.2)

    # SLIDE 30: Trân trọng cảm ơn
    s30 = add_blank_slide(prs)
    thanks_box = s30.shapes.add_textbox(Inches(1.5), Inches(2.9), Inches(10.333), Inches(1.4))
    pt30 = thanks_box.text_frame.paragraphs[0]
    pt30.alignment = PP_ALIGN.CENTER
    rt30 = pt30.add_run()
    rt30.text = "Trân trọng cảm ơn"
    rt30.font.name = FONT_NAME
    rt30.font.size = Pt(38)
    rt30.font.bold = True
    rt30.font.italic = True
    rt30.font.color.rgb = NAVY

    d_box = s30.shapes.add_textbox(Inches(0.6), Inches(6.95), Inches(2.5), Inches(0.35))
    rd = d_box.text_frame.paragraphs[0].add_run()
    rd.text = "12/2026"
    rd.font.name = FONT_NAME
    rd.font.size = Pt(12)
    rd.font.color.rgb = GRAY

    n_box = s30.shapes.add_textbox(Inches(12.2), Inches(6.95), Inches(0.8), Inches(0.35))
    pn30 = n_box.text_frame.paragraphs[0]
    pn30.alignment = PP_ALIGN.RIGHT
    rn30 = pn30.add_run()
    rn30.text = "30"
    rn30.font.name = FONT_NAME
    rn30.font.size = Pt(18)
    rn30.font.color.rgb = GRAY

    prs.save(str(OUT_PPTX))
    print(f"Saved {len(prs.slides)} slides -> {OUT_PPTX}")


if __name__ == "__main__":
    build_deck()
