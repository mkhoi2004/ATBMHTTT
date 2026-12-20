"""Generate 'Giai_thich_chi_tiet_tung_slide_DT081.pdf' via HTML + headless Edge."""

from __future__ import annotations

import subprocess
from pathlib import Path

SRC_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = SRC_ROOT.parent
HTML_PATH = SRC_ROOT / "docs" / "slide_guide.html"
PDF_PATH = PROJECT_ROOT / "Giai_thich_chi_tiet_tung_slide_DT081.pdf"
EDGE_EXE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

HTML_CONTENT = """<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<title>Giải thích chi tiết từng Slide &amp; Phản biện — Đề tài DT081</title>
<style>
  @page {
    size: A4;
    margin: 16mm 15mm 16mm 15mm;
  }
  body {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 10.5pt;
    line-height: 1.48;
    color: #1a1a1a;
  }
  h1 {
    color: #0B2253;
    font-size: 18pt;
    border-bottom: 2.5px solid #D61F26;
    padding-bottom: 6px;
    margin-bottom: 8px;
  }
  h2 {
    color: #D61F26;
    font-size: 13.5pt;
    margin-top: 18px;
    margin-bottom: 6px;
    border-left: 4px solid #0B2253;
    padding-left: 8px;
    page-break-after: avoid;
  }
  h3 {
    color: #0B2253;
    font-size: 11.5pt;
    margin-top: 12px;
    margin-bottom: 4px;
    page-break-after: avoid;
  }
  .meta {
    background: #f4f6fa;
    border: 1px solid #d0d7e2;
    border-radius: 5px;
    padding: 8px 12px;
    margin-bottom: 14px;
    font-size: 9.8pt;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    margin: 10px 0 14px 0;
    font-size: 9.2pt;
    page-break-inside: avoid;
  }
  th, td {
    border: 1px solid #cfd6e0;
    padding: 6px 7px;
    text-align: left;
    vertical-align: top;
  }
  th {
    background-color: #0B2253;
    color: #ffffff;
    font-weight: 600;
  }
  tr:nth-child(even) td {
    background-color: #f9fafc;
  }
  .slide-card {
    border: 1px solid #dce2ec;
    border-radius: 6px;
    padding: 10px 12px;
    margin-bottom: 12px;
    page-break-inside: avoid;
  }
  .slide-title {
    font-weight: 700;
    color: #0B2253;
    font-size: 11.2pt;
    margin-bottom: 5px;
    border-bottom: 1px solid #e6ebf2;
    padding-bottom: 3px;
  }
  .qa {
    background: #fff8f8;
    border-left: 3.5px solid #D61F26;
    padding: 6px 10px;
    margin-top: 6px;
    font-size: 9.7pt;
  }
  .qa b { color: #B3161C; }
  code {
    background: #eef1f6;
    padding: 1px 4px;
    border-radius: 3px;
    font-family: Consolas, monospace;
    font-size: 9.2pt;
  }
  ul { margin: 4px 0 4px 18px; padding: 0; }
  li { margin-bottom: 3px; }
  .page-break { page-break-before: always; }
</style>
</head>
<body>

<h1>TÀI LIỆU HƯỚNG DẪN TRÌNH BÀY &amp; PHẢN BIỆN CHI TIẾT TỪNG SLIDE</h1>
<div class="meta">
  <b>Đề tài DT081:</b> Phân loại Malware PE từ EMBER và Kiểm tra Drift theo thời gian<br>
  <b>Sinh viên thực hiện:</b> Trần Nguyễn Minh Khôi (MSSV: 1150080059 — Lớp: 11_ĐH_CNPM1) &nbsp;|&nbsp;
  <b>GVHD:</b> ThS. Phạm Trọng Huynh<br>
  <b>Tài liệu đi kèm:</b> <code>Báo cáo cuối kì v1.pptx</code> (30 slides) &nbsp;|&nbsp;
  <b>Bài báo nền:</b> Rose et al. (2025), <i>Computers &amp; Security</i> 148, DOI: <code>10.1016/j.cose.2024.104082</code>
</div>

<h2>PHẦN A. SỰ KHÁC BIỆT GIỮA BÀI BÁO NỀN Q1 VÀ ĐỀ TÀI CỦA BẠN (DT081)</h2>
<p>Khi bảo vệ, giảng viên rất hay hỏi: <i>“Tại sao bài báo gốc làm PowerShell AST &amp; L-moments mà bài của em lại làm PE EMBER và Drift?”</i>. Bạn cần nhấn mạnh đây là <b>tái lập có chọn lọc (selective reproduction)</b> theo đúng yêu cầu đề tài DT081:</p>

<table>
  <tr>
    <th style="width:18%">Tiêu chí</th>
    <th style="width:41%">Bài báo nền Q1 (Rose et al., 2025)</th>
    <th style="width:41%">Đề tài của bạn (DT081)</th>
  </tr>
  <tr>
    <td><b>Đối tượng &amp; Dữ liệu</b></td>
    <td>7.014 script <b>PowerShell (<code>.ps1</code>)</b> (5.085 độc hại, 1.929 sạch) từ GitHub &amp; MalwareBazaar.</td>
    <td><b>1.550.000 tệp PE nhị phân</b> sạch từ <b>EMBER 2017v2</b> (800K) và <b>EMBER 2018</b> (750K), 2.381 đặc trưng tĩnh.</td>
  </tr>
  <tr>
    <td><b>Biểu diễn đặc trưng</b></td>
    <td>Parse mã nguồn thành <b>AST</b> &rarr; XML &rarr; đồ thị NetworkX &rarr; 3 độ đo centrality &rarr; 4 <b>L-moments</b> (&lambda;<sub>1</sub>, &lambda;<sub>2</sub>, &tau;<sub>3</sub>, &tau;<sub>4</sub>) + số node.</td>
    <td>Vector <b>EMBER v2 (2.381 chiều)</b>: Byte/Entropy histogram, Strings, General, Header, Section, Imports, Exports, DataDirectories.</td>
  </tr>
  <tr>
    <td><b>Chiến lược chia tập</b></td>
    <td>Chia ngẫu nhiên <b>Stratified 80/20</b> (không xét thứ tự thời gian, có nguy cơ lạc quan giả tạo).</td>
    <td><b>Strict Temporal Split</b>: 2017-01..10 (Train) &rarr; 2017-11..12 (Calibration) &rarr; 12 tháng 2018-01..12 (Test) + khử 50.000 mẫu trùng <code>sha256</code>.</td>
  </tr>
  <tr>
    <td><b>Mô hình phân loại</b></td>
    <td>Chỉ 1 mô hình tuyến tính: <b>Logistic Regression</b> (L1, C=10, SMOTE, StandardScaler).</td>
    <td>So sánh 3 họ mô hình: <b>LogReg</b> (kế thừa paper), <b>Random Forest</b>, <b>LightGBM</b> + 2 biến thể (<b>Platt Calibration</b> &amp; <b>DDM Retrain</b>).</td>
  </tr>
  <tr>
    <td><b>Thích nghi Drift</b></td>
    <td>Không có (mô hình tĩnh một lần).</td>
    <td>Giám sát lỗi theo tháng bằng thuật toán <b>DDM</b>; tái huấn luyện có chọn lọc với ngân sách nhãn 5% khi có drift.</td>
  </tr>
  <tr>
    <td><b>Ngưỡng &amp; Hiệu chuẩn</b></td>
    <td>Tối ưu ngưỡng bằng <b>Youden's Index (0.67)</b> và <b>Cost-Weighted (0.82)</b>; không đo Brier/ECE.</td>
    <td>Áp dụng cả Youden's Index &amp; Cost-Weighted (Fig. 2) <b>kèm hiệu chỉnh xác suất Platt Sigmoid</b> (đo Brier &amp; ECE).</td>
  </tr>
  <tr>
    <td><b>Chỉ số đánh giá</b></td>
    <td>Accuracy, Precision, Recall, F1, ROC-AUC (0.84) trên 1 lần chia duy nhất.</td>
    <td><b>AUT(F1) + 95% Bootstrap CI</b> trên 3 seeds (<code>42, 123, 456</code>), AUC, <b>TPR@1%FPR</b>, <b>TPR@0.1%FPR</b>, Brier, ECE, PSI, KS-test, SHAP, FNR theo họ <code>avclass</code>.</td>
  </tr>
  <tr>
    <td><b>Chi phí tính toán</b></td>
    <td>Rất chậm ở khâu trích xuất AST/centrality: TB <b>40.26s/script</b> (tối đa 8.689s &approx; 2.4 giờ).</td>
    <td>Suy luận cực nhanh: LightGBM chỉ <b>40.83 ms / 1.000 mẫu</b> (&approx; 0.04 ms/file), phù hợp SOC/EDR thực tế.</td>
  </tr>
</table>

<div class="page-break"></div>
<h2>PHẦN B. GIẢI THÍCH CHI TIẾT TỪNG SLIDE &amp; CÂU HỎI PHẢN BIỆN</h2>

<div class="slide-card">
  <div class="slide-title">Slide 1 — Trang bìa</div>
  <ul>
    <li><b>Nội dung:</b> Giới thiệu tên đề tài DT081, thông tin trường HCMUNRE, GVHD (ThS. Phạm Trọng Huynh) và SVTH (Trần Nguyễn Minh Khôi — 1150080059).</li>
    <li><b>Cách nói:</b> Nêu rõ đề tài kết hợp 2 trụ cột: (1) tái lập có chọn lọc bài báo Q1 2025 và (2) đánh giá sự suy giảm theo thời gian (Temporal Drift) trên tập chuẩn EMBER.</li>
  </ul>
</div>

<div class="slide-card">
  <div class="slide-title">Slide 2 — 1. Giới thiệu (Bối cảnh &amp; Bài báo nền)</div>
  <ul>
    <li><b>Kí hiệu cần nắm:</b>
      <ul>
        <li><code>PE (Portable Executable)</code>: Định dạng tệp thực thi chuẩn trên Windows (<code>.exe</code>, <code>.dll</code>, <code>.sys</code>).</li>
        <li><code>Concept Drift</code>: Hiện tượng phân phối dữ liệu hoặc ranh giới giữa mã độc và phần mềm sạch thay đổi theo thời gian khiến mô hình cũ bị lỗi thời.</li>
        <li><code>AST (Abstract Syntax Tree)</code>: Cây cú pháp trừu tượng biểu diễn cấu trúc phân cấp của mã nguồn PowerShell.</li>
        <li><code>L-moments (&lambda;<sub>1</sub>, &lambda;<sub>2</sub>, &tau;<sub>3</sub>, &tau;<sub>4</sub>)</code>: Các mô-men thống kê tuyến tính dựa trên thống kê thứ tự (ít nhạy cảm với ngoại lai hơn mean/variance/skewness/kurtosis truyền thống).</li>
      </ul>
    </li>
  </ul>
  <div class="qa"><b>Phản biện hay hỏi:</b> <i>"Vì sao em dùng LogReg từ bài báo gốc mà không trích AST cho tệp PE?"</i><br>
  <b>Trả lời:</b> Tệp PE trong EMBER đã được biên dịch thành mã máy nhị phân và bộ dữ liệu công khai chỉ cung cấp 2.381 đặc trưng tĩnh dạng bảng (không phát hành binary gốc để tránh phát tán mã độc). Vì vậy không thể dựng AST mã nguồn như PowerShell, mà phải tái lập có chọn lọc lớp mô hình LogReg + kỹ thuật ngưỡng Youden/Cost sang không gian đặc trưng EMBER v2.</div>
</div>

<div class="slide-card">
  <div class="slide-title">Slide 3 — Bảng 1: Tổng hợp dữ liệu &amp; Đối chiếu</div>
  <ul>
    <li><b>Kí hiệu:</b> <code>label == -1</code> là các mẫu chưa đủ đồng thuận gán nhãn (unlabeled) trong EMBER gốc; <code>SHA256</code> là mã băm định danh duy nhất mỗi tệp.</li>
    <li><b>Số liệu:</b> EMBER 2017v2 có 1.1M &rarr; lọc 300K unlabeled còn <b>800K</b> (400K/400K). EMBER 2018 có 1.0M &rarr; lọc 200K unlabeled và <b>50.000 mẫu trùng SHA256</b> với 2017 còn <b>750K</b> (400K mal / 350K ben).</li>
  </ul>
  <div class="qa"><b>Phản biện hay hỏi:</b> <i>"50.000 mẫu trùng SHA256 từ đâu ra và tại sao phải xóa ở 2018?"</i><br>
  <b>Trả lời:</b> Một số tệp PE xuất hiện ở cả tập 2017 và 2018. Nếu giữ lại ở 2018, mô hình sẽ "nhìn thấy" mẫu test trong lúc train (Data Leakage), làm điểm số cao giả tạo. Nguyên tắc khử trùng là giữ mốc cũ hơn (2017) và loại bản trùng ở năm mới (2018).</div>
</div>

<div class="slide-card">
  <div class="slide-title">Slide 4, 5, 6 — Khoảng trống &amp; Hạn chế của bài báo nền (6 điểm)</div>
  <ul>
    <li><b>Slide 4 (Phương pháp &amp; Dữ liệu):</b> Không công khai full code/data (chỉ có Listing 1 rút gọn), phạm vi hẹp ở PowerShell (.ps1), thiếu đánh giá theo thời gian (Temporal Split).</li>
    <li><b>Slide 5 (Kiến trúc &amp; Chi phí):</b> Chỉ dùng 1 mô hình tuyến tính LogReg, chi phí trích AST/centrality cực cao (TB 40.26s/script, max 8.689s &approx; 2.4 giờ), thiếu cơ chế thích nghi drift.</li>
    <li><b>Slide 6 (Đánh giá &amp; Triển khai):</b> Thiếu <code>TPR@1%FPR / 0.1%FPR</code>, thiếu đa seed &amp; 95% CI, thiếu hiệu chuẩn (<code>Brier/ECE</code>), thiếu phân tích lỗi theo họ.</li>
  </ul>
</div>

<div class="slide-card">
  <div class="slide-title">Slide 7 &amp; 8 — 2. Mục tiêu nghiên cứu &amp; Khung thực nghiệm (Pipeline)</div>
  <ul>
    <li><b>Slide 7:</b> 4 mục tiêu xuyên suốt (chuẩn hóa EMBER Parquet + manifest SHA256 &rarr; so sánh LogReg/RF/LightGBM theo thời gian &rarr; Calibration + DDM Retrain &rarr; AUT/TPR@low FPR/PSI/SHAP/avclass).</li>
    <li><b>Slide 8:</b> Kiến trúc 5 giai đoạn khép kín trong <code>src/</code> (<code>prepare_ember</code> &rarr; <code>vectorize_to_parquet</code> &rarr; <code>data_cleaning</code> &rarr; <code>classifiers + DDM</code> &rarr; <code>run_experiments + generate_figures</code>).</li>
  </ul>
</div>

<div class="slide-card">
  <div class="slide-title">Slide 9 &amp; 10 — 3. Dữ liệu EMBER v2 (2.381 chiều) &amp; Tiền xử lý</div>
  <ul>
    <li><b>Slide 9 (Bảng 2):</b> Giải mã 8 nhóm đặc trưng EMBER v2: <code>0–255</code> ByteHist; <code>256–511</code> ByteEntropy; <code>512–615</code> Strings; <code>616–687</code> General &amp; Header; <code>688–942</code> Section; <code>943–2380</code> Imports/Exports/DataDir.</li>
    <li><b>Slide 10:</b> Streaming PyArrow row-group (&lt; 1 GB RAM), loại 500K <code>label == -1</code>, khử 50K trùng <code>sha256</code> giữa 2017–2018, 0 NaN/Inf.</li>
  </ul>
  <div class="qa"><b>Phản biện hay hỏi:</b> <i>"Tại sao em phải vector hóa từ .tar.bz2 và gặp lỗi gì?"</i><br>
  <b>Trả lời:</b> Dữ liệu gốc <code>elastic/ember</code> ở dạng JSONL thô. Khi vector hóa bằng <code>PEFeatureExtractor(2)</code>, thư viện gốc gặp lỗi tương thích <code>FeatureHasher</code> với <code>scikit-learn &ge; 1.3</code> (ở dòng 192 <code>features.py</code>) và đã được nhóm sửa lỗi + chạy song song 10 tiến trình.</div>
</div>

<div class="slide-card">
  <div class="slide-title">Slide 11 — 3. Phương pháp: Temporal Split &amp; Threat Model</div>
  <ul>
    <li><b>Phân chia:</b> <code>2017-01..10</code> (Train, pool 100K/seed) &rarr; <code>2017-11..12</code> (Calibration, 25K/seed) &rarr; <code>2018-01..12</code> (12 tập Test độc lập theo tháng, 25K/tháng).</li>
    <li><b>Kiểm thử:</b> <code>12/12 pytest</code> gồm unit test, integration test và negative test (cố tình đưa vào NaN/Inf, thiếu cột, nhãn -1, trùng SHA256 train-test để kiểm tra hệ thống có bắt lỗi đúng không).</li>
  </ul>
</div>

<div class="slide-card">
  <div class="slide-title">Slide 12 &amp; 13 — 3. Phương pháp: Mô hình, Ngưỡng &amp; DDM Retraining</div>
  <ul>
    <li><b>Slide 12:</b> <code>LogReg</code> (StandardScaler + C=10 + balanced), <code>Random Forest</code> (150 cây), <code>LightGBM</code> (300 cây, 64 leaves) + <code>Platt Sigmoid Calibration</code> trên tập <code>2017-11..12</code>.</li>
    <li><b>Slide 13:</b> Tối ưu ngưỡng <b>Youden's J</b> ($\max(\text{TPR}-\text{FPR})$) và <b>Cost-Weighted</b> ($C = 5\cdot\text{FPR} + 1\cdot\text{FNR}$), kết hợp <b>DDM</b> ($p_t + s_t \ge p_{\min} + 3s_{\min}$, ngân sách nhãn 5%).</li>
  </ul>
</div>

<div class="slide-card">
  <div class="slide-title">Slide 14 — 3. Phương pháp: Chỉ số đánh giá</div>
  <ul>
    <li><b><code>AUT(F1)</code> (Area Under Time):</b> Tích phân hình thang giá trị F1 qua 12 tháng: $\text{AUT} = \frac{1}{T-1}\sum_{k=1}^{T-1}\frac{f_k + f_{k+1}}{2}$. Đo độ bền vững theo thời gian.</li>
    <li><b><code>TPR@1%FPR</code> &amp; <code>TPR@0.1%FPR</code>:</b> Tỷ lệ phát hiện đúng mã độc khi chỉ cho phép tối đa 1% hoặc 0.1% báo động nhầm.</li>
    <li><b><code>Brier Score</code> &amp; <code>ECE</code>:</b> Sai số bình phương và sai số hiệu chuẩn kỳ vọng (10 bins).</li>
  </ul>
</div>

<div class="slide-card">
  <div class="slide-title">Slide 15 — Bảng 3: Kết quả tổng hợp qua 12 tháng (3 seeds)</div>
  <ul>
    <li><b>LightGBM (DDM Retrain)</b> dẫn đầu tuyệt đối: <code>AUT(F1)=0.9116</code>, <code>AUC=0.9669</code>, <code>TPR@1%FPR=0.6911</code>, <code>Brier=0.0760</code>, <code>ECE=0.0601</code>.</li>
  </ul>
  <div class="qa"><b>Phản biện hay hỏi:</b> <i>"Vì sao AUT của LightGBM tăng có ~1.5% (0.8959 lên 0.9116) mà TPR@1%FPR lại tăng tới +14.76 điểm % (0.5435 lên 0.6911)?"</i><br>
  <b>Trả lời:</b> F1 ở ngưỡng mặc định 0.5 không nhạy bằng vùng đuôi FPR cực thấp (1% FPR). Khi có drift, xác suất của các mẫu mã độc mới bị tụt nhẹ xuống dưới ngưỡng 1% FPR khiến mô hình tĩnh bỏ sót hàng loạt. Chỉ cần tái huấn luyện 1–2 lần với 5% nhãn mới, DDM kéo xác suất các họ mới lên lại đúng vùng tin cậy, giúp TPR@1%FPR tăng vọt gần 15 điểm %.</div>
</div>

<div class="slide-card">
  <div class="slide-title">Slide 16 — Biểu đồ Temporal Degradation (Lên / Xuống theo tháng)</div>
  <ul>
    <li><b>Cách đọc 4 biểu đồ:</b> Trục hoành là 12 tháng (<code>2018-01</code> &rarr; <code>2018-12</code>). Dải mờ xung quanh đường là khoảng tin cậy <code>95% CI</code> trên 3 seeds. Đường đứt nét là RF và LogReg; đường liền nét là LightGBM; đường đỏ là DDM Retrain.</li>
  </ul>
  <div class="qa"><b>Phản biện hay hỏi:</b> <i>"Tại sao biểu đồ KHÔNG đi xuống đều mà lại tụt ở 2018-01, tăng lên rồi tụt mạnh ở 2018-10?"</i><br>
  <b>Trả lời:</b> Đây là đặc trưng thực tế của EMBER 2018 (không phải lỗi code): (1) <code>2018-01</code> chuyển giao năm mới có nhiều họ mã độc mới so với 2017 nên tất cả mô hình cùng thấp; (2) Các tháng giữa năm có nhiều họ quen thuộc (như Xtrat, Zbot) nên đường đi lên; (3) Riêng tháng <code>2018-10</code> xuất hiện biến động phân phối mạnh (cả F1, AUC và TPR đều sụt đồng loạt ở cả 3 mô hình). Nhờ DDM đã kích hoạt tái huấn luyện trước đó, đường đỏ vẫn cao hơn hẳn đường xanh lá.</div>
</div>

<div class="slide-card">
  <div class="slide-title">Slide 17 — Đường cong ROC &amp; Ngưỡng Youden's Index / Cost-Weighted</div>
  <ul>
    <li><b>Kí hiệu:</b> Chấm xanh lá là ngưỡng <b>Youden's Index</b> ($\max(\text{TPR} - \text{FPR})$); chấm đỏ là ngưỡng <b>Cost-Weighted</b> ($\min(5 \cdot \text{FPR} + 1 \cdot \text{FNR})$).</li>
    <li><b>Số liệu:</b> Trên <code>2018-12</code>, LightGBM đạt <code>AUC=0.968</code>. Youden (&tau;=0.86) cho <code>FP=645, TP=11.137</code>; Cost-Weighted (&tau;=0.97) ép <code>FP</code> xuống còn <code>360</code> mà vẫn giữ <code>TP=10.466</code>.</li>
  </ul>
  <div class="qa"><b>Phản biện hay hỏi:</b> <i>"Tại sao ở tháng 2018-01, điểm Cost-Weighted lại có Thr = 1.00 và TP chỉ còn 3.702?"</i><br>
  <b>Trả lời:</b> Ở tháng 2018-01 mô hình chưa được hiệu chỉnh/cập nhật cho dữ liệu năm mới nên nhiều mẫu sạch bị dự báo xác suất cao; khi áp trọng số phạt báo động giả $w_0 = 5$ gấp 5 lần bỏ sót, hàm chi phí đẩy ngưỡng lên sát <code>1.00</code> để giữ <code>FP=35</code>, chấp nhận hy sinh <code>TP</code> — minh họa rõ sự đánh đổi FP/TP khi drift xảy ra.</div>
</div>

<div class="slide-card">
  <div class="slide-title">Slide 18 &amp; 19 — Ma trận nhầm lẫn (2018-12) &amp; Đối chiếu đầu năm vs cuối năm</div>
  <ul>
    <li><b>Slide 18:</b> Góc trên-trái: <code>TN</code>; trên-phải: <code>FP</code>; dưới-trái: <code>FN</code>; dưới-phải: <code>TP</code>. DDM Retrain đạt cả <code>FP</code> thấp nhất (1.231) và <code>F1</code> cao nhất (0.917); Calibrated đạt <code>FNR=0.066</code> (ít bỏ sót nhất).</li>
    <li><b>Slide 19 (Bảng 4):</b> Đối chiếu trực tiếp <code>2018-01 &rarr; 2018-12</code>: DDM Retrain cải thiện <code>TPR@1%FPR</code> từ <code>0.2993 &rarr; 0.7317</code> và giảm <code>FNR</code> từ <code>0.1006 &rarr; 0.0750</code>.</li>
  </ul>
</div>

<div class="slide-card">
  <div class="slide-title">Slide 20 — Hiệu chỉnh xác suất (Reliability Diagram &amp; ECE/Brier)</div>
  <ul>
    <li><b>Cách đọc:</b> Đường nét đứt <code>y = x</code> là hiệu chuẩn hoàn hảo.</li>
  </ul>
  <div class="qa"><b>Phản biện hay hỏi:</b> <i>"Tại sao đường xanh dương và xanh lá lại hơi võng xuống dưới đường y = x ở khoảng 0.6–0.85?"</i><br>
  <b>Trả lời:</b> Nằm <i>dưới</i> đường chéo nghĩa là mô hình hơi <b>tự tin quá mức (overconfident)</b> ở vùng xác suất 0.6–0.85 trên tháng cuối <code>2018-12</code> do ảnh hưởng drift sau 12 tháng. Dù vậy, Platt Sigmoid vẫn giúp giảm <code>ECE</code> từ <code>0.0767 &rarr; 0.0691</code>, và khi kết hợp DDM Retrain giảm sâu nhất còn <code>0.0601</code>.</div>
</div>

<div class="slide-card">
  <div class="slide-title">Slide 21 &amp; 22 — Hiệu quả kích hoạt DDM &amp; Độ ổn định theo Seed</div>
  <ul>
    <li><b>Slide 21:</b> Qua 12 tháng, DDM chỉ kích hoạt <b>2 lần (seed 42), 1 lần (seed 123), 2 lần (seed 456)</b> với 5% nhãn/lần, nhưng tăng <code>TPR@1%FPR</code> +14.76 điểm %.</li>
    <li><b>Slide 22:</b> Phân tích độ ổn định 3 seeds: <code>LightGBM DDM</code> có <code>std = 0.0014</code>, <code>95% CI = [0.9102 – 0.9130]</code> (biên độ chỉ 0.28 điểm %), không chồng lấn với RF (<code>[0.8596 – 0.8656]</code>) và LogReg (<code>0.8204</code>).</li>
  </ul>
</div>

<div class="slide-card">
  <div class="slide-title">Slide 23 — Phân tích Feature Drift (PSI)</div>
  <ul>
    <li><b><code>PSI</code> (Population Stability Index):</b> <code>&lt; 0.1</code> (ổn định), <code>0.1–0.25</code> (trôi nhẹ), <code>&gt; 0.25</code> (<b>drift nghiêm trọng</b>). <code>feature_0626</code> thuộc nhóm <b>Header</b> (rất nhạy với thời gian biên dịch).</li>
  </ul>
  <div class="qa"><b>Phản biện hay hỏi:</b> <i>"Tại sao biểu đồ bên phải chỉ có đường xanh dương (feature_0626) nối 12 tháng, còn 4 feature kia chỉ có 1 chấm ở 2018-10?"</i><br>
  <b>Trả lời:</b> File <code>drift_report.csv</code> chỉ trích xuất <b>Top 25 đặc trưng có PSI cao nhất của từng tháng</b>. <code>feature_0626</code> trôi mạnh liên tục nên tháng nào cũng nằm trong Top 25 (nối đủ 12 điểm), còn 4 đặc trưng kia chỉ bất ngờ lọt vào Top 25 ở tháng <code>2018-10</code> — trùng khớp đúng tháng mô hình bị sụt hiệu năng ở Slide 16!</div>
</div>

<div class="slide-card">
  <div class="slide-title">Slide 24 &amp; 25 — SHAP Importance &amp; Phân tích lỗi theo họ (avclass)</div>
  <ul>
    <li><b>Slide 24 (SHAP):</b> <code>feature_0637</code> (Header, ~2.12), <code>feature_0691</code> (Section, ~0.81), <code>feature_2364</code> (DataDirectories, ~0.58) đóng góp lớn nhất và ổn định giữa 2017 và 2018-12.</li>
    <li><b>Slide 25 (<code>avclass</code> FNR):</b> <code>xtrat</code> (n=1.835, 0%), <code>zbot</code> (3.02%), <code>sality</code> (3.31%) nhận diện rất tốt; ngược lại <code>ursnif</code> (n=651, <b>22.89% FNR</b>) và <code>ramnit</code> (n=1.180, <b>16.27% FNR</b>) bỏ sót cao do packing/injection.</li>
  </ul>
</div>

<div class="slide-card">
  <div class="slide-title">Slide 26 — Chi phí tính toán &amp; Kiểm thử tái lập</div>
  <ul>
    <li><b>Biểu đồ trái:</b> <code>AUT(F1)</code> kèm thanh sai số <code>95% Bootstrap CI</code>. <b>Biểu đồ phải:</b> Train Time (s) vs Inference Latency (<code>ms / 1.000 mẫu</code>).</li>
  </ul>
  <div class="qa"><b>Phản biện hay hỏi:</b> <i>"Tại sao LogReg train nhanh nhất (19s) mà suy luận lại chậm nhất (85.85 ms/1k), chậm hơn cả LightGBM (40.83 ms) và RF (16.75 ms)?"</i><br>
  <b>Trả lời:</b> Vì <code>LogReg</code> nằm trong <code>Pipeline</code> gồm bước <code>StandardScaler</code> phải thực hiện phép trừ trung bình và chia độ lệch chuẩn trên <b>toàn bộ 2.381 chiều dense float32</b> cho mọi mẫu test trước khi nhân vector trọng số, trong khi LightGBM và Random Forest chỉ cần kiểm tra vài chục phép so sánh ngưỡng trên các nút cây.</div>
</div>

<div class="slide-card">
  <div class="slide-title">Slide 27, 28, 29, 30 — Thảo luận, Giới hạn, Kết luận &amp; Tài liệu</div>
  <ul>
    <li><b>Slide 27 (Thảo luận &amp; Giới hạn):</b> Tóm tắt luận điểm chính và nêu trung thực 4 giới hạn: RAM 15.73 GB dùng reservoir pool 100K/25K; chưa gộp BODMAS 2019–2020; chưa trích L-moments trực tiếp lên histogram EMBER; chưa thử adversarial evasion.</li>
    <li><b>Slide 28 (Kết luận):</b> Chốt 1.55M mẫu sạch (khử 50K leak), <code>AUT=0.9116 / AUC=0.9669 / TPR@1%FPR=0.6911</code> với DDM, <code>ECE=0.0601</code>, giải thích qua PSI/SHAP/avclass.</li>
    <li><b>Slide 29–30:</b> 6 tài liệu tham khảo chuẩn và trang cảm ơn.</li>
  </ul>
</div>

</body>
</html>
"""


def main() -> None:
    HTML_PATH.parent.mkdir(parents=True, exist_ok=True)
    HTML_PATH.write_text(HTML_CONTENT, encoding="utf-8")

    if not EDGE_EXE.exists():
        raise FileNotFoundError(f"Edge not found at {EDGE_EXE}")

    cmd = [
        str(EDGE_EXE),
        "--headless",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={PDF_PATH}",
        HTML_PATH.resolve().as_uri(),
    ]
    subprocess.run(cmd, check=True)
    print(f"Generated PDF -> {PDF_PATH} ({PDF_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
