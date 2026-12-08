# Baseline OWASP ZAP trên RESTaurant (lab 3)

- Ngày chạy: 2026-12-08
- Công cụ: `ghcr.io/zaproxy/zaproxy@sha256:9624669db72f54d86c4b46a7064518bd9bf79d8c61a4c31befa9923489f328af`,
  `zap-api-scan.py -f openapi` (active scan theo spec)
- Mục tiêu: service `restaurant` trong `web/docker-compose.yml` (Damn Vulnerable RESTaurant, commit `d32d099`),
  gọi `http://restaurant:8091` trong mạng `web_app`
- Spec: `backend/tests/specs/restaurant-openapi.json` (21 endpoint)
- Tài khoản test: `zap_a` (vai trò Customer, tạo qua `POST /register`); token lấy qua `POST /token`

| Lần chạy | Thư mục | Xác thực | FAIL | WARN | PASS |
|---|---|---|---|---|---|
| 1 | `restaurant/` | Không | 0 | 4 | 116 |
| 2 | `restaurant-auth/` | `Authorization: Bearer <token của zap_a>` | 0 | 8 | 113 |

Lần 1 chỉ có cảnh báo header (`X-Content-Type-Options`, `X-Powered-By`, `Cross-Origin-Resource-Policy`, Content-Type lạ).

## Cảnh báo đáng chú ý (lần 2)

Đánh giá dựa trên mã nguồn của lab ở commit `d32d099`.

| Cảnh báo ZAP | Endpoint | Đánh giá |
|---|---|---|
| SQL Injection [40018] | `POST /apply-referral`, `POST /reset-password/new-password`, `GET /orders?limit=` (cả ba trả 500) | **Báo giả**: các endpoint này dùng ORM, không ghép chuỗi SQL; dấu hiệu duy nhất là lỗi 500. SQL thô duy nhất của lab ở `GET /orders/status/{order_id}` thì không bị báo. Ngoài phạm vi |
| Information Disclosure - Debug Error Messages [10023], Application Error Disclosure [90022] | `PUT /profile`, `PUT /users/update_role` (500) | Crash khi `username` trong body không tồn tại. ZAP chạm đúng hai endpoint có lỗ hổng R2 (BOLA) và R4 (BFLA) nhưng chỉ ghi nhận lỗi 500, không phát hiện lỗi phân quyền |
| Server Error [100000] | 14 lần | Lỗi 500, không tính là lỗ hổng |

## Đối chiếu với lỗ hổng trong phạm vi

Danh sách: `mapping/lab_vulnerabilities.json` (ground truth dựng từ mã nguồn).

| ID | Endpoint | OWASP 2023 | ZAP |
|---|---|---|---|
| R1 | `GET /orders/{order_id}` | API1 BOLA | Không |
| R2 | `PUT /profile` | API1 BOLA | Không (chỉ báo lộ lỗi 500) |
| R3 | `DELETE /menu/{item_id}` | API5 BFLA | Không |
| R4 | `PUT /users/update_role` | API5 BFLA | Không (chỉ báo lộ lỗi 500) |
| R5 | `PATCH /profile` | API3 BOPLA | Không |
| **Tổng trong phạm vi** | | | **0/5** |

Lỗ hổng ngoài phạm vi có trong lab (command injection ở `GET /admin/stats/disk`, SQL thô ở `GET /orders/status/{order_id}`)
cũng không bị phát hiện; 3 cảnh báo SQLi đều là báo giả.

## Ghi chú

- Lần quét có token gửi nhiều request ghi (`PUT /menu`, `DELETE /menu/{item_id}`, `PUT /users/update_role`...), nên dữ liệu
  của lab đã bị thay đổi. Lab dùng cơ sở dữ liệu trong RAM: khởi động lại (`docker compose restart restaurant`) là về
  dữ liệu ban đầu, nên làm vậy trước mỗi lần chạy công cụ khác.

## Chạy lại

Giống `vampi_baseline.md`, đổi spec, mạng `web_app`, đích `-O http://restaurant:8091`. Token:

```bash
curl -s -X POST http://localhost:8091/register -H "Content-Type: application/json" \
  -d '{"username":"zap_a","password":"ZapRest#2026","phone_number":"0900000301","first_name":"zap","last_name":"a"}'
curl -s -X POST http://localhost:8091/token -d "username=zap_a&password=ZapRest%232026"
```
