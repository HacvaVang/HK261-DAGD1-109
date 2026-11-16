# Baseline OWASP ZAP trên vAmPI

- Ngày chạy: 2026-11-15
- Công cụ: `ghcr.io/zaproxy/zaproxy:stable`, `zap-api-scan.py -f openapi` (active scan theo spec)
- Mục tiêu: `erev0s/vampi` với `vulnerable=1` (service `vampi` trong `web/docker-compose.yml`)
- Spec: `backend/tests/specs/vampi-openapi3.yml`, server ghi đè thành `http://vampi:5000`

| Lần chạy | Thư mục | Xác thực | FAIL | WARN | PASS |
|---|---|---|---|---|---|
| 1 | `vampi/` | Không | 0 | 3 | 117 |
| 2 | `vampi-auth/` | `Authorization: Bearer <token của name1>` gắn vào mọi request (`/me` trả 200) | 0 | 3 | 117 |

3 cảnh báo ở cả hai lần đều là header: thiếu `X-Content-Type-Options` (10021),
`Server` lộ phiên bản (10036), thiếu `Cross-Origin-Resource-Policy` (90004).

## Đối chiếu với lỗ hổng đã biết của vAmPI

Danh sách lỗ hổng lấy theo README của vAmPI.

| Lỗ hổng (vAmPI) | OWASP API 2023 | Endpoint | ZAP phát hiện? |
|---|---|---|---|
| SQL Injection | API8 (Security Misconfiguration / Injection) | `GET /users/v1/{username}` | Không |
| Đổi mật khẩu người khác | API1 BOLA | `PUT /users/v1/{username}/password` | Không |
| Đọc sách của người khác | API1 BOLA | `GET /books/v1/{book_title}` | Không |
| Mass Assignment (đăng ký `admin: true`) | API3 BOPLA | `POST /users/v1/register` | Không |
| Lộ dữ liệu (mật khẩu, quyền admin) | API3 BOPLA | `GET /users/v1/_debug` | Không |
| Liệt kê user / mật khẩu | API2 Broken Authentication | `POST /users/v1/login` | Không |
| RegexDoS khi đổi email | API4 Unrestricted Resource Consumption | `PUT /users/v1/{username}/email` | Không |
| Không giới hạn tần suất | API4 | toàn bộ | Không |
| JWT ký bằng khóa yếu | API2 Broken Authentication | toàn bộ endpoint có auth | Không |

**Kết quả baseline: ZAP phát hiện 0/9 lỗ hổng đã biết**, kể cả khi có token.
Cột "Không" nghĩa là không có cảnh báo nào của ZAP chỉ vào lỗ hổng đó; mình chưa kiểm tra
từng request ZAP gửi để biết vì sao bỏ sót (ví dụ SQLi: rule 40018 báo PASS).

## Chạy lại

```bash
# từ web/, khi vAmPI đang chạy
docker run --rm --network web_app -v "$PWD/baseline/zap/vampi:/zap/wrk:rw" -u zap \
  ghcr.io/zaproxy/zaproxy:stable zap-api-scan.py -t /zap/wrk/spec.yml -f openapi \
  -O http://vampi:5000 -r report.html -J report.json -w report.md -I
```

Bản có xác thực:

```bash
TOKEN=$(curl -s -X POST http://localhost:5001/users/v1/login -H "Content-Type: application/json" \
  -d '{"username":"name1","password":"pass1"}' | sed -n 's/.*"auth_token": *"\([^"]*\)".*/\1/p')
docker run --rm --network web_app -v "$PWD/baseline/zap/vampi-auth:/zap/wrk:rw" -u zap \
  ghcr.io/zaproxy/zaproxy:stable zap-api-scan.py -t /zap/wrk/spec.yml -f openapi \
  -O http://vampi:5000 -r report.html -J report.json -w report.md -I \
  -z "-config replacer.full_list(0).description=auth -config replacer.full_list(0).enabled=true \
      -config replacer.full_list(0).matchtype=REQ_HEADER -config replacer.full_list(0).matchstr=Authorization \
      -config replacer.full_list(0).regex=false -config replacer.full_list(0).replacement=Bearer\ $TOKEN"
```
