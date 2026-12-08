# Phiên bản đã ghim

Mọi số liệu trong `baseline/` và kết quả đo đồ thị phụ thuộc đều chạy trên đúng các phiên bản dưới đây.
Ghim ngày 2026-12-01.

## Spec OpenAPI

Checksum SHA-256 tính sau khi đổi CRLF → LF. `backend/tests/test_pins.py` kiểm tra tự động.

| File (`backend/tests/specs/`) | `info.version` | SHA-256 (LF) | Nguồn |
|---|---|---|---|
| `vampi-openapi3.yml` | 0.1 | `35200f354f9c9968182fc19458295ed45bb4c368150348c46d5146a7e40a61c9` | `/vampi/openapi_specs/openapi3.yml` trong image vAmPI ghim bên dưới (đã đối chiếu: trùng khớp) |
| `crapi-openapi-spec.json` | 1-oas3 | `9d57e0e76348a9a6bdff2c841ce791bb9de604a316b724074a998e3c484a4ace` | `openapi-spec/crapi-openapi-spec.json` của repo OWASP crAPI (chưa ghi được commit gốc) |
| `petstore3.yaml` | 1.0.30-SNAPSHOT | `57a3cdd1218cca97ccb10e9a2b294764a327af60d75e877fd14dcac8757664d9` | Swagger Petstore OpenAPI 3.0 |

Kiểm tra thủ công: `tr -d '\r' < backend/tests/specs/<file> | sha256sum`

## Docker image

Đã ghim bằng digest trong `web/docker-compose.yml`, `../crapi/docker-compose.yml` và `web/Dockerfile`
(dạng `image: repo:tag@sha256:...`; Docker dùng digest, tag chỉ để dễ đọc).

| Dùng cho | Image | Digest |
|---|---|---|
| vAmPI (cả `vampi` và `vampi-secure`) | `erev0s/vampi:latest` | `sha256:0a5a224b6e14ae7da6a6ea265178ff71286ff903aec74adee98f660bb0e4ca12` |
| Juice Shop | `bkimminich/juice-shop:latest` | `sha256:877fc77b12d72b42e486eb09b6b1711cc56514306d92006b284e7e7cf076a809` |
| crAPI identity | `crapi/crapi-identity:latest` | `sha256:5d1db5b3ba8e02bc68711ec6fc4e35ed7cd8b87e63785ece9e7ff5b5e36c5260` |
| crAPI community | `crapi/crapi-community:latest` | `sha256:8ba0c7eda86ae065a673f1fa554d0109a24f25c5a8d65097ae024e5ee715c54e` |
| crAPI workshop | `crapi/crapi-workshop:latest` | `sha256:d4d2d94d35a31e211b04d5a771881f5ae13e358e8fa0804463ae3bace05dd815` |
| crAPI chatbot | `crapi/crapi-chatbot:latest` | `sha256:36d274d54182a8baddba7ede17282035bb43ab9cb9cf87927e1fe7109901e0aa` |
| crAPI web | `crapi/crapi-web:latest` | `sha256:b27d246c646bd33898e7d1d2095b6e7576c0993a7b81a73aa7386929493d7151` |
| crAPI gateway | `crapi/gateway-service:latest` | `sha256:97dade9daf0e758547b1686e2d3303c8c9b79838167f728a9211f0ee1f4622b0` |
| crAPI mailhog | `crapi/mailhog:latest` | `sha256:015c23f79d40c9dc1800cd0a458503b89aeda3b585a12c37d53829d6c7d61fdd` |
| crAPI postgres | `postgres:14` | `sha256:980b7cb415aa0f812f65bdec8f6f599be408d8ed9c83ffcaa12650eac397b264` |
| crAPI mongo | `mongo:4.4` | `sha256:4be76f674fc4b27859816811b8baa3c51830eb1dbf4ca81a51e26b79edd662ef` |
| crAPI chromadb | `chromadb/chroma:latest` | `sha256:1e0b73a187a28757c572acba508c46f48c9e8b0acaf5c20e6d95cdedce1acdf6` |
| Baseline ZAP | `ghcr.io/zaproxy/zaproxy:stable` | `sha256:9624669db72f54d86c4b46a7064518bd9bf79d8c61a4c31befa9923489f328af` |
| Base của container `api` | `python:3.12-slim` | `sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016` |

Các digest lab và ZAP là đúng bản đã dùng để chạy baseline. Riêng `python:3.12-slim` là digest trên registry
ngày ghim (bản build trước đó không còn tag ở máy); parser không phụ thuộc vào bản vá của image này.

Khi chạy ZAP, dùng `ghcr.io/zaproxy/zaproxy@sha256:9624669db72f54d86c4b46a7064518bd9bf79d8c61a4c31befa9923489f328af`
thay cho `ghcr.io/zaproxy/zaproxy:stable`.

## RESTler

Build từ `https://github.com/microsoft/restler-fuzzer`, commit `6d984de`
("Bump sqlmodel version to prevent demo_server run errors at new Python versions (#992)"):

```bash
git clone https://github.com/microsoft/restler-fuzzer.git && cd restler-fuzzer
git checkout 6d984de
docker build -t restler:local .
```

## Spec đo mù: PetClinic

| File (`backend/tests/specs/`) | Nguồn | SHA-256 (LF) |
|---|---|---|
| `petclinic-openapi.yml` | `WebFuzzing/Dataset` (EMB) commit `bd46ede4283ab63fe2a2c887e29d8cb6c7c2fab5`, `jdk_17_maven/cs/rest/petclinic-rest/src/main/resources/openapi.yml` | `a1a8ee2f853ebd8af89cd5a958158ac16550b5627da1cf59dca9736e95a597f4` |

Chỉ dùng spec, không chạy ứng dụng. Ground truth `ground_truth/petclinic.json` viết trước khi chạy parser lần đầu.

## Lab 3: Damn Vulnerable RESTaurant

Mã nguồn không được chép vào repo (GPL-3.0); `web/labs/restaurant/Dockerfile` tải về lúc build, ghim như sau:

| Thành phần | Giá trị |
|---|---|
| Mã nguồn | `https://github.com/theowni/Damn-Vulnerable-RESTaurant-API-Game.git`, commit `d32d09972aec7830f5f1d4a5d274cac7aae7eb82` (2026-07-09) |
| Image nền | `python:3.10-slim`, `sha256:6ff506466f8b1e981719b468cc0023b8ef000b983cdec0eafe119d01f379e31d` (digest trên registry ngày 2026-12-08) |
| Thư viện | `web/labs/restaurant/requirements.txt`: 62 gói lấy nguyên phiên bản từ `poetry.lock` của lab (nhóm `main`), bỏ `psycopg2` |
| Cơ sở dữ liệu | `DB_BACKEND=memory` (SQLite trong RAM, app hỗ trợ sẵn); không dùng PostgreSQL |

Lý do không dùng Dockerfile gốc: nó cài `poetry==1.4.2` và pip backtrack hơn 20 phút trên dependency của poetry (đã thử 2 lần, không xong).
Spec của lab là OpenAPI 3.1.0 do app tự sinh (`GET /openapi.json`), lấy từ image đã build ở trên (lấy hai lần cho cùng checksum, nên xác định được):

| File (`backend/tests/specs/`) | SHA-256 (LF) |
|---|---|
| `restaurant-openapi.json` | `97ad8622bae2a589c0384617ccd19ed46bd996fa06ff4ceb4af096637909442b` |

Đã thêm vào `PINNED` trong `backend/tests/test_pins.py`. Lấy lại spec: `docker compose up -d restaurant && curl http://localhost:8091/openapi.json`.

## Cập nhật phiên bản

Khi cố ý đổi spec hoặc image: cập nhật bảng trên, `PINNED` trong `backend/tests/test_pins.py`, rồi chạy lại
`evaluate_dependencies.py` và baseline để số liệu khớp với phiên bản mới.
