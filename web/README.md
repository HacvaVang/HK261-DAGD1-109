# Web – Backend parser và môi trường Lab

Phần **System Pipeline & Integration** của đề tài *AI-Assisted API Vulnerability Scanner*.
Hiện gồm:

- **Parser** (FastAPI): đọc đặc tả OpenAPI/Swagger, chuẩn hóa sang dữ liệu trung gian, trích xuất
  **đồ thị phụ thuộc** giữa các endpoint và **Resource Tree**. Đây là đầu vào cho phần prompt / sinh kịch bản.
- **Lab**: các ứng dụng có lỗ hổng chạy bằng Docker (vAmPI, crAPI, RESTaurant, Juice Shop).
- **Baseline**: kết quả quét bằng OWASP ZAP trên các lab, để so sánh với hệ thống sau này.

Chưa có: gọi LLM, sinh payload, thực thi request lên lab, feedback loop, báo cáo (xem [Tình trạng](#tình-trạng)).

**Phạm vi nghiên cứu** (theo định hướng của thầy, 2026-11-18):

- Chỉ RESTful API có đặc tả OpenAPI / Swagger. Không làm GraphQL, gRPC, WebSocket.
- **Trong phạm vi:** BOLA (API1), BOPLA (API3), BFLA (API5): lỗ hổng phân quyền cần hiểu ngữ nghĩa tham số
  và xâu chuỗi từ hai lời gọi trở lên. Các loại OWASP API Top 10 khác **ngoài phạm vi**.
- Lỗi 500 Internal Server Error chỉ là bug (crash), không tự động tính là lỗ hổng.
- Lab bắt buộc: crAPI và vAmPI. Lab thứ ba thay DVGA: Damn Vulnerable RESTaurant (REST, OpenAPI spec chuẩn, ground truth từ mã nguồn).

Spec và Docker image đều được ghim phiên bản để kết quả tái lập được: xem [`REPRODUCIBILITY.md`](REPRODUCIBILITY.md).
Hướng dẫn chạy từng bước (parser, test, lab, baseline): [`RUNNING.md`](RUNNING.md).

## Cấu trúc

```
web/
├── docker-compose.yml        # api (parser) + các lab vAmPI, Juice Shop (image ghim theo digest)
├── REPRODUCIBILITY.md        # phiên bản spec, image, RESTler đã ghim
├── labs/restaurant/          # Dockerfile + requirements ghim cho lab 3 (mã nguồn lab được tải về lúc build)
├── mapping/                  # ánh xạ OWASP → MITRE ATT&CK, ground truth lỗ hổng, chuẩn đo TP/FP
├── Dockerfile, requirements.txt
├── backend/
│   ├── main.py               # FastAPI app
│   ├── api/parsers_api.py    # POST /parsers/parse-swagger
│   ├── service/              # bắt lỗi, đóng gói ParseResponse
│   ├── parser/
│   │   ├── loader.py         # đọc YAML/JSON, nhận diện phiên bản spec
│   │   ├── extractors/       # trích endpoint, tham số, body, response, auth; đơn giản hóa schema ($ref, allOf...)
│   │   ├── graph/
│   │   │   ├── dependency_graph.py   # đồ thị phụ thuộc
│   │   │   └── resource_tree.py      # cây tài nguyên
│   │   ├── models.py         # Pydantic model của dữ liệu trung gian
│   │   └── pipeline.py       # ghép các bước trên
│   └── tests/
│       ├── test_endpoint_extractor.py   # pytest
│       ├── test_pins.py                 # kiểm tra checksum spec đã ghim
│       ├── test_resource_tree.py        # test hồi quy luật gán nhãn của cây
│       ├── evaluate_dependencies.py     # đo recall/precision của đồ thị phụ thuộc
│       ├── specs/                       # spec crAPI, vAmPI, Petstore v3
│       └── ground_truth/                # quan hệ phụ thuộc viết tay cho từng app
└── baseline/zap/             # báo cáo ZAP và bảng đối chiếu
```

crAPI có file compose riêng ở `../crapi/docker-compose.yml` vì gồm khoảng 10 container.

## Chạy

Cần Docker Desktop. Chạy từ thư mục `web/`:

```bash
docker compose up -d --build      # api ở :8000, vAmPI ở :5001/:5002, Juice Shop ở :3000
```

Code trong `backend/` được mount vào container và tự reload khi sửa, không cần build lại.

Kiểm tra: mở http://localhost:8000/docs (Swagger UI của FastAPI).

> Trên Git Bash (Windows), thêm `MSYS_NO_PATHCONV=1` trước các lệnh `docker compose exec -w /app/backend ...`,
> nếu không đường dẫn `/app/backend` sẽ bị đổi thành đường dẫn Windows. PowerShell không cần.

## API

### `POST /parsers/parse-swagger`

Gửi file spec dạng `multipart/form-data`, field `spec_file`. Nhận `.yaml`, `.yml`, `.json`, tối đa 5MB.
Hỗ trợ Swagger 2.0 và OpenAPI 3.x.

```bash
curl -F "spec_file=@backend/tests/specs/vampi-openapi3.yml" http://localhost:8000/parsers/parse-swagger
```

Kết quả (rút gọn):

```json
{
  "status": "success",
  "data": {
    "spec_version": "3.0.1",
    "title": "VAmPI",
    "endpoint_count": 14,
    "warnings": [],
    "dependency_stats": { "edges": 19, "by_kind": {"resource_id": 13, "auth_token": 6},
                          "login_endpoint": "POST /users/v1/login" },
    "resource_tree": { "root": { ... }, "stats": { ... } },
    "endpoints": [ ... ]
  }
}
```

Lỗi spec (không đọc được, sai định dạng) trả `"status": "error"` kèm `message`.

Spec đọc được nhưng không qua kiểm tra hợp lệ (`openapi-spec-validator`) vẫn được parse từ bản đọc thô, nhưng
`warnings` sẽ ghi lý do: kết quả của spec đó cần xem lại. Spec crAPI, vAmPI, Petstore đều không có cảnh báo.

### Dữ liệu trung gian

**Mỗi endpoint** (`endpoints[]`):

| Trường | Nội dung |
|---|---|
| `endpoint_id` | `"METHOD path"`, ví dụ `"GET /users/v1/{username}"` |
| `summary`, `description` | mô tả nghiệp vụ của operation, giữ nguyên từ spec (`null` nếu không có) |
| `auth_required`, `auth_schemes` | có cần xác thực không, dùng scheme nào |
| `path_params`, `query_params`, `header_params` | tên, `description`, kiểu, bắt buộc, ràng buộc (`enum`, `minimum`, `pattern`...). `type_inferred: true` nếu spec không khai báo kiểu |
| `request_body`, `responses` | `description`, content type và JSON schema đã đơn giản hóa (giải `$ref`, gộp `allOf`). Thuộc tính có `readOnly`/`writeOnly` trong spec được ghi thành `read_only`/`write_only` |
| `depends_on` | danh sách cạnh phụ thuộc: tham số nào lấy giá trị từ endpoint nào |

**Mỗi cạnh phụ thuộc** (`depends_on[]`):

| Trường | Nội dung |
|---|---|
| `param`, `location` | tham số cần giá trị (`path` / `query` / `body` / `header`) |
| `producer`, `producer_field` | endpoint cung cấp giá trị, và field trong response của nó |
| `kind` | `resource_id` (id lấy từ response), `path_structure` (suy từ cấu trúc path, khi spec không mô tả response), `auth_token` (token từ endpoint đăng nhập) |
| `confidence`, `score`, `evidence` | độ tin cậy và lý do, để kiểm tra lại |

Ví dụ: `PUT /users/v1/{username}/password` có `username` lấy từ `GET /users/v1`, và `Authorization`
lấy từ `POST /users/v1/login`. Đây chính là chuỗi gọi cần cho một kịch bản BOLA.

**Resource Tree** (`resource_tree.root`): cây theo path, mỗi node có:

| Trường | Nội dung |
|---|---|
| `kind` | `namespace` (tiền tố như `/identity/api/v2`), `collection` (`/pet`), `item` (`/pet/{petId}`), `action` (`/pet/findByStatus`, `/vehicle/add_vehicle`) |
| `resource` | tên tài nguyên, số ít |
| `operations` | các endpoint trên node, mỗi cái có nhãn `list` / `create` / `read` / `update` / `delete` / `action` và `auth_required` |
| `id_sources` | (chỉ node `item`) những endpoint cung cấp giá trị id, lấy từ đồ thị phụ thuộc |

`resource_tree.stats.items_without_id_source` liệt kê các node item chưa tìm được nguồn id.

Có thể in cây dạng text để xem nhanh:

```python
from parser.graph.resource_tree import render_text
print(render_text(result.resource_tree.model_dump()))
```

```
pet  [collection pet]  POST:create*, PUT:update*
  findByStatus  [action pet]  GET:list*
  {petId}  [item pet]  DELETE:delete*, GET:read*, POST:update*  id<- GET /pet/findByStatus | GET /pet/findByTags | POST /pet
```

(`*` = cần xác thực)

## Test và đo độ chính xác

```bash
docker compose exec -w /app/backend api python -m pytest tests -v
docker compose exec -w /app/backend api python tests/evaluate_dependencies.py      # thêm -v để in hết cạnh thừa
docker compose exec -w /app/backend api python tests/evaluate_resource_tree.py
```

Kết quả hiện tại: **45 test pass** (gồm 6 test trong `test_pins.py` kiểm tra checksum spec, 6 test trong
`test_operation_coverage.py` đối chiếu từng cặp phương thức và đường dẫn giữa spec và IR, 11 test trong
`test_dependency_rules.py` cho các quy tắc bên dưới, 4 test trong `test_resource_tree.py`). Đồ thị phụ thuộc so với ground truth viết tay (không tính auth):

| App | Recall | Precision |
|---|---|---|
| crAPI | 18/18 | 38/38 |
| vAmPI | 5/5 | 13/13 |
| FastAPI-old | 13/13 | 13/13 |
| Petstore | 10/10 | 25/25 |
| RESTaurant (lab 3) | 9/9 | 13/15 = 87% |
| PetClinic | 27/29 = 93% | 79/79 |
| **Tổng 6 spec** | **82/84 = 98%** | **181/183 = 99%** |

### Resource Tree

Ground truth: `tests/ground_truth/resource_tree/*.json`, mỗi operation có nhãn thao tác (list, create, read, update, delete, action)
và tên tài nguyên chấp nhận được; viết chỉ từ đặc tả, không nhìn đầu ra của cây. Conduit (RealWorld, `specs/conduit-openapi.yml`)
là đặc tả mù: ground truth viết xong ngày 2026-12-15 trước khi chạy parser lần nào. Số liệu dưới đây là **lần chạy đầu, chưa sửa luật**:

| Spec | Nhãn thao tác | Tên tài nguyên |
|---|---|---|
| vAmPI | 11/14 = 79% | 9/11 = 82% |
| RESTaurant | 12/21 = 57% | 14/15 = 93% |
| crAPI | 39/44 = 89% | 33/34 = 97% |
| **Tổng 3 lab** | **62/79 = 78%** | **56/60 = 93%** |
| **Conduit (mù)** | **18/19 = 95%** | **17/18 = 94%** |

Lỗi chính: GET trên đường dẫn không có tham số nhưng trả về một đối tượng (`/me`, `/profile`, `/user`, `dashboard`)
bị gán `list` thay vì `read` (8/18 lỗi nhãn); luồng xác thực bằng POST (`/token`, `/reset-password`) bị gán `create`/`update`.

**Sửa luật (2026-12-15).** GET không có động từ trên collection/namespace giờ xét response 2xx: là đối tượng thì `read`;
mảng, hoặc đối tượng bọc mảng ở tầng đầu (`{"articles": [...]}`), thì `list`; không có schema thì giữ `list`.
Luật được khóa bằng `tests/test_resource_tree.py`. Đo lại:

| Spec | Nhãn thao tác | Tên tài nguyên |
|---|---|---|
| vAmPI | 12/14 = 86% | 9/11 = 82% |
| RESTaurant | 15/21 = 71% | 14/15 = 93% |
| crAPI | 42/44 = 95% | 33/34 = 97% |
| **Tổng 3 lab** | **69/79 = 87%** | **56/60 = 93%** |
| Conduit (không còn mù) | 19/19 | 17/18 |

Số đo mù của Conduit vẫn là 18/19 (lần đầu); 19/19 sau khi sửa không có giá trị kiểm chứng.
Đồ thị phụ thuộc không đổi (recall 82/84, precision 181/183). Còn lại 10 lỗi nhãn: chủ yếu luồng xác thực/nghiệp vụ bằng POST
(`/token`, `/reset-password`, `apply_coupon`) nên là `action`, và `GET /`, `/createdb`, `/healthcheck` (tiện ích, không phải tài nguyên).

### IR của ba lab cho khối LLM

`web/ir/<lab>/<lab>.json` là IR của vAmPI, crAPI và RESTaurant, xuất bằng `python export_ir.py` (chạy từ `backend/`).
`dependency_stats` trong các file này có dạng `{"edges": [...], "stats": {...}}` mà `prompt_architecture` và `scenarization` đang đọc;
response của API chỉ có số cạnh, nên không đưa thẳng response của API vào hai khối đó.

### Các lần đo mù

Số có giá trị kiểm chứng là lần chạy **đầu tiên** trên spec chưa từng thấy, trước mọi chỉnh sửa:

| Spec | Ngày | Ground truth viết trước khi chạy? | Recall | Precision |
|---|---|---|---|---|
| Petstore 3 | 2026-11 | có | 10/10 | 23/32 = 72% |
| RESTaurant | 2026-12-08 | không (viết sau khi đã thấy một phần output) | 5/9 = 56% | 7/9 = 78% |
| **PetClinic** | 2026-12-08 | **có** | **27/29 = 93%** | **67/109 = 61%** |

Trên PetClinic, recall vượt KPI 85% ngay lần đầu, nhưng precision thấp: 42 cạnh thừa thuộc 4 nhóm, đều đã sửa bằng quy tắc chung
(sau sửa: precision 79/79, recall giữ 27/29):

| Nhóm | Cạnh thừa | Quy tắc sửa |
|---|---|---|
| Response của DELETE (đối tượng vừa xóa) bị coi là nguồn | 14 | DELETE không bao giờ là nguồn |
| Phần tử mảng nhúng trong response của POST/PUT (`POST /owners` → `pets[].id`) | 13 (+11 lộ ra sau bước giữa) | Mảng nhúng trong response của thao tác ghi không phải nguồn (mảng rỗng khi vừa tạo, hoặc là input trả lại); đối tượng nhúng đơn lẻ như `author.vehicleid` của crAPI vẫn là nguồn |
| Khóa ngoại `content[].ownerId` ở `/v2/pets` | 7 | `/v2/pets` và `/pets` là cùng collection khi xét quy tắc "giá trị được trả lại" |
| `petTypeId` (`pet_type`) khớp nhầm id của pet | 6 | **Lỗi do quy tắc danh từ ghép thêm cho RESTaurant**: chỉ tách khi đuôi là từ chung (`item`, `entry`...), `pet_type` giữ nguyên |

Bước giữa của lần sửa từng làm crAPI tụt từ 38/38 xuống 36/37 (loại cả `author.vehicleid`), đã thu hẹp lại; mỗi lỗi đều có test hồi quy.
Hai quan hệ vẫn bị sót là `type.id` trong body (`PetFields.type`): tên trần `id` không đủ thông tin, để nguyên.

### RESTaurant: trước và sau khi sửa parser

RESTaurant là spec đầu tiên parser chạy mà chưa tinh chỉnh. **Lần đo đầu (2026-12-08, trước khi sửa): recall 5/9 = 56%,
precision 7/9 = 78%.** Bốn nguyên nhân, cả bốn đã sửa bằng quy tắc chung (không viết riêng cho lab này):

| Lỗi | Quy tắc sửa trong `graph/dependency_graph.py` |
|---|---|
| `POST /orders` `menu_item_id` ← `GET /menu` bị sót | Danh từ ghép: `menu_item` khớp khi từ đầu (`menu`) nằm trong path producer |
| `PUT /profile`, `PUT /users/update_role` `username` bị sót | `username` trong body của PUT/PATCH/DELETE là tham chiếu tới tài khoản có sẵn (với register/login vẫn là dữ liệu người dùng gõ) |
| `POST /apply-referral` `referral_code` ← `GET /referral-code` bị sót | Hậu tố tham chiếu ngoài `id`: `referral_code` khớp field `code` của endpoint có path nói về `referral` |
| 2 cạnh thừa `menu_item_id` ← `GET /orders`, `GET /orders/{order_id}` | Quy tắc "giá trị được trả lại" xét cả field cấp 1 của body (`items[].menu_item_id`) |

Kèm theo: thao tác sửa (PUT/PATCH) nhận X trong body thì không phải nguồn của X. Lần thử đầu áp dụng cả cho POST và làm
**mất 3 cạnh đúng của Petstore** (`POST /user/createWithList` tạo tài khoản với username do client chọn, nên vẫn là nguồn);
đã thu hẹp về PUT/PATCH và có test hồi quy riêng cho ca này.

**Sau khi sửa: recall 9/9, precision 13/15.** Hai cạnh còn bị tính thừa là `username` ← `PATCH /profile`. Response của
`PATCH /profile` là hồ sơ của chính người gọi (cùng kiểu với `GET /profile`, vốn được chấp nhận), nên có thể ground truth
thiếu. Ground truth **không** được sửa sau khi đã thấy kết quả, nên giữ nguyên là cạnh thừa.

Lưu ý khi báo cáo:

- Sau khi sửa, RESTaurant **không còn là phép đo mù**. Con số có giá trị kiểm chứng là lần đo đầu (56%).
- Đối chứng âm: spec DVAPI (`payatu/DVAPI` commit `bde30d2`, không có quan hệ producer-consumer nào) cho **0 cạnh
  `resource_id` cả trước và sau khi sửa**, nên các quy tắc mới không sinh cạnh giả trên spec đó.
- Cần một spec chưa từng thấy có ground truth (ví dụ một service trong bộ ISSTA 2022) để đo lại một cách mù.

Phụ thuộc xác thực đo riêng (mọi endpoint cần auth trỏ đúng về endpoint đăng nhập) vì quá dễ, gộp vào sẽ làm
đẹp số liệu.

Ground truth crAPI được rà lại ngày 2026-12-01 theo các challenge trong phạm vi (BOLA, BOPLA, BFLA): thêm
`POST .../posts/{postId}/comment` làm producer của `vehicleId` (response có `author.vehicleid`) và
`POST /workshop/api/merchant/contact_mechanic` làm producer của `report_id` (response có `report_link ...?report_id=`).
Mục `out_of_band` ghi các giá trị không lấy được từ API (`vin`, `pincode` của `add_vehicle` nằm trong email), không
tính vào recall/precision.

Ground truth nằm ở `backend/tests/ground_truth/*.json`, mỗi quan hệ ghi `consumer`, `param` và danh sách
`accepted_producers`. Muốn thêm app mới: thêm spec vào `tests/specs/`, viết file ground truth, thêm tên file vào
cuối `evaluate_dependencies.py`.

## Lab

| Lab | Cách chạy | Địa chỉ | Ghi chú |
|---|---|---|---|
| vAmPI (có lỗ hổng) | `web/docker-compose.yml`, service `vampi` | http://localhost:5001 | gọi `/createdb` để nạp dữ liệu mẫu; user `name1` / `pass1` |
| vAmPI (đã vá) | service `vampi-secure` | http://localhost:5002 | dùng để đo cảnh báo giả |
| Juice Shop | service `juice-shop` | http://localhost:3000 | spec chỉ phủ vài endpoint B2B (`/api-docs`) |
| crAPI | `cd ../crapi && docker compose -p crapi up -d` | http://localhost:8888, mail: http://localhost:8025 | khởi động mất vài phút; tắt bằng `docker compose -p crapi down` |
| RESTaurant (lab 3) | `web/docker-compose.yml`, service `restaurant` | http://localhost:8091 (chỉ localhost), spec ở `/openapi.json` | build từ commit đã ghim, DB trong RAM nên mỗi lần khởi động lại là về dữ liệu ban đầu; chi tiết trong [`labs/restaurant/Dockerfile`](labs/restaurant/Dockerfile) |

Lab thứ ba thay DVGA (GraphQL) là **Damn Vulnerable RESTaurant**: REST, spec OpenAPI 3.1 tự sinh, có chuỗi
producer-consumer thật (7 cạnh `resource_id` trên spec) và lỗ hổng BOLA, BOPLA, BFLA kiểm chứng được từ mã nguồn.
DVAPI bị loại vì spec của nó cho 0 cạnh `resource_id` (chỉ có phụ thuộc xác thực). Juice Shop chỉ dùng cho baseline ZAP vì
spec chỉ phủ vài endpoint B2B. Ground truth lỗ hổng của cả 3 lab: [`mapping/lab_vulnerabilities.json`](mapping/lab_vulnerabilities.json).

## Baseline OWASP ZAP

Quét bằng `zap-api-scan.py` theo spec, mỗi lab chạy hai lần: không xác thực và có token.
Báo cáo HTML/JSON/MD trong `baseline/zap/<lab>/`, bảng đối chiếu trong:

- [`baseline/zap/vampi_baseline.md`](baseline/zap/vampi_baseline.md): trong phạm vi **0/4** (ngoài phạm vi 0/5)
- [`baseline/zap/crapi_baseline.md`](baseline/zap/crapi_baseline.md): trong phạm vi **0/8** (ngoài phạm vi 1/7: SSRF),
  kèm 2 cảnh báo SQLi nghi là báo giả
- [`baseline/zap/restaurant_baseline.md`](baseline/zap/restaurant_baseline.md): trong phạm vi **0/5**, kèm 3 cảnh báo
  SQLi là báo giả (đối chiếu mã nguồn: các endpoint đó dùng ORM, dấu hiệu chỉ là lỗi 500)

ZAP không phát hiện được lỗ hổng BOLA, BFLA hay BOPLA nào ở cả ba lab (0/17).

## Baseline RESTler

Build image từ `microsoft/restler-fuzzer`, chạy `compile` → `test` → `fuzz-lean`. Chi tiết từng lần chạy, cấu hình
và đánh giá từng bug: [`baseline/restler/vampi_baseline.md`](baseline/restler/vampi_baseline.md),
[`baseline/restler/crapi_baseline.md`](baseline/restler/crapi_baseline.md).

- vAmPI, checker mặc định: trong phạm vi **0/4**. Hai bug RESTler báo (lỗi 500 ở `GET /users/v1/{username}`,
  timeout ở đổi email) là dấu hiệu của SQLi và RegexDoS, đều ngoài phạm vi
- vAmPI, có chỉ đích danh `trigger_objects` cho checker 2 user: trong phạm vi **2/4** (đổi mật khẩu người khác,
  `_debug`), kèm 6 báo giả
- crAPI, checker mặc định: trong phạm vi **0/8** (3 bug đều là lỗi 500, ngoài phạm vi)
- crAPI, có chỉ đích danh `trigger_objects` cho checker 2 user: trong phạm vi **1/8** (BOLA `mechanic_report`:
  tài khoản mới đọc được report của user khác), kèm 5 báo giả (endpoint list theo user) và 4 lỗi 500
- Đồ thị phụ thuộc RESTler tự suy ra: recall **0/5** trên vAmPI, **7/18** trên crAPI (parser của đề tài: 5/5, 18/18)

So sánh đồ thị phụ thuộc: `python baseline/restler/evaluate_restler_deps.py <dependencies.json> <ground_truth>.json`
(chạy trong container `api`, từ `/app`).

## Tình trạng

| Việc (theo mô tả đề tài) | Tình trạng |
|---|---|
| Parser Swagger 2.0 / OpenAPI 3.x, dữ liệu trung gian, ràng buộc, xác thực | Xong |
| Đồ thị phụ thuộc (KPI > 85%) | Recall 98% / precision 99% trên 6 spec. Đo mù trên PetClinic: recall 93%, precision 61% trước sửa |
| Resource Tree | Xong; nhãn thao tác 95% trên đặc tả mù Conduit (lần đầu); 3 lab: 78% lần đầu, 87% sau khi sửa luật GET đơn thể |
| Lab vAmPI, crAPI, Juice Shop | Xong |
| Lab 3 (RESTaurant) | Xong: build và chạy được, spec đã ghim, ground truth lỗ hổng (từ mã nguồn) và ground truth phụ thuộc, baseline ZAP; chưa có baseline RESTler |
| Ánh xạ OWASP → MITRE ATT&CK, chuẩn đo TP/FP | Xong bản đề xuất ([`mapping/`](mapping/README.md)), chờ Thịnh và thầy xác nhận |
| Ghim phiên bản spec và Docker image | Xong ([`REPRODUCIBILITY.md`](REPRODUCIBILITY.md)) |
| Baseline ZAP | Xong cho vAmPI, crAPI, RESTaurant |
| Baseline RESTler | Xong cho vAmPI và crAPI |
| Orchestrator / Test Runner, CI/CD | Chưa |
| Feedback Loop | Chưa |
| Báo cáo (SARIF / PDF / Markdown) | Chưa |
