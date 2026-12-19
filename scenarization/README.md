# Scenarization MVP - Level 1 đến Level 2

Gói `scenarization` nhận IR/ODG, kết quả phân tích ngữ nghĩa từ LLM và các template YAML, sau đó tạo chuỗi lời gọi API có thứ tự cùng các predicate dạng có cấu trúc dưới dạng JSON.

MVP **không gửi HTTP request** và không thực thi endpoint. Công cụ chỉ tạo kịch bản trừu tượng để executor thực thi sau.

## Cài đặt

Chạy các lệnh trong môi trường Python đang sử dụng cho dự án:

```powershell
python -m pip install pydantic pyyaml pytest
```

Yêu cầu Pydantic v2 trở lên.

## Cách thực thi

Mở PowerShell và di chuyển đến thư mục `scenarization`:

```powershell
cd D:\DACN\HK261-DAGD1-109\scenarization
```

### Chạy test

```powershell
python -B -m pytest tests -q -p no:cacheprovider
```

Các test xác minh việc nối IR với kết quả ngữ nghĩa, khởi tạo template, ràng buộc actor, phụ thuộc trích xuất, chu kỳ dependency, tài liệu tham chiếu và bảo toàn dữ liệu nguồn.

### Tạo kịch bản cho VAmPI

Ví dụ sử dụng IR gốc, kết quả phân tích ngữ nghĩa hiện có và actor logic trong thư mục fixture:

```powershell
python -B -m scenarization `
  --ir ../prompt_architecture/response_1796387236965.json `
  --semantic ../prompt_architecture/output/qwen3_4b_vAmPI/result_20261215_011352.json `
  --actors fixtures/actors.logical.json `
  --out fixtures/vampi_mvp.generated.json
```

Hoặc chạy bằng đường dẫn tương đối ngắn gọn hơn:

```powershell
python -B -m scenarization --ir ../prompt_architecture/response_1796387236965.json --semantic ../prompt_architecture/output/qwen3_4b_vAmPI/result_20261215_011352.json --actors fixtures/actors.logical.json --out fixtures/vampi_mvp.generated.json
```

Có thể thay các tham số `--ir`, `--semantic` và `--out` bằng tệp của thí nghiệm khác.

### Tạo kịch bản cho crAPI và RESTaurant

Chạy hai lệnh dưới đây từ thư mục `scenarization`. Nếu đang ở thư mục gốc dự án, chạy `cd .\scenarization` trước.

```powershell
python -B -m scenarization --ir ../web/ir/restaurant/restaurant.json --semantic ../prompt_architecture/output/qwen3_4b_Damn_Vulnerable_RESTaurant/result.json --actors fixtures/actors.restaurant.json --out fixtures/restaurant.generated.json

python -B -m scenarization --ir ../web/ir/crapi/crapi.json --semantic ../prompt_architecture/output/qwen3_4b_OWASP_crAPI_API/result.json --actors fixtures/actors.crapi.json --out fixtures/crapi.generated.json
```

Độ phủ 100% khi `baseline_ratio` in ra bằng 1.0. Vai trò trong `actors.crapi.json` là giả định, cần xác nhận trước khi thực thi.

### Tùy chọn dòng lệnh

| Tham số | Bắt buộc | Ý nghĩa |
| --- | --- | --- |
| `--ir` | Có | Tệp IR/ODG và Resource Tree |
| `--semantic` | Có | Kết quả phân tích ngữ nghĩa, chứa danh sách `endpoints` |
| `--actors` | Có | Tệp danh sách actor logic |
| `--templates` | Không | Thư mục template YAML; mặc định là `scenarization/templates` |
| `--out` | Có | Tệp JSON nhận kịch bản đầu ra |

Các actor chỉ là danh tính logic. Thông tin đăng nhập thực tế nằm ngoài MVP và phải được cung cấp qua cấu hình của executor.

## Kiến trúc thư mục

| Tệp | Trách nhiệm |
| --- | --- |
| `models/template.py` | Hợp đồng template |
| `models/context.py` | Context và request cho từng template |
| `models/scenario.py` | Hợp đồng kịch bản Level 2 |
| `template_loader.py` | Đọc template YAML |
| `template_library.py` | Gom và kiểm tra mã template duy nhất |
| `template_selector.py` | Chọn ứng viên theo CRUD, category và reference |
| `context_loader.py` | Nối IR và kết quả ngữ nghĩa theo endpoint identity |
| `instantiator.py` | Binding, giải quyết dependency, sắp thứ tự lời gọi và khởi tạo predicate |
| `validator.py` | Kiểm tra operation, variable, dependency và predicate |
| `scenarizer.py` | Sinh kịch bản lai và báo cáo coverage |
| `__main__.py` | Giao diện dòng lệnh JSON đầu vào/đầu ra |

## Cấu hình và provenance

Pool actor trong ví dụ khai báo người dùng logic và quản trị viên. Trường `credentials_source` chỉ trỏ đến dữ liệu credential bên ngoài; fixture không chứa tài khoản hoặc token thật.

- Actor A/B có identity khác nhau.
- Template BOLA yêu cầu hai actor có cùng role.
- Template BFLA sử dụng role khác nhau.
- Role và ràng buộc truy cập là giả định cho đến khi executor kiểm tra precondition.
- Kết quả ngữ nghĩa gốc được bảo toàn trong provenance.
- IR giúp phân biệt collection read và operation trên nested property.
- Authentication action được loại khỏi matching của resource CREATE.
- Khi CRUD do LLM và CRUD suy ra từ IR không nhất quán, hệ thống ghi nhận disagreement.
- Truy vấn JSON gốc được giữ nguyên trong provenance.

Request được sinh theo hypothesis giữ finding gốc. Request theo coverage có thể đề xuất property từ IR schema và phải ghi rõ rằng restriction chưa được xác nhận.

Ứng viên template được lọc theo CRUD trước khi khởi tạo. Binding thất bại hoặc finding không có template phù hợp sẽ xuất hiện trong report thay vì bị bỏ qua.

## Diễn giải kết quả

Đầu ra Level 2 gồm actor, biến, binding resource/property/operation, lời gọi có thứ tự, precondition, security policy và postcondition.

Mỗi call tham chiếu đúng một endpoint trong IR. Giá trị symbolic sử dụng cú pháp `$variable.name`. Giá trị sinh tự động đi kèm schema IR để executor sinh dữ liệu thực.

Giá trị trích xuất chứa bước producer và đường dẫn trong response. Đường dẫn bắt đầu bằng `$.body`; producer kiểu mảng mặc định chọn `[0]`. Predicate `EXTRACTED_VALUE_PRESENT` ngăn kết quả rỗng thỏa mãn bước setup.

- Dependency bao gồm variable producer và thứ tự thực thi.
- Chu kỳ dependency sẽ làm quá trình sinh thất bại rõ ràng.
- Các producer ODG thay thế được xếp hạng theo `score` và endpoint ID.
- Không có backtracking sang producer thay thế.

Predicate là node có cấu trúc gồm tên, `negated` và các tham số có kiểu.

- Resource term chứa identity fields và observation step ID.
- Property term chứa đường dẫn field trong request/response cùng candidate value.
- Operation term chứa target operation và observation step.
- `PERMITTED` và `RESTRICTED` là giả định policy.
- `STEP_SUCCEEDED` tham chiếu lời gọi prerequisite cụ thể.
- `DIFFERENT_FROM_FIELD` yêu cầu giá trị update khác baseline field trong response.
- `precondition_before` xác định checkpoint trước target call.
- Precondition và policy assumption được đánh giá sau prerequisite và trước target call.
- Postcondition được đánh giá sau tất cả verification call.
- Với `T08`, `EQUIVALENT_CONTEXT` so sánh cùng actor, operation và các field input không phải identity hoặc injected field.
- Với `T05`, `CHILD_OF` mô tả quan hệ parent-link được đề xuất trong request tạo.

Executor phải tự triển khai ý nghĩa predicate và dừng hoặc đánh dấu test là inconclusive khi precondition thất bại. Predicate `EXECUTED` phụ thuộc oracle nghiệp vụ riêng và MVP chỉ phát sinh nghĩa vụ kiểm tra, không suy ra side effect tùy ý.

## Giới hạn và coverage

Coverage baseline và coverage bảo mật được tính riêng:

- Baseline coverage đo khả năng tạo lời gọi cho endpoint.
- Security coverage đo kịch bản điều kiện đã sinh.
- `security_policy_status = conditional_unverified` nghĩa là policy chưa được xác minh bằng thực thi.
- Security coverage không chứng minh endpoint có thực sự tồn tại boundary hoặc vulnerability.
- Đề xuất BFLA trên public endpoint phụ thuộc giả định `PERMITTED` chưa được xác nhận.

### VAmPI

- MVP có thể khởi tạo mười template.
- `T05` có thể tạo test parent/child tổng hợp khi có edge ODG resource-link rõ ràng trong body.
- IR VAmPI thật không cung cấp binding này.
- Thiếu resource creator hoặc field injected/update không quan sát được sẽ được báo cáo thay vì sinh kịch bản không hợp lệ.
- Không thể xác minh password change qua schema response che giấu password.

MVP không tự động:

- Tạo tài khoản.
- Gửi HTTP request.
- Tính quyền truy cập động.
- Đánh giá predicate với hệ thống thật.
- Thực hiện dynamic security scanning.

File `scenario_models.py` là model cũ để xuất scenario cũ; pipeline hiện tại không sử dụng file này.

## Phạm vi test

- `tests/test_context.py` kiểm tra nối IR với kết quả thật.
- `tests/test_instantiator.py` kiểm tra mười template thật, synthetic `T05`, sinh xác định, ràng buộc actor, resource độc lập cho mutating BFLA, dependency trích xuất, cycle, credential thiếu, reference không hợp lệ và provenance.
