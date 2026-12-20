# Phiếu Tái Lập & Bảng Ánh Xạ — Bài báo `10.1016/j.cose.2024.104082`

## 1. Thông tin bài báo nền
- **Tiêu đề:** *Malware classification through Abstract Syntax Trees and L-moments*
- **Tác giả:** Anthony J. Rose, Christine M. Schubert Kabban, Scott R. Graham, Wayne C. Henry, Christopher M. Rondeau
- **Tạp chí:** *Computers & Security*, Vol. 148 (2025), 104082
- **DOI:** `10.1016/j.cose.2024.104082`

## 2. Phiếu tái lập (Reproduction Sheet)
- **Bài toán:** Phân loại nhị phân (malicious vs. non-malicious) đối với mã nguồn **PowerShell (`.ps1`)** nhằm phát hiện cả mã độc đã biết và chưa biết.
- **Giả định chính:**
  1. Cấu trúc cú pháp (AST) phản ánh hành vi và độ phức tạp/obfuscation của script.
  2. Các độ đo centrality trên đồ thị AST (Degree, Closeness, Betweenness) có phân phối lệch/ngoại lai phù hợp để tóm tắt bằng L-moments ($\lambda_1, \lambda_2, \tau_3, \tau_4$).
  3. Chia ngẫu nhiên stratified 80/20 đủ để ước lượng khả năng phát hiện mã độc chưa biết.
- **Pipeline gốc:**
  1. Parse `.ps1` $\rightarrow$ AST (`System.Management.Automation.Language.Parser`) $\rightarrow$ xuất XML.
  2. Dựng đồ thị vô hướng bằng `NetworkX`, tính Degree, Closeness, Betweenness centrality cho từng node.
  3. Tính 4 L-moments/ratios ($\lambda_1, \lambda_2, \tau_3, \tau_4$) bằng `lmoments3` + tổng số node.
  4. Cân bằng tập train bằng `SMOTE`, chuẩn hóa `StandardScaler`, huấn luyện **Logistic Regression** (L1 penalty, $C=10$, `newton-cholesky`), tối ưu ngưỡng bằng **Youden's index** ($0.67$) hoặc custom cost function.
- **Dữ liệu & Metric:**
  - **Dữ liệu:** 7.014 PowerShell scripts (5.085 malicious từ GitHub/MalwareBazaar + 1.929 benign), chia 80/20 stratified.
  - **Metric & Kết quả mục tiêu:** Accuracy = `0.74`, Precision = `0.96`, Recall = `0.67`, $F_1$ = `0.79`, ROC-AUC = `0.84` (Youden's index, Table 13 & Fig. 8), so với Windows Defender (Accuracy `0.42`, Precision `0.97`, Recall `0.20`, $F_1$ `0.33`, Table 12).

## 3. Hạn chế & Điểm cần lưu ý khi tái lập ($\ge 5$ điểm)
1. **Không công khai mã nguồn đầy đủ & bộ dữ liệu ghép sẵn:** Bài báo chỉ cung cấp Listing 1 rút gọn và ghi *"Data will be made available on request"*, gây khó khăn cho tái lập chính xác 100%.
2. **Phạm vi hẹp ở PowerShell:** Dựa vào parser AST của PowerShell SDK; không áp dụng trực tiếp cho tệp thực thi PE nhị phân (như EMBER).
3. **Thiếu đánh giá theo thời gian (Temporal Split / Drift):** Chỉ chia stratified 80/20 ngẫu nhiên, bỏ qua hiện tượng concept drift khi mã độc tiến hóa theo thời gian.
4. **Chi phí trích xuất đặc trưng rất cao:** Trung bình mất **40.26s/malicious script** (Table 9), cá biệt lên tới **8,689.13s** (~2.4 giờ) cho 1 script có nhiều node khi tính centrality.
5. **Chỉ dùng 1 mô hình tuyến tính & thiếu metric vận hành thấp FPR:** Chỉ đánh giá Logistic Regression, chưa so sánh các mô hình cây/ensemble mạnh (LightGBM/RF) và chưa báo cáo `TPR at low FPR` một cách hệ thống.
6. **Chưa đánh giá độ ổn định đa seed & hiệu chỉnh xác suất:** Chỉ báo cáo kết quả trên một lần chia 80/20 duy nhất và không đánh giá calibration (Brier/ECE).

## 4. Bảng ánh xạ giữa Paper gốc và Khung thực nghiệm DT081 (EMBER)

| Thành phần | Paper gốc (`10.1016/j.cose.2024.104082`) | Khung thực nghiệm DT081 (`src/`) | Lý do kế thừa / điều chỉnh |
|---|---|---|---|
| **Đối tượng & Dữ liệu** | 7.014 PowerShell scripts (`.ps1`) | EMBER 2017v2 & 2018 (PE static features, 2.381 chiều) | Mở rộng sang bài toán PE malware quy mô lớn, dữ liệu công khai có checksum/manifest. |
| **Chiến lược chia tập** | Stratified 80/20 ngẫu nhiên | **Strict Temporal Split** (2017 train/cal $\rightarrow$ 2018 theo từng tháng `appeared`) | Khắc phục hạn chế thiếu temporal evaluation và ngăn rò rỉ tương lai. |
| **Mô hình Baseline** | Logistic Regression (L1, $C=10$) | LightGBM, RandomForest, MLP (`common/classifiers.py`) | Phù hợp dữ liệu bảng 2.381 chiều của EMBER, tốc độ suy luận nhanh. |
| **Cải tiến / Biến thể** | Youden's index / Custom cost threshold | **Calibration** (`CalibratedClassifierCV` + Brier/ECE) & **DDM Drift Retraining** | Đảm bảo xác suất tin cậy và thích nghi khi dữ liệu trôi theo thời gian. |
| **Giải thích đặc trưng** | L-moments của AST centrality | **SHAP (`TreeExplainer`) + PSI / KS-test Drift Report** | Định lượng đóng góp feature và phát hiện đặc trưng gây drift theo tháng. |
| **Metrics đánh giá** | Accuracy, Precision, Recall, $F_1$, AUC | **AUC, TPR@1%FPR, TPR@0.1%FPR, F1, MCC, AUT (95% CI), Brier, ECE** | Đáp ứng chuẩn đánh giá vận hành và độ suy giảm theo thời gian (TESSERACT AUT). |
| **Phân tích lỗi & Chi phí** | Confusion matrix & thời gian tính AST/centrality | **Family FNR (`avclass`)**, train/inference latency, RAM, model size | So sánh chi phí triển khai thực tế và xác định họ mã độc khó phát hiện. |
