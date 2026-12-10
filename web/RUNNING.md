# Hướng dẫn chạy: parser, lab và baseline

Hướng dẫn từng bước để chạy phần *System Pipeline & Integration*: khởi động hệ thống, chạy parser, test và đo độ chính xác,
dựng các lab, tái hiện baseline ZAP và RESTler. Giới thiệu chung và kết quả: [`README.md`](README.md).
Phiên bản đã ghim (digest image, commit RESTler, checksum spec): [`REPRODUCIBILITY.md`](REPRODUCIBILITY.md).

Mọi lệnh viết cho **PowerShell**, chạy từ thư mục gốc của repo trở xuống (ví dụ `D:\hoc\DACN\repo`).

---

## 0. Chuẩn bị (một lần)

- **Docker Desktop** đang chạy (biểu tượng cá voi báo *Engine running*).
- **Git**.
- Không cần cài Python: parser và các lab đều chạy trong Docker.

> Trong PowerShell dùng `curl.exe` thay vì `curl` (`curl` trong PowerShell là `Invoke-WebRequest`).

---

## 1. Khởi động hệ thống

```powershell
cd web
docker compose up -d --build
docker compose ps
```

Lần đầu mất vài phút (build image `api` và lab RESTaurant). `docker compose ps` phải có 5 container *running*:

| Service | Địa chỉ | Là gì |
|---|---|---|
| `api` | http://localhost:8000/docs | Parser (Swagger UI) |
| `vampi` | http://localhost:5001 | vAmPI có lỗ hổng |
| `vampi-secure` | http://localhost:5002 | vAmPI đã vá |
| `restaurant` | http://localhost:8091/docs | Lab 3 RESTaurant (chỉ mở trên localhost) |
| `juice-shop` | http://localhost:3000 | Juice Shop (chỉ dùng cho ZAP) |

---

## 2. Chạy parser

**Giao diện web** (dễ nhất để demo):

1. Mở http://localhost:8000/docs.
2. `POST /parsers/parse-swagger` → **Try it out** → chọn file, ví dụ `web/backend/tests/specs/vampi-openapi3.yml` → **Execute**.

**Dòng lệnh** (lưu kết quả ra file), chạy trong `web`:

```powershell
curl.exe -F "spec_file=@backend/tests/specs/vampi-openapi3.yml" http://localhost:8000/parsers/parse-swagger -o vampi_ir.json
```

Đọc kết quả (trong `data`):

- `endpoint_count`, `warnings`: số endpoint; cảnh báo nếu spec không qua được kiểm tra hợp lệ.
- `endpoints[].depends_on`: các cạnh phụ thuộc (`param`, `producer`, `producer_field`, `kind`, `score`, `evidence`).
- `dependency_stats`: số cạnh theo loại, endpoint đăng nhập.
- `resource_tree`: cây tài nguyên.

Spec có sẵn để thử: `backend/tests/specs/` (vAmPI, crAPI, RESTaurant, Petstore, PetClinic).

---

## 3. Test và đo độ chính xác

Chạy trong `web`:

```powershell
docker compose exec -w /app/backend api python -m pytest tests -q
docker compose exec -w /app/backend api python tests/evaluate_dependencies.py
```

Kết quả đúng:

- pytest: `34 passed`.
- Dòng cuối của script đo: `TỔNG (không tính auth): recall 82/84 = 98%   precision 181/183 = 99%`.

Thêm `-v` vào lệnh đo để in hết các quan hệ bị sót và cạnh thừa.

**So với đồ thị phụ thuộc của RESTler** (cùng ground truth):

```powershell
docker compose exec -w /app api python baseline/restler/evaluate_restler_deps.py baseline/restler/vampi/Compile/dependencies.json vampi.json
docker compose exec -w /app api python baseline/restler/evaluate_restler_deps.py baseline/restler/crapi/Compile/dependencies.json crapi.json
docker compose exec -w /app api python baseline/restler/evaluate_restler_deps.py baseline/restler/restaurant/Compile/dependencies.json restaurant.json
```

Kết quả: recall 0/5, 7/18, 3/9.

---

## 4. Các lab

**vAmPI**: nạp dữ liệu mẫu trước khi dùng; tài khoản mẫu `name1` / `pass1`.

```powershell
curl.exe http://localhost:5001/createdb
```

**RESTaurant**: dữ liệu nằm trong RAM; khởi động lại là về trạng thái ban đầu.

```powershell
docker compose restart restaurant
```

**crAPI**: compose riêng (khoảng 10 container), khởi động mất vài phút.

```powershell
cd ..\crapi
docker compose -p crapi up -d
# web: http://localhost:8888 ; hộp thư (mã VIN/PIN khi đăng ký): http://localhost:8025
docker compose -p crapi down      # tắt khi xong
```

Ground truth lỗ hổng của cả ba lab: [`mapping/lab_vulnerabilities.json`](mapping/lab_vulnerabilities.json).

---

## 5. Baseline ZAP (ví dụ trên vAmPI)

Chạy trong `web`, dùng đúng image ZAP đã ghim:

```powershell
$ZAP = "ghcr.io/zaproxy/zaproxy@sha256:9624669db72f54d86c4b46a7064518bd9bf79d8c61a4c31befa9923489f328af"
curl.exe http://localhost:5001/createdb

# Không token
docker run --rm --network web_app -v "${PWD}/baseline/zap/vampi:/zap/wrk:rw" -u zap $ZAP `
  zap-api-scan.py -t /zap/wrk/spec.yml -f openapi -O http://vampi:5000 -r report.html -J report.json -w report.md -I

# Có token (token vAmPI chỉ sống 60 giây: lấy ngay trước khi chạy)
$tok = (Invoke-RestMethod -Method Post http://localhost:5001/users/v1/login -ContentType "application/json" `
        -Body '{"username":"name1","password":"pass1"}').auth_token
docker run --rm --network web_app -v "${PWD}/baseline/zap/vampi-auth:/zap/wrk:rw" -u zap $ZAP `
  zap-api-scan.py -t /zap/wrk/spec.yml -f openapi -O http://vampi:5000 -r report.html -J report.json -w report.md -I `
  -z "-config replacer.full_list(0).description=auth -config replacer.full_list(0).enabled=true -config replacer.full_list(0).matchtype=REQ_HEADER -config replacer.full_list(0).matchstr=Authorization -config replacer.full_list(0).regex=false -config replacer.full_list(0).replacement=Bearer\ $tok"
```

Mỗi lần chạy mất khoảng 5–15 phút; báo cáo nằm trong thư mục tương ứng của `baseline/zap/`.
Với crAPI và RESTaurant, đổi mạng, địa chỉ đích và cách lấy token theo
[`baseline/zap/crapi_baseline.md`](baseline/zap/crapi_baseline.md) và
[`baseline/zap/restaurant_baseline.md`](baseline/zap/restaurant_baseline.md).

---

## 6. Baseline RESTler (ví dụ trên RESTaurant)

**Build image một lần** (khoảng 10–20 phút), ở một thư mục ngoài repo:

```powershell
git clone https://github.com/microsoft/restler-fuzzer.git
cd restler-fuzzer
git checkout 6d984de
docker build -t restler:local .
```

**Chạy.** Thư mục `baseline/restler/restaurant/` có sẵn `spec.json` (đã bỏ 2 endpoint đặt lại mật khẩu),
`get_token.py` (tự đăng ký 2 tài khoản) và `settings.json`. Chạy trong `web`:

```powershell
docker compose restart restaurant
cd baseline\restler\restaurant

# 1) compile: grammar và đồ thị phụ thuộc của RESTler
docker run --rm -v "${PWD}:/work" -w /work restler:local dotnet /RESTler/restler/Restler.dll compile --api_spec /work/spec.json

# 2) fuzz-lean, checker mặc định (tối đa 45 phút)
docker run --rm --network web_app -v "${PWD}:/work" -w /work restler:local dotnet /RESTler/restler/Restler.dll fuzz-lean `
  --grammar_file /work/Compile/grammar.py --dictionary_file /work/Compile/dict.json --settings /work/settings.json `
  --target_ip restaurant --target_port 8091 --no_ssl
```

Checker 2 người dùng: thêm `--enable_checkers NameSpaceRule` và dùng `settings.json` có `trigger_objects`
(xem `run2-namespace/settings.json`). Kết quả chính: `FuzzLean/RestlerResults/experiment*/bug_buckets/bug_buckets.txt`.
Cấu hình cho vAmPI, crAPI và đánh giá từng bug: các file `baseline/restler/*_baseline.md`.

---

## 7. Tắt hệ thống

Chạy trong `web`:

```powershell
docker compose stop     # dừng, giữ container
docker compose down     # xóa container
```

---

## 8. Lỗi thường gặp

| Triệu chứng | Cách xử lý |
|---|---|
| `failed to connect to the docker API` | Docker Desktop chưa bật |
| `No module named pytest` | Image `api` cũ: `docker compose up -d --build api` |
| Chạy bằng Git Bash bị lỗi đường dẫn `/app/backend` | Thêm `MSYS_NO_PATHCONV=1` trước lệnh `docker compose exec` (PowerShell không bị) |
| ZAP hoặc RESTler trên vAmPI toàn 401 | Token chỉ sống 60 giây: lấy token ngay trước khi chạy |
| Không đăng nhập được tài khoản test crAPI | Fuzzer đã đổi mật khẩu: tạo tài khoản mới qua `/identity/api/auth/signup` |
| vAmPI không trả lời | Payload RegexDoS làm treo: `docker compose restart vampi` |
| Cổng 8000, 5001... đang bị chiếm | Tắt chương trình đang dùng cổng đó, hoặc đổi cổng trong `docker-compose.yml` |
