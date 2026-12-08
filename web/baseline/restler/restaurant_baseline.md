# Baseline RESTler trên RESTaurant (lab 3)

- Ngày chạy: 2026-12-08
- Công cụ: RESTler build từ `microsoft/restler-fuzzer` commit `6d984de`, image `restler:local`
- Mục tiêu: service `restaurant` (Damn Vulnerable RESTaurant, commit `d32d099`), `http://restaurant:8091` trong mạng `web_app`
- Spec: `restaurant/spec.json` = `backend/tests/specs/restaurant-openapi.json` bỏ `POST /reset-password` và
  `POST /reset-password/new-password` (để fuzzer không đổi mật khẩu tài khoản test; bài học từ crAPI)
- Tài khoản: `rt_rest_a`, `rt_rest_b` (Customer). `restaurant/get_token.py` tự đăng ký nếu chưa có, vì DB của lab nằm trong RAM
- Lab được khởi động lại (về dữ liệu ban đầu) trước mỗi lần chạy

## Các lần chạy

| Lần | Thư mục | Cấu hình | Độ phủ | Bug bucket |
|---|---|---|---|---|
| 1 | `restaurant/run1-fuzzlean/` | `fuzz-lean`, checker mặc định | 9/19 | 12: 10 lỗi 500, `InvalidDynamicObjectChecker_20x` x1, `LeakageRuleChecker_20x` x1 |
| 2 | `restaurant/run2-namespace/` | `fuzz-lean` + `NameSpaceRule`, `trigger_objects: ["orders", "profile", "menu", "update_role"]` (**có người hướng dẫn**) | 9/19 | 6: `NameSpaceRuleChecker_20x` x4, lỗi 500 x2 |

## Đánh giá bug (không tính lỗi 500)

| Lần | Bucket | Chuỗi gọi | Đánh giá |
|---|---|---|---|
| 1 | `InvalidDynamicObjectChecker_20x` | `POST /orders` (đơn 152) → `GET /orders/152?injected_query_string=123` trả 200 | **Báo giả**: vẫn là đơn của chính người tạo; FastAPI bỏ qua query string thừa |
| 1 | `LeakageRuleChecker_20x` | một request ghi lên `/profile` trả 500 nhưng vẫn có tác dụng | Lỗi độ bền trên tài khoản của chính mình, không phải lỗi phân quyền |
| 2 | `NameSpaceRuleChecker_20x_4` | user1: `POST /orders` → đơn 6 (`user_id` 7); user2: `GET /orders/6` → 200, nhận đơn của user 7 | **Đúng: R1 (BOLA)**. Khớp mã nguồn: endpoint không lọc theo người gọi. RESTler xâu chuỗi thật (id lấy từ response của `POST /orders`) |
| 2 | `NameSpaceRuleChecker_20x_1` | user2: `POST /orders` → 201 | Báo giả: tạo đơn của chính mình |
| 2 | `NameSpaceRuleChecker_20x_2` | user2: `GET /profile` → 200 | Báo giả: hồ sơ của chính người gọi |
| 2 | `NameSpaceRuleChecker_20x_3` | user2: `GET /menu` → 200 | Báo giả: menu công khai |

## Đối chiếu với lỗ hổng trong phạm vi

| ID | Endpoint | OWASP 2023 | RESTler (mặc định) | RESTler (+NameSpaceRule, có hướng dẫn) | ZAP |
|---|---|---|---|---|---|
| R1 | `GET /orders/{order_id}` | API1 BOLA | Không | **Có** | Không |
| R2 | `PUT /profile` (định danh ở body) | API1 BOLA | Không | Không | Không |
| R3 | `DELETE /menu/{item_id}` | API5 BFLA | Không | Không | Không |
| R4 | `PUT /users/update_role` | API5 BFLA | Không | Không | Không |
| R5 | `PATCH /profile` | API3 BOPLA | Không | Không | Không |
| **Tổng** | | | **0/5** | **1/5** (+3 báo giả) | **0/5** |

Vì sao R2–R5 không bị phát hiện:

- **R2**: định danh nằm trong body (`username`), không trong path; RESTler không nối được `username` với nguồn của nó
  (đồ thị phụ thuộc RESTler: 3/9, bỏ sót cả hai quan hệ `username`).
- **R3, R4 (BFLA)**: cần hai tài khoản **khác vai trò** (Customer và Employee/Chef); `NameSpaceRule` chỉ đổi người dùng,
  không đổi vai trò, và cả hai tài khoản test đều là Customer.
- **R5 (mass assignment)**: RESTler chỉ gửi thuộc tính có trong spec; `role` không có trong schema của `PATCH /profile`.

## Đồ thị phụ thuộc

Đo bằng `evaluate_restler_deps.py` trên `restaurant/Compile/dependencies.json`, cùng ground truth `restaurant.json`:

| Công cụ | Recall | Precision |
|---|---|---|
| RESTler | **3/9 = 33%** | 3/6 = 50% |
| Parser của đề tài, lần đo đầu (chưa tinh chỉnh) | 5/9 = 56% | 7/9 = 78% |
| Parser của đề tài, hiện tại | 9/9 | 13/15 |

## Chạy lại

```bash
cd web && docker compose restart restaurant
cd baseline/restler/restaurant/<thư mục lần chạy>
docker run --rm --network web_app -v "$PWD:/work" -w /work restler:local \
  dotnet /RESTler/restler/Restler.dll fuzz-lean --grammar_file /work/Compile/grammar.py \
  --dictionary_file /work/Compile/dict.json --settings /work/settings.json \
  --target_ip restaurant --target_port 8091 --no_ssl [--enable_checkers NameSpaceRule]
```
