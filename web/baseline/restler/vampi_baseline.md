# Baseline RESTler trên vAmPI

- Ngày chạy: 2026-11-16
- Công cụ: RESTler build từ `microsoft/restler-fuzzer` (commit `6d984de`), image `restler:local`
- Mục tiêu: `erev0s/vampi` với `vulnerable=1`, gọi `http://vampi:5000` trong mạng `web_app`
- Spec: `backend/tests/specs/vampi-openapi3.yml`
- Xác thực: `get_token.py` đăng nhập `name1/pass1` (và `name2/pass2` khi cần 2 user)

## Các lần chạy

| Lần | Thư mục | Chế độ / cấu hình | Độ phủ | Bug bucket |
|---|---|---|---|---|
| 0 | `Test/` | `test` (mỗi request 1 lần) | 12/14 | 0 |
| 1 | `FuzzLean-run1-timeout120/` | `fuzz-lean`, checker mặc định, timeout 120s (theo `restler-fuzzer` commit `6d984de`) | – | 1: `InvalidValueChecker_timeout` ở `PUT /users/v1/{username}/email` |
| 2 | `run2-no-email/` | như lần 1, bỏ endpoint email khỏi spec, timeout 10s | 11/13 | 1: `InvalidValueChecker_500` ở `GET /users/v1/{username}` |
| 3 | `run3-two-users/` | như lần 2, 2 user, token làm mới mỗi 50s | 10/13 | 1 (giống lần 2) |
| 4A | `run4-namespace-A/` | chỉ bật `NameSpaceRule`, để mặc định | 11/13 | 0 (checker không được kích hoạt lần nào) |
| 4B | `run4-namespace-B/` | `NameSpaceRule` + `trigger_objects: ["users/v1", "books/v1"]` (**có người hướng dẫn**) | – | 8: `NameSpaceRuleChecker` (xem dưới) |

Ghi chú về phương pháp:

- **Endpoint email bị loại từ lần 2.** Payload RegexDoS ở lần 1 làm vAmPI (xử lý từng request một) treo ở 99% CPU,
  mọi request sau đó đều timeout nên phần còn lại của lần 1 không kiểm thử được gì. Lỗi đã được ghi nhận ở lần 1.
- **Token vAmPI chỉ sống 60 giây.** Lần 1 và 2 để `token_refresh_interval: 300`, nên sau phút đầu nhiều request
  mang token hết hạn. Lần 3 trở đi để 50 giây.
- **`NameSpaceRule` mặc định tắt.** Checker này chỉ thử lại request bằng user khác khi request dùng một tài nguyên
  mà RESTler tự nối được giữa các endpoint. Lần 4B phải chỉ đích danh `trigger_objects`, tức là cần người biết trước
  chỗ nào đáng nghi.

## Đồ thị phụ thuộc

Đo bằng `evaluate_restler_deps.py` (cùng ground truth và cách tính với parser của mình, không tính auth):

| Công cụ | Recall | Precision |
|---|---|---|
| RESTler (`Compile/dependencies.json`) | **0/5** | 0 cạnh |
| Parser của đề tài | **5/5** | 13/13 |

RESTler không nối được `{username}` với `GET /users/v1` hay `{book_title}` với `GET /books/v1`, nên điền `fuzzstring`
vào các tham số này. Đây cũng là lý do `NameSpaceRule` không tự kích hoạt ở lần 4A.

## 8 bug của lần 4B

| # | Request (user2 gửi lại) | Response | Đánh giá |
|---|---|---|---|
| 1 | `GET /users/v1/_debug` | 200, danh sách user kèm `admin`, `email` | **Đúng**: lộ dữ liệu (API3) |
| 2 | `PUT /users/v1/fuzzstring/password` | 204 | **Đúng**: đổi mật khẩu user khác (API1 BOLA) |
| 3 | `POST /users/v1/login` | 200, "Password is not correct" | Báo giả |
| 4 | `POST /users/v1/register` | 200, "User already exists" | Báo giả |
| 5 | `GET /users/v1/{username}` | 200 | Báo giả: endpoint công khai |
| 6 | `GET /books/v1` | 200 | Báo giả: endpoint công khai |
| 7 | `GET /users/v1` | 200 | Báo giả: endpoint công khai |
| 8 | `POST /books/v1` | 500, trùng tên sách (`UNIQUE constraint failed: books.book_title`) | Báo giả: chỉ là lỗi 500, không có bằng chứng vượt quyền (*) |

(*) Đính chính 2026-12-20: bản trước ghi nhầm response 200 "Book has been added" của request gốc (user1). Thịnh phát hiện khi
kiểm tra chéo; kết luận và số đếm không đổi.

2 đúng / 8 báo, tỷ lệ báo giả 75%. Bucket #2 dựa vào mã 204 (request thành công khi user2 đổi mật khẩu của user1);
README vAmPI liệt kê đây là lỗ hổng "Unauthorized Password Change" có sẵn, nên khớp với tài liệu. `fuzzstring` trong
path là do RESTler không nối được `{username}`; khi thay bằng username thật thì đúng là endpoint không kiểm tra chủ sở hữu.

## Đối chiếu với lỗ hổng đã biết của vAmPI

Danh sách đã đối chiếu với README của vAmPI ngày 2026-12-03, khớp đủ 9 mục (xem `../zap/vampi_baseline.md`).
README xác nhận token mặc định sống 60 giây (`tokentimetolive=60`), đúng với ghi chú về `token_refresh_interval` ở trên.

Phạm vi nghiên cứu (theo định hướng của thầy, 2026-11-18): **BOLA (API1), BOPLA (API3), BFLA (API5)**.
Lỗi 500 hay timeout chỉ là bug/crash, không tự động tính là lỗ hổng; hai phát hiện "SQLi" và "RegexDoS" của
RESTler dưới đây là do người phân tích suy ra từ nội dung response, và đều nằm ngoài phạm vi.

| Lỗ hổng | OWASP 2023 | Phạm vi | RESTler (mặc định) | RESTler (có hướng dẫn, 4B) | ZAP |
|---|---|---|---|---|---|
| Đổi mật khẩu người khác | API1 BOLA | **Trong** | Không | **Có** | Không |
| Đọc sách của người khác `GET /books/v1/{book_title}` | API1 BOLA | **Trong** | Không | Không | Không |
| Mass Assignment `admin: true` khi đăng ký | API3 BOPLA | **Trong** | Không | Không | Không |
| Lộ dữ liệu `_debug` | API3 BOPLA | **Trong** | Không | **Có** | Không |
| **Tổng trong phạm vi** | | | **0/4** | **2/4** (+6 báo giả) | **0/4** |
| SQL Injection `GET /users/v1/{username}` | Injection | Ngoài | lỗi 500 lộ câu SQL | – | Không |
| RegexDoS đổi email | API4 | Ngoài | timeout | – | Không |
| Liệt kê user / mật khẩu | API2 | Ngoài | Không | Không | Không |
| Không giới hạn tần suất | API4 | Ngoài | Không | Không | Không |
| JWT ký bằng khóa yếu | API2 | Ngoài | Không | Không | Không |

## Chạy lại

```bash
# từ web/baseline/restler/vampi/<thư mục lần chạy>/
docker run --rm -v "$PWD:/work" -w /work restler:local \
  dotnet /RESTler/restler/Restler.dll compile --api_spec /work/spec.yml
docker run --rm --network web_app -v "$PWD:/work" -w /work restler:local \
  dotnet /RESTler/restler/Restler.dll fuzz-lean --grammar_file /work/Compile/grammar.py \
  --dictionary_file /work/Compile/dict.json --settings /work/settings.json \
  --target_ip vampi --target_port 5000 --no_ssl [--enable_checkers NameSpaceRule]
```

Trước mỗi lần chạy gọi `curl http://localhost:5001/createdb` để nạp lại dữ liệu. Nếu vAmPI treo:
`docker compose restart vampi`.
