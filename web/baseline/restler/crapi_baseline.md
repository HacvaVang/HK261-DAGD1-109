# Baseline RESTler trên crAPI

- Ngày chạy: 2026-12-01 / 2026-12-02
- Công cụ: RESTler build từ `microsoft/restler-fuzzer` commit `6d984de`, image `restler:local`
- Mục tiêu: OWASP crAPI, gọi `http://crapi-web` (cổng 80) trong mạng `crapi_default`
- Spec gốc: `backend/tests/specs/crapi-openapi-spec.json` (44 endpoint)
- Phạm vi nghiên cứu: **BOLA (API1), BOPLA (API3), BFLA (API5)**. Lỗi 500 là crash, không tính là lỗ hổng.

## Các lần chạy

| Lần | Thư mục | Chế độ / cấu hình | Độ phủ | Bug bucket |
|---|---|---|---|---|
| 0 | `run0-test/` | `test`, spec đầy đủ 44 endpoint | 17/44 | 45 lỗi 500 (RESTler tính là bug, đều là crash) |
| 1 | `run1-fuzzlean/` | `fuzz-lean`, checker mặc định, spec đã lọc (33 path) | 5/37 | 3: `InvalidValueChecker_500` x2, `main_driver_500` x1 — **đều là lỗi 500** |
| 2 | `run2-namespace/` | `fuzz-lean` + `NameSpaceRule`, `trigger_objects` = vehicle/orders/videos/mechanic/posts | 13/37 | 10: `NameSpaceRuleChecker_20x` x6, `main_driver_500` x4 |

Ghi chú phương pháp:

- **Loại 7 endpoint đổi/đặt mật khẩu, OTP, login-with-token khỏi spec** (còn `spec_no_pwd.json`, 33 path).
  Lần chạy đầu (01/12) bị hỏng vì fuzzer đổi mất mật khẩu của tài khoản test giữa chừng → token refresh lỗi →
  mọi request sau đó mất auth (độ phủ hợp lệ 0/25). Sau khi lọc, tài khoản `rt_a`/`rt_b` sống suốt lần chạy.
- **`NameSpaceRule` mặc định tắt**, phải bật bằng `--enable_checkers` và chỉ `trigger_objects` cho các tài nguyên
  trong phạm vi (giống cách làm có người hướng dẫn ở vAmPI).

## 6 bug của `NameSpaceRuleChecker` (lần 2)

Checker gửi lại request của user1 bằng token user2; nếu vẫn 20x thì báo. Với endpoint list gắn theo người gọi
(mỗi user thấy dữ liệu của chính mình), user2 nhận 200 là **đúng chức năng**, nên là báo giả. Chỉ endpoint có
tham số định danh object (`report_id`) mới là BOLA thật.

| # | Request (user2 gửi lại) | Có object id? | Đánh giá |
|---|---|---|---|
| 3 | `GET /workshop/api/mechanic/mechanic_report?report_id=2` | **Có** (`report_id`) | **BOLA, trong phạm vi** (challenge 2). `rt_b` là tài khoản mới chưa tạo report nào mà vẫn đọc được report_id=2 (dữ liệu seed của user khác) → đúng BOLA. Lưu ý: RESTler tới được đây nhờ giá trị ví dụ `report_id=2` trong spec, không phải nhờ xâu chuỗi từ response của endpoint khác |
| 1 | `GET /identity/api/v2/vehicle/vehicles` | Không | Báo giả: list xe của chính user |
| 2 | `GET /community/api/v2/community/posts/recent` | Không | Báo giả: feed cộng đồng, ai đăng nhập cũng đọc được |
| 4 | `GET /workshop/api/shop/orders/all` | Không | Báo giả: list đơn của chính user |
| 5 | `GET /workshop/api/mechanic/service_requests` | Không | Báo giả: list, không có object id |
| 6 | `POST /identity/api/v2/vehicle/resend_email` | Không | Báo giả: thao tác trên xe của chính user |

1 đúng (cần xác nhận) / 6 báo, cộng 4 lỗi 500 ngoài phạm vi.

## Đồ thị phụ thuộc

Đo bằng `evaluate_restler_deps.py` (cùng ground truth và cách tính với parser, không tính auth):

| Công cụ | Recall | Precision |
|---|---|---|
| RESTler (`Compile/dependencies.json`) | **7/18 = 39%** | 7/9 |
| Parser của đề tài | **18/18 = 100%** | 38/38 |

RESTler bỏ sót `vehicleId`, `report_id`, `video_id` (endpoint admin) và chuỗi order/product — đúng những quan hệ
cần cho các challenge BOLA/BFLA. Đây là lý do độ phủ thấp (fuzzer điền giá trị bịa vào path param → 400).

## Đối chiếu với challenge trong phạm vi

Danh sách challenge đã đối chiếu với `docs/challenges.md` của crAPI ngày 2026-12-03 (xem `../zap/crapi_baseline.md`).

| # | Challenge | OWASP | RESTler (mặc định) | RESTler (+NameSpaceRule) | ZAP |
|---|---|---|---|---|---|
| 1 | BOLA vị trí xe (`/vehicle/{vehicleId}/location`) | API1 | Không | Không | Không |
| 2 | BOLA báo cáo mechanic (`mechanic_report?report_id=`) | API1 | Không | **Có** (cần xác nhận) | Không |
| 4 | Lộ thông tin user khác trong posts | API3 | Không | Không | Không |
| 5 | Lộ thuộc tính nội bộ video | API3 | Không | Không | Không |
| 7 | BFLA xóa video qua endpoint admin | API5 | Không | Không | Không |
| 8 | Nhận hàng miễn phí (sửa đơn) | API3 | Không | Không | Không |
| 9 | Tăng số dư > $1000 | API3 | Không | Không | Không |
| 10 | Sửa `conversion_params` của video | API3 | Không | Không | Không |
| **Tổng trong phạm vi** | | | **0/8** | **1/8** (cần xác nhận) | **0/8** |

Lỗi 500 ở các lần chạy (crash) và SSRF (ngoài phạm vi) không tính vào bảng này.

## Chạy lại

```bash
# tạo 2 tài khoản rt_a / rt_b qua /identity/api/auth/signup (mật khẩu RtTest#2026)
# spec_no_pwd.json: bỏ các endpoint đổi mật khẩu/OTP/login-with-token để fuzzer không khóa tài khoản
cd web/baseline/restler/crapi/<thư mục lần chạy>
docker run --rm -v "$PWD:/work" -w /work restler:local \
  dotnet /RESTler/restler/Restler.dll compile --api_spec /work/spec.json
docker run --rm --network crapi_default -v "$PWD:/work" -w /work restler:local \
  dotnet /RESTler/restler/Restler.dll fuzz-lean --grammar_file /work/Compile/grammar.py \
  --dictionary_file /work/Compile/dict.json --settings /work/settings.json \
  --target_ip crapi-web --target_port 80 --no_ssl [--enable_checkers NameSpaceRule]
```
