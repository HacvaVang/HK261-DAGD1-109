# Baseline OWASP ZAP trên crAPI

- Ngày chạy: 2026-11-15
- Công cụ: `ghcr.io/zaproxy/zaproxy:stable`, `zap-api-scan.py -f openapi` (active scan theo spec)
- Mục tiêu: OWASP crAPI (`crapi/docker-compose.yml`, project `crapi`), quét trong mạng `crapi_default`
  qua `http://crapi-web`
- Spec: `backend/tests/specs/crapi-openapi-spec.json` (44 endpoint, ZAP nạp 69 URL)
- Tài khoản test: `zaptester@example.com` (tạo qua `/identity/api/auth/signup`)

| Lần chạy | Thư mục | Xác thực | Thời gian | FAIL | WARN | PASS |
|---|---|---|---|---|---|---|
| 1 | `crapi/` | Không | ~5 phút | 0 | 9 | 113 |
| 2 | `crapi-auth/` | `Authorization: Bearer <JWT>` gắn vào mọi request | ~15 phút | 0 | 11 | 111 |

## Cảnh báo đáng chú ý (ngoài header / lỗi chung)

| Cảnh báo ZAP | Endpoint | Lần | Đánh giá |
|---|---|---|---|
| Remote File Inclusion [7] | `POST /workshop/api/merchant/contact_mechanic`, tham số `mechanic_api` = `http://www.google.com/`, response chứa `<title>Google</title>` | 2 | **Đúng.** Đây chính là SSRF của crAPI (API7); ZAP gọi tên là RFI |
| SQL Injection [40018] | `POST /identity/api/auth/v2/check-otp`, `/v3/check-otp` (500) | 1 | Nghi **báo giả**: lỗ hổng thật ở đây là dò OTP không giới hạn; dấu hiệu chỉ là lỗi 500. Chưa xác minh |
| SQL Injection [40018] | `POST /identity/api/v2/user/pictures`, tham số `file` (boolean `AND 1=1` / `AND 1=2`) | 2 | Nghi **báo giả**: chèn vào content-type của file upload. Chưa xác minh |
| Application Error Disclosure [90022] | check-otp, login-with-token, verify-email-token, comment (500) | 1, 2 | Lộ thông tin lỗi, không thuộc danh sách challenge |

Hai lần quét báo SQLi ở hai chỗ khác nhau, còn chỗ có SQLi thật (`apply_coupon`) thì không lần nào báo.

## Đối chiếu với challenge chính thức của crAPI

Danh sách theo `docs/challenges.md` của crAPI (https://github.com/OWASP/crAPI/blob/develop/docs/challenges.md),
đã đối chiếu ngày 2026-12-03: khớp đủ 15 challenge 1–15 (số thứ tự và tên). Không tính 3 challenge LLM/chatbot
(16–18) và "3 secret challenges" không được mô tả; cả hai đều ngoài phạm vi. Tài liệu xếp nhóm theo OWASP 2019:
"Excessive Data Exposure" (4, 5) và "Mass Assignment" (8, 9, 10) được quy về BOPLA (API3) của OWASP 2023.

Phạm vi nghiên cứu (theo định hướng của thầy, 2026-11-18): **BOLA (API1), BOPLA (API3), BFLA (API5)**;
các challenge khác ngoài phạm vi, chỉ ghi để tham khảo.

| # | Challenge | OWASP API 2023 | Phạm vi | ZAP |
|---|---|---|---|---|
| 1 | Xem vị trí xe của người khác (`/vehicle/{vehicleId}/location`) | API1 BOLA | **Trong** | Không |
| 2 | Xem báo cáo mechanic của người khác (`mechanic_report?report_id=`) | API1 BOLA | **Trong** | Không |
| 4 | API lộ thông tin nhạy cảm của user khác (email, vehicleid trong posts) | API3 BOPLA | **Trong** | Không |
| 5 | API lộ thuộc tính nội bộ của video | API3 BOPLA | **Trong** | Không |
| 7 | Xóa video của người khác (endpoint admin) | API5 BFLA | **Trong** | Không |
| 8 | Nhận hàng miễn phí (sửa trạng thái/số lượng đơn hàng) | API3 BOPLA | **Trong** | Không |
| 9 | Tăng số dư > $1000 | API3 BOPLA | **Trong** | Không |
| 10 | Sửa thuộc tính nội bộ của video (`conversion_params`) | API3 BOPLA | **Trong** | Không |
| 3 | Đặt lại mật khẩu người khác (dò OTP ở check-otp v2) | API2 Broken Auth | Ngoài | Không (chỉ báo SQLi giả ở đây) |
| 6 | DoS lớp 7 qua `contact_mechanic` (`repeat_request_if_failed`) | API4 | Ngoài | Không |
| 11 | SSRF: bắt crAPI gọi google.com (`contact_mechanic`) | API7 SSRF | Ngoài | **Có** (báo là RFI) |
| 12 | NoSQL injection lấy coupon miễn phí (`validate-coupon`) | Injection | Ngoài | Không |
| 13 | SQL injection dùng lại coupon đã dùng (`apply_coupon`) | Injection | Ngoài | Không |
| 14 | Endpoint không kiểm tra xác thực | API2 Broken Auth | Ngoài | Không |
| 15 | Giả mạo JWT | API2 Broken Auth | Ngoài | Không |

**Kết quả baseline trong phạm vi: ZAP phát hiện 0/8.** Ngoài phạm vi: 1/7 (SSRF, chỉ ở lần có xác thực),
cùng ít nhất 2 cảnh báo SQLi nghi là báo giả (dấu hiệu chỉ là lỗi 500 hoặc so sánh response; lỗi 500 bản thân nó
chỉ là bug, không tính là lỗ hổng).

## Chạy lại

Script dùng cho cả hai lần chạy: tạo tài khoản, lấy token qua `/identity/api/auth/login`, rồi chạy
`zap-api-scan.py -t spec.json -f openapi -O http://crapi-web` trong mạng `crapi_default`; bản có xác thực
thêm `-z "-config replacer.full_list(0)...replacement=Bearer <token>"` giống bản vAmPI
(xem `vampi_baseline.md`).
