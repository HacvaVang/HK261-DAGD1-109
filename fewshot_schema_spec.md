# Đặc tả Schema cho Few-shot Example

## Bảng trường dữ liệu

| Tên trường | Kiểu dữ liệu | Bắt buộc | Mô tả | Giá trị chính / ví dụ |
|---|---|---|---|---|
| `id` | string | Có | Định danh duy nhất, không tái sử dụng khi xóa ví dụ | `api{N}_{type}_{seq}`, ví dụ `api1_pos_02` |
| `split` | string (enum) | Có | Vai trò của bản ghi trong hệ thống | `fewshot` \| `eval` |
| `type` | string (enum) | Có | Loại ví dụ, phân loại các khả năng có thể xảy ra | `positive` \| `negative` \| `edge_case` |
| `target_category` | string (enum) | Có | Loại lổ hổng OWASP mà ví dụ nhắm tới | `API1:2023-BOLA` … `API10:2023-UnsafeAPIConsumption` |
| `variant` | string | Khuyến nghị | Trường hợp cụ thể trong category, phục vụ báo cáo độ phủ | `id_in_path`, `privileged_field_on_registration`, `role_check_documented_but_not_enforced` |
| `origin` | string | Có | Nguồn gốc ví dụ được tìm kiếm và cách lấy | `{app}/{source}`, ví dụ `vampi/capture`, `portswigger/manual`, `hackthebox/manual` |
| `evidence_level` | string (enum) | Có | Mức độ chắc chắn của bằng chứng đầu vào | `possible` \| `confirmed` |
| `input` | object | Có | Dữ liệu mô hình thấy khi suy luận (black-box) | Chứa `spec_excerpt` và/hoặc `request_sequence` |
| `input.request_sequence[].step` | string (enum) | Có (nếu dùng sequence) | Vai trò của từng request trong chuỗi | `setup` \| `baseline` \| `probe` \| `verify` |
| `input.request_sequence[].request` | string | Có | Mô tả request (method, path, auth) | `"PUT /users/v1/user_A/password (auth as user_B)"` |
| `input.request_sequence[].body` | object | Tùy chọn | Payload gửi kèm | `{"admin": "true"}` |
| `input.request_sequence[].response_excerpt` | object | Có với `baseline`/`probe`/`verify` | Trích đoạn response thật đã quan sát | `{"status": "fail", "message": "..."}` |
| `rationale` | string | Tùy chọn | Một đến hai câu nêu bằng chứng quyết định nhãn | Tối đa khoảng 300 ký tự |
| `label.vulnerable` | boolean | Có | Kết quả có lỗ hổng hay không | `true` \| `false` |
| `label.category` | string (enum hoặc "none") | Có | Nhãn category cuối cùng | `API5:2023-BFLA` hoặc `none` |
| `label.cwe_id` | string | Tùy chọn, chỉ khi `vulnerable: true` | CWE tương ứng | `CWE-639`, `CWE-285`, `CWE-915`, `CWE-918` |
| `confidence` | string (enum) | Tùy chọn | Ghi đè mức tin cậy; nếu bỏ trống sẽ suy ra từ `evidence_level` lúc ghép prompt | `high` \| `medium` \| `low` \| `insufficient_evidence` |


*Bảng này phản ánh đúng cấu trúc các file `api1_pos_02.json`, `api1_neg_01.json`, `api3_neg_01.json`, `api5_pos_01.json`, `api5_neg_01.json` đã tạo trong quá trình xây dựng hệ thống prompt phân tầng cho nhận diện lỗ hổng OWASP API Top 10.*
