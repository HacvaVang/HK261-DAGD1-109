# Ánh xạ OWASP API 2023 → MITRE ATT&CK và chuẩn đo TP/FP

Thực hiện mục *Baseline Acquisition & Mapping* của mô tả đề tài: ánh xạ các kịch bản tấn công theo
MITRE ATT&CK for Enterprise (có Cloud) và OWASP API 2023, và thiết lập chuẩn đo True Positive (TP) / False Positive (FP).

| File | Nội dung |
|---|---|
| [`owasp_to_attack.json`](owasp_to_attack.json) | Ánh xạ từng *biến thể* lỗ hổng sang kỹ thuật ATT&CK, kèm mức khớp và lý do |
| [`lab_vulnerabilities.json`](lab_vulnerabilities.json) | Danh sách lỗ hổng trong phạm vi của từng lab (ground truth lỗ hổng), cộng danh sách endpoint "an toàn" |

## 1. Phạm vi

Theo định hướng của thầy (2026-11-18): chỉ **BOLA (API1), BOPLA (API3), BFLA (API5)** trên REST/OpenAPI.
Các loại khác (injection, DoS, cấu hình sai...) ngoài phạm vi. Lỗi 500 chỉ là crash, không tự động là lỗ hổng.

## 2. Ánh xạ sang ATT&CK

ATT&CK **không có kỹ thuật riêng cho lỗi phân quyền API**, nên mọi ánh xạ ở đây là xấp xỉ do nhóm chọn.
Cột *Khớp*: **trực tiếp** = kỹ thuật mô tả cùng hành vi của kẻ tấn công; **một phần** = cùng mục đích nhưng trang kỹ thuật
viết cho nền tảng hoặc đối tượng khác. Mã kỹ thuật và tên đã đối chiếu với trang attack.mitre.org ngày 2026-12-08
(footer ghi ATT&CK content v20.1).

| Biến thể | OWASP 2023 | Kỹ thuật ATT&CK (khớp) |
|---|---|---|
| `bola_read`: đọc object của người khác | API1 | T1190 (trực tiếp), T1078 (một phần), T1213 (một phần), T1087 (một phần, nếu object là tài khoản) |
| `bola_write`: sửa/xóa object của người khác | API1 | T1190 (trực tiếp), T1078 (một phần), T1565.001 (một phần) |
| `bola_account_takeover`: ghi lên chính tài khoản người khác | API1 | T1190, T1098, T1531 (trực tiếp), T1078 (một phần) |
| `excessive_data_exposure`: response lộ thuộc tính | API3 | T1190 (trực tiếp), T1078, T1213 (một phần), T1552 (một phần, nếu là credential), T1087 (một phần) |
| `mass_assignment`: client đặt thuộc tính đặc quyền | API3 | T1190, T1098 (trực tiếp, nếu là role), T1078, T1565.001 (một phần, nếu là dữ liệu nghiệp vụ) |
| `function_without_role_check`: hàm của staff gọi được bởi role thấp | API5 | T1190 (trực tiếp), T1078, T1565.001 (một phần) |
| `role_escalation_function`: hàm đổi quyền gọi được bởi role thấp | API5 | T1190, T1098 (trực tiếp), T1078 (một phần) |

Tên đầy đủ: T1190 Exploit Public-Facing Application · T1078 Valid Accounts · T1098 Account Manipulation ·
T1087 Account Discovery · T1213 Data from Information Repositories · T1565.001 Stored Data Manipulation ·
T1531 Account Access Removal · T1552 Unsecured Credentials.

**Đã cân nhắc và loại:** T1068 (khai thác lỗ hổng phần mềm/kernel; trang chỉ liệt kê nền tảng Containers),
T1548 (cơ chế nâng quyền của hệ điều hành), T1530 (đối tượng trong cloud storage), T1528/T1550.001 (đánh cắp hoặc dùng lại token;
giả mạo token nằm ngoài phạm vi, tài khoản kiểm thử dùng token của chính nó).

## 3. Lỗ hổng trong phạm vi của từng lab

| Lab | Trong phạm vi | Cách xác định |
|---|---|---|
| vAmPI | 4 (V1–V4) | Mục "List of Vulnerabilities" của README. V1, V4 đã thấy trong lần chạy baseline; V2, V3 là endpoint nhóm suy ra từ spec |
| crAPI | 8 (C1, C2, C4, C5, C7, C8, C9, C10) | `docs/challenges.md`. Chỉ **C2 đã thấy trong lần chạy baseline**; C1, C4, C7, C10 là endpoint nhóm suy ra từ spec, chưa chạy thử; C5, C8, C9 **đọc từ mã nguồn** (commit `4f7d4cb`, điền ngày 2026-12-20, sau khi đã có kết quả baseline và LLM); C8 và C9 cùng endpoint nhưng cần bằng chứng riêng |
| RESTaurant | 5 (R1–R5), 7 endpoint "an toàn", 5 ngoài phạm vi | **Đọc mã nguồn** ở commit `d32d099…`: thấy trực tiếp chỗ thiếu/có kiểm tra |

RESTaurant không có danh sách lỗ hổng chính thức gắn endpoint, nên ground truth được dựng từ code. Chưa chạy khai thác thật; mỗi mục có
cột `test` mô tả chuỗi kiểm chứng hai tài khoản. Hai điểm đáng chú ý của lab này:

- `GET /orders/status/{order_id}` **trông giống** R1 nhưng có kiểm tra chủ đơn, nên là ca âm tính cho công cụ phát hiện.
- Định danh của R2 nằm trong **body** (`username`), không nằm trong path như đa số ca BOLA.

## 4. Chuẩn đo TP/FP (đề xuất, cần Thịnh đồng ý)

Các quy tắc này đã được áp dụng ngầm khi đánh giá ZAP và RESTler; ở đây ghi lại để dùng chung cho hệ thống của nhóm.

**Một phát hiện là TP khi đủ cả ba điều kiện:**

1. thuộc loại trong phạm vi (API1, API3, API5);
2. trỏ đúng một endpoint trong `in_scope` của lab đó, cùng loại lỗ hổng;
3. có bằng chứng thực thi, không chỉ dựa vào spec:
   - BOLA, BFLA: dùng **hai tài khoản** khác quyền hoặc khác chủ sở hữu; tài khoản không có quyền nhận kết quả thành công
     (2xx kèm dữ liệu, hoặc thay đổi trạng thái) ở chỗ lẽ ra phải bị từ chối;
   - BOPLA: response lộ thuộc tính không được thấy, hoặc thuộc tính đặc quyền bị ghi thành công và đọc lại được.

**FP:** phát hiện đã báo cáo nhưng (a) rơi vào endpoint "an toàn", hoặc (b) thiếu bằng chứng điều kiện 3, hoặc (c) chỉ là lỗi 500/timeout.
Ví dụ: endpoint "danh sách của chính tôi" trả 200 cho người dùng thứ hai (vAmPI, crAPI) không phải BOLA.

**Ngoài phạm vi:** phát hiện đúng nhưng thuộc loại khác (SQLi, SSRF, RegexDoS...). Không tính TP, không tính FP, báo cáo riêng.

**FN:** mục trong `in_scope` không có phát hiện TP nào.

**Chỉ số:** recall = TP / số mục in_scope. Precision = TP / (TP + FP). Tỷ lệ cảnh báo giả = FP / (TP + FP).

**Câu hỏi còn mở với thầy** (chưa được trả lời): KPI "tỷ lệ cảnh báo giả < 10%" tính theo FP/(TP+FP) như trên hay theo cách khác;
và KPI ">85% trích xuất đúng quan hệ phụ thuộc" tính theo recall hay precision (hiện cả hai đều 100% trên 4 spec).
