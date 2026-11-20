# Đặc tả `llm_analysis_result.schema.json`

## 1. Mục đích và phạm vi

File JSON Schema này định nghĩa **một cấu trúc output thống nhất** để lưu kết quả phân tích cuối cùng do LLM tạo ra sau khi phân tích OpenAPI Specification.

Nó lưu:
- Thông tin API được phân tích.
- Tổng quan kết quả.
- Các vulnerability finding, bằng chứng từ OpenAPI, mức độ confidence và attack scenario được đề xuất.

Schema **không** lưu kết quả thực thi thực tế của test engine (HTTP response, status code thực tế, thời gian chạy, bằng chứng khai thác). Những dữ liệu đó thuộc runtime/execution record riêng.

Chuẩn sử dụng: **JSON Schema Draft 2020-12**.

## 2. Quy ước chung

- Tên field sử dụng `snake_case`.
- Các field được khai báo trong `required` là bắt buộc.
- `additionalProperties: false` có nghĩa là object không được tự ý thêm field ngoài schema.
- Giá trị enum phải khớp chính xác, kể cả chữ hoa/chữ thường.
- `finding_id` có định dạng `F001`, `F002`, ...
- `total_findings` phải bằng số phần tử trong mảng `findings`; JSON Schema không tự kiểm tra được ràng buộc so sánh này, cần kiểm tra ở application layer.
- `confidence.level` biểu thị mức độ bằng chứng hỗ trợ giả thuyết, không phải xác suất lỗ hổng tồn tại.
- Khi chỉ phân tích OpenAPI, thông thường `assessment` nên là `potential`; không suy ra `confirmed` chỉ vì thiếu mô tả authorization trong specification.

## 3. Cấu trúc cấp cao nhất

| Field | Kiểu | Bắt buộc | Mô tả |
|---|---|---:|---|
| `api_info` | object | Có | Metadata của API/specification đang được phân tích. |
| `analysis_summary` | object | Có | Tổng hợp số finding, risk level và phần tóm tắt. |
| `findings` | array | Có | Danh sách các vulnerability finding. Có thể là mảng rỗng. |

## 4. Đặc tả từng field

### 4.1 `api_info`

| Field | Kiểu | Bắt buộc | Mô tả |
|---|---|---:|---|
| `api_name` | string | Có | Tên API lấy từ metadata của OpenAPI hoặc tên nhận diện do hệ thống cung cấp. Không tự bịa nếu không có dữ liệu; application nên cung cấp giá trị thay thế rõ ràng. |
| `api_version` | string | Có | Phiên bản API theo metadata của specification. |
| `openapi_version` | string | Không | Phiên bản chuẩn OpenAPI, ví dụ `3.0.3` hoặc `3.1.0`. Không nhầm với phiên bản API. |
| `specification_source` | string | Không | Tên hoặc ID của file/specification được phân tích; không cần nhúng toàn bộ OpenAPI document vào field này. |

### 4.2 `analysis_summary`

| Field | Kiểu | Bắt buộc | Mô tả |
|---|---|---:|---|
| `total_findings` | integer >= 0 | Có | Tổng số phần tử trong `findings`. Phải đồng bộ với độ dài mảng. |
| `risk_level` | enum | Có | Mức rủi ro tổng quan: `critical`, `high`, `medium`, `low`, `info`, `unknown`. Đây là đánh giá tổng quan, không phải confidence. |
| `summary` | string | Có | Tóm tắt ngắn gọn phạm vi phân tích, kết quả nổi bật và các giới hạn đáng chú ý. |

### 4.3 `findings[]`

Mỗi phần tử đại diện cho một vulnerability finding/giả thuyết lỗ hổng liên quan đến một endpoint.

| Field | Kiểu | Bắt buộc | Mô tả |
|---|---|---:|---|
| `finding_id` | string | Có | ID duy nhất trong một kết quả phân tích, theo dạng `F001`, `F002`, ... Application nên kiểm tra tính duy nhất. |
| `vulnerability_type` | enum | Có | Loại vấn đề: `BOLA`, `BFLA`, `BOPLA`, `BROKEN_AUTHENTICATION`, `BROKEN_FUNCTION_LEVEL_AUTHORIZATION`, `OTHER`. |
| `owasp_category` | string | Không | Mã OWASP API Security Top 10 tương ứng, ví dụ `API1:2023`. Chỉ điền khi ánh xạ có cơ sở. |
| `severity` | enum | Có | Mức độ ảnh hưởng nếu vấn đề tồn tại: `critical`, `high`, `medium`, `low`, `info`, `unknown`. Không đồng nhất với confidence. |
| `confidence` | object | Có | Mức độ bằng chứng trong specification hỗ trợ vulnerability hypothesis; xem mục 4.4. |
| `assessment` | enum | Có | Trạng thái nhận định: `potential`, `confirmed`, `rejected`. `confirmed` đòi hỏi bằng chứng thực thi/runtime; phân tích OpenAPI đơn thuần không đủ để xác nhận. |
| `affected_endpoint` | object | Có | Endpoint bị nghi ngờ có vấn đề; xem mục 4.5. |
| `description` | string | Có | Mô tả vấn đề và lý do endpoint có thể có rủi ro. Phân biệt rõ dữ kiện quan sát được với suy luận. |
| `evidence` | array | Có | Các quan sát có thể truy ngược về thành phần cụ thể của OpenAPI; xem mục 4.6. Có thể rỗng nếu chưa tìm được evidence cụ thể, nhưng khi đó confidence thường không nên là `high`. |
| `attack_scenario` | object | Có | Kịch bản kiểm thử đề xuất để kiểm tra giả thuyết; xem mục 4.7. Đây chưa phải kết quả thực thi. |
| `recommendation` | string | Có | Biện pháp khắc phục/kiểm soát được đề xuất, gắn với loại vấn đề đang xét. |

### 4.4 `findings[].confidence`

Confidence được phân loại bằng **ba mức định tính**, không dùng điểm số.

| Field | Kiểu | Bắt buộc | Mô tả |
|---|---|---:|---|
| `level` | enum | Có | Một trong `low`, `medium`, `high`. |
| `reasoning` | string | Có | Giải thích vì sao bằng chứng hiện có phù hợp với mức confidence đã chọn. |
| `supporting_evidence` | array[string] | Có | Các dấu hiệu/quan sát cụ thể hỗ trợ giả thuyết. Nên nhất quán với `evidence` của finding. |
| `limitations` | array[string] | Có | Thông tin còn thiếu, giả định hoặc cách giải thích thay thế làm hạn chế độ tin cậy. |

#### Tiêu chí phân loại confidence

- `low`: Chỉ có dấu hiệu gián tiếp hoặc pattern chung; bằng chứng cụ thể còn ít, giả thuyết còn nhiều khả năng thay thế.
- `medium`: Có một hoặc nhiều dấu hiệu cụ thể phù hợp với vulnerability pattern, nhưng còn thiếu thông tin quan trọng để đánh giá cơ chế bảo vệ hoặc quyền truy cập.
- `high`: Có nhiều bằng chứng cụ thể, nhất quán và trực tiếp hỗ trợ giả thuyết; các giới hạn còn lại không làm suy yếu đáng kể lập luận.

**Lưu ý:** Các mức trên phản ánh độ mạnh của evidence trong dữ liệu đầu vào, không phải xác suất thống kê. Với OpenAPI, việc không khai báo authorization không chứng minh rằng backend không thực hiện authorization. Vì vậy, một finding có thể có confidence `high` nhưng assessment vẫn là `potential`.

### 4.5 `findings[].affected_endpoint`

| Field | Kiểu | Bắt buộc | Mô tả |
|---|---|---:|---|
| `path` | string | Có | Path template đúng như trong OpenAPI, ví dụ `/vaults/{vaultUuid}`. |
| `method` | enum | Có | HTTP method: `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `OPTIONS`, `HEAD`. |
| `parameters` | array[string] | Không | Tên các parameter liên quan đến finding, ví dụ `vaultUuid`. Không phải giá trị runtime của parameter. |

### 4.6 `findings[].evidence[]`

| Field | Kiểu | Bắt buộc | Mô tả |
|---|---|---:|---|
| `source` | string | Có | JSON path hoặc tham chiếu đến vị trí trong OpenAPI, ví dụ `paths./vaults/{vaultUuid}.get.parameters`. |
| `observation` | string | Có | Mô tả dữ kiện thực sự được khai báo tại vị trí đó. Không ghi suy luận như thể đó là dữ kiện trực tiếp. |

### 4.7 `findings[].attack_scenario`

| Field | Kiểu | Bắt buộc | Mô tả |
|---|---|---:|---|
| `objective` | string | Có | Mục tiêu kiểm thử, ví dụ kiểm tra User B có thể truy cập object thuộc User A hay không. |
| `preconditions` | array[string] | Có | Điều kiện cần có trước khi chạy scenario, ví dụ hai tài khoản test và object do User A sở hữu. |
| `steps` | array[object] | Có | Danh sách bước gọi API theo thứ tự. Phải có ít nhất một bước. |
| `expected_behavior` | string | Có | Hành vi an toàn mong đợi từ API. Đây là kỳ vọng kiểm thử, không phải response thực tế. |

### 4.8 `findings[].attack_scenario.steps[]`

| Field | Kiểu | Bắt buộc | Mô tả |
|---|---|---:|---|
| `step` | integer >= 1 | Có | Số thứ tự bước trong scenario. Application nên kiểm tra thứ tự liên tục và không trùng. |
| `actor` | string | Không | Chủ thể thực hiện request, ví dụ `User A`, `User B`, `Admin`. Dùng vai trò giả lập, không đưa thông tin tài khoản thật. |
| `method` | enum | Có | HTTP method của request trong bước này. |
| `endpoint` | string | Có | Endpoint/path được gọi ở bước này. Có thể dùng path template hoặc path với placeholder. |
| `description` | string | Có | Mục đích và hành động của bước gọi API. |
| `parameters` | object | Không | Các parameter minh họa cho request. Dùng placeholder cho token, secret hoặc dữ liệu nhạy cảm. |
| `request_body` | object/array/string/number/boolean/null | Không | Payload minh họa, phải tương thích với request schema trong OpenAPI. Dùng `null` hoặc bỏ field khi không có request body. |

### 4.9 `recommendation`

Chuỗi mô tả hướng khắc phục. Ví dụ với BOLA: kiểm tra quyền truy cập ở cấp object trên mỗi request, đối chiếu object với principal hiện tại và không dựa vào việc ID khó đoán.

## 5. Phân biệt các khái niệm dễ nhầm

| Khái niệm | Trả lời câu hỏi | Ví dụ |
|---|---|---|
| `confidence` | Bằng chứng hiện có hỗ trợ giả thuyết mạnh đến đâu? | `medium` |
| `severity` | Nếu lỗ hổng tồn tại, tác động nghiêm trọng đến đâu? | `high` |
| `assessment` | Giả thuyết đang ở trạng thái nào? | `potential` |
| `expected_behavior` | API nên phản hồi như thế nào trong test? | User B bị từ chối truy cập object của User A. |

## 6. Ràng buộc cần kiểm tra ở application layer

JSON Schema kiểm tra kiểu dữ liệu và cấu trúc, nhưng một số quy tắc nghiệp vụ cần validator bổ sung:

1. `total_findings` phải bằng `findings.length`.
2. `finding_id` phải duy nhất trong một kết quả.
3. Các endpoint/method/parameter phải tồn tại trong OpenAPI document nguồn.
4. `evidence.source` phải trỏ đến vị trí có thật trong specification.
5. `steps[].step` nên bắt đầu từ 1, tăng liên tục và không trùng.
6. `assessment = confirmed` chỉ được chấp nhận khi có runtime evidence được cung cấp từ execution engine; nếu pipeline chỉ đưa OpenAPI cho LLM, nên giới hạn output ở `potential` hoặc `rejected`.
7. `confidence.level = high` cần có supporting evidence cụ thể và reasoning nhất quán; không được chọn chỉ vì endpoint có authentication hoặc có ID parameter.
8. `severity` và `confidence` phải được đánh giá độc lập.

## 7. Ví dụ quy tắc nghiệp vụ cho BOLA

Với endpoint `GET /vaults/{vaultUuid}`:
- Quan sát `vaultUuid` là path parameter là evidence về việc client chọn object identifier.
- Điều đó có thể hỗ trợ giả thuyết cần kiểm tra object-level authorization.
- Nó **không chứng minh** backend thiếu kiểm tra quyền sở hữu.
- Scenario phù hợp là tạo/chuẩn bị object thuộc User A, sau đó dùng session User B thử truy cập object đó.
- Hành vi mong đợi: API không tiết lộ dữ liệu object cho User B nếu User B không có quyền.

Vì vậy, kết quả phân tích OpenAPI thường nên ghi `assessment: "potential"`; execution engine mới là nơi kiểm chứng khả năng khai thác.
