# Prompt Architecture

Thư mục `prompt_architecture` quản lý các thành phần dùng để xây dựng prompt phân tích bảo mật API, lưu prompt đã ghép và gửi dữ liệu OpenAPI IR tới mô hình LLM chạy local bằng Ollama.

## Changelog 31/12/2026 — Đo mức giảm token với API Context Selector

Bổ sung [`tokenization_count.py`](tokenization_count.py) để đo số token đầu vào cho **từng operation**, so sánh hai cách cung cấp ngữ cảnh: toàn bộ OpenAPI IR và ngữ cảnh được chọn bằng [`api_context_selector.py`](api_context_selector.py). Script lưu kết quả ngay sau mỗi operation vào `tokenization_count_<filename>.json`, kèm tổng token và phần trăm giảm của từng đặc tả.

### Cách sử dụng

Chạy từ thư mục gốc của repository, trong môi trường Python đã kích hoạt:

```powershell
python -m pip install transformers

# Đo riêng một đặc tả
python prompt_architecture/tokenization_count.py --ir prompt_architecture/openapi_ir/crapi.json
python prompt_architecture/tokenization_count.py --ir prompt_architecture/openapi_ir/vampi.json
python prompt_architecture/tokenization_count.py --ir prompt_architecture/openapi_ir/restaurant.json

# Đo toàn bộ đặc tả trong openapi_ir/
python prompt_architecture/tokenization_count.py

# Chọn thư mục lưu báo cáo
python prompt_architecture/tokenization_count.py --output prompt_architecture/output/tokenization
```

Mặc định, báo cáo được lưu trong `prompt_architecture/`, ví dụ `tokenization_count_crapi.json`, `tokenization_count_vampi.json` và `tokenization_count_restaurant.json`. Hai tham số tùy chọn là `--ir` (file hoặc thư mục IR) và `--output` (thư mục đầu ra). Các thiết lập còn lại nằm trong mã nguồn: `MODEL`, `SYSTEM_PROMPT_FILE`, `LOCAL_FILES_ONLY`; số bước phụ thuộc dùng `DEPENDENCY_HOPS` từ selector, mặc định bằng **1**. Lần đầu cần tải tokenizer `Qwen/Qwen3-4B`; phép đo không tải trọng số mô hình và không gọi Ollama.

### Phương pháp đo

Mỗi operation tương ứng một yêu cầu gồm system prompt và user prompt. Hai trường hợp dùng cùng system prompt và target operation, đồng thời tái sử dụng `build_static_context()` và `build_user_prompt()` từ [`prompt.py`](prompt.py):

- **Không chọn ngữ cảnh:** đưa toàn bộ endpoints, ODG (`dependency_stats`) và Resource Tree vào prompt.
- **Có chọn ngữ cảnh:** giữ target operation, các operation được chọn theo quan hệ phụ thuộc và tài nguyên, cùng ODG và Resource Tree đã lọc tương ứng.

Đếm bằng `AutoTokenizer` của **Qwen/Qwen3-4B**, với `tokenize=True`, `return_dict=False`, `add_generation_prompt=True`, `truncation=False`, `enable_thinking=True`. Số đếm bao gồm toàn bộ system prompt, user prompt và phần chat template mở đầu phản hồi; không bao gồm token đầu ra. `return_dict=False` bảo đảm `len()` đếm danh sách token thay vì số trường của `BatchEncoding`.

Kết quả dưới đây lấy từ nhật ký đo ngày **31/12/2026** được cung cấp, sử dụng system prompt [`v5_20261215_010826.md`](assembled/v5_20261215_010826.md) và đường dẫn IR tương đối như các lệnh trên. Do đường dẫn nguồn cũng nằm trong user prompt, cách viết đường dẫn có thể làm số đếm thay đổi nhẹ khi chạy lại.

### Kết quả đo

Đơn vị của các cột trung bình là **token/yêu cầu**, mỗi yêu cầu phân tích một operation. Dấu phẩy phân tách hàng nghìn; dấu chấm phân tách phần thập phân.

| Đặc tả | Số operation | Trung bình không chọn ngữ cảnh | Trung bình có chọn ngữ cảnh | Trung bình token tiết kiệm | Tỷ lệ giảm |
|---|---:|---:|---:|---:|---:|
| crAPI | 44 | 63,901.34 | 17,641.89 | 46,259.45 | 72.39% |
| VAmPI | 14 | 23,125.50 | 16,284.64 | 6,840.86 | 29.58% |
| Restaurant | 21 | 33,012.71 | 14,616.14 | 18,396.57 | 55.73% |
| **Toàn bộ** | **79** | **48,464.34** | **16,597.05** | **31,867.29** | **65.75%** |

Cách tính: `token trung bình = tổng token / số operation`; `tỷ lệ giảm = (tổng token không chọn − tổng token có chọn) / tổng token không chọn × 100%`. Dòng toàn bộ tính trên 79 yêu cầu, không lấy trung bình cộng tỷ lệ giảm của ba đặc tả.

Tổng token đầu vào giảm từ **3,828,683** xuống **1,311,167**, tiết kiệm **2,517,516 token**. Phép đo này đánh giá lượng token đầu vào; chưa đo tác động đến độ chính xác phát hiện lỗ hổng hoặc thời gian suy luận.

Luồng sử dụng chính:

```text
layers/ + prompt/ --> assemble.py --> assembled/*.md
                                        |
                                        v
openapi_ir/*.json --> test_prompt.py --> Ollama --> output/<MODEL>_<openapi_ir.title>/result.json
```

## Cấu trúc thư mục

```text
prompt_architecture/
|-- README.md
|-- assemble.py
|-- test_prompt.py
|-- "Cách để tải LLM local để chạy system prompt.md"
|-- layers/
|   |-- 01_system_prompt.md
|   |-- 01_system_prompt_revised.md
|   |-- 03_cot_template.md
|   |-- 04_output.schema.json
|   |-- 04_output.v2.schema.json
|   `-- 04_output.v3.schema.json
|-- prompt/
|   |-- API1_2023/
|   |-- API2_2023/
|   |-- API3_2023/
|   |-- API5_2023/
|   |-- API7_2023/
|   `-- sample/
|       |-- record.schema.json
|       |-- sample_eval.jsonl
|       |-- sample_fewshot.jsonl
|       `-- validate_data.py
|-- assembled/
|   `-- <version>_<timestamp>.md
`-- openapi_ir/
    `-- *.json
```

### Thành phần chính

- `assemble.py`: ghép các layer thành prompt hoàn chỉnh và lưu file mới vào `assembled/`.
- `test_prompt.py`: đọc prompt mới nhất trong `assembled/`, đọc dữ liệu trong `openapi_ir/`, gọi Ollama và lưu phản hồi JSON.
- `layers/01_system_prompt.md` và `01_system_prompt_revised.md`: nội dung system prompt dùng để định nghĩa vai trò, taxonomy và quy tắc phân tích. Script assembly mặc định sử dụng bản `_revised`.
- `layers/03_cot_template.md`: hướng dẫn quy trình phân tích từng bước.
- `layers/04_output.schema.json`: schema đầu ra mặc định được `assemble.py` sử dụng.
- `layers/04_output.v2.schema.json`: schema cho kết quả tổng hợp nhiều endpoint.
- `layers/04_output.v3.schema.json`: schema cho phản hồi một endpoint trong mỗi lần gọi LLM.
- `prompt/`: các bộ dữ liệu Few-shot/Eval được tổ chức theo API Security category.
- `prompt/sample/record.schema.json`: JSON Schema dùng để kiểm tra từng dòng dữ liệu Few-shot/Eval.
- `prompt/sample/validate_data.py`: kiểm tra dữ liệu Few-shot/Eval, trùng lặp, coverage và rò rỉ dữ liệu giữa hai tập.
- `openapi_ir/`: dữ liệu IR được chuẩn hóa từ OpenAPI/Swagger để mô hình phân tích.
- `assembled/`: lịch sử các prompt đã được ghép. Tên file có dạng `<version>_<YYYYMMDD_HHMMSS>.md`.

## Yêu cầu

- Windows với PowerShell.
- Python 3.10 trở lên.
- Ollama.
- Model `llama3.1:8b`.
- Gói Python `jsonschema` chỉ cần cho bước validation Few-shot/Eval.

## 1. Cài Ollama và tải model

Mở PowerShell và chạy:

```powershell
irm https://ollama.com/install.ps1 | iex
ollama --version
ollama pull llama3.1:8b
ollama run llama3.1:8b
```

Sau khi kiểm tra model bằng `ollama run llama3.1:8b`, thoát phiên chat bằng lệnh `/bye` và để Ollama chạy nền.

Kiểm tra API Ollama:

```powershell
Invoke-RestMethod -Uri "http://localhost:11434/api/tags"
```

## 2. Chuẩn bị Python

Chạy từ thư mục gốc của repository:

```powershell
cd D:\DACN\AI-Assisted-API-Vulnerability-Scanner-for-automated-security-testing
py -m pip install jsonschema
```

Không bắt buộc tạo virtual environment, nhưng khuyến nghị:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install jsonschema
```

## 3. Ghép prompt

Di chuyển vào thư mục `prompt_architecture`:

```powershell
cd prompt_architecture
```

Ghép đầy đủ prompt:

```powershell
python assemble.py --version v1
```

Script tạo một file mới dưới `assembled/`, ví dụ:

```text
assembled/v1_20261129_171512.md
```

Xem toàn bộ tùy chọn:

```powershell
python assemble.py --help
```

Các ví dụ khác:

```powershell
# Chỉ ghép system prompt và CoT template
python assemble.py --version cot-only --no-few-shot --no-output-schema

# Chỉ ghép few-shot và output schema
python assemble.py --version fewshot-schema --no-system-prompt --no-cot-template

# Chỉ ghép few-shot cho một số category
python assemble.py --version bola-bfla --categories bola bfla
```

Các category hợp lệ được script khai báo là:

- `bola`
- `bfla`
- `mass_assignment`
- `excessive_data_exposure`

### Lưu ý về Few-shot hiện tại

`assemble.py` đang tìm Few-shot tại `layers/02_few_shot/<category>.jsonl`. Thư mục và các file JSONL đó hiện chưa tồn tại trong repository. Dữ liệu hiện có nằm trong `prompt/API*_2023/*.json` và `prompt/sample/*.jsonl`.

Do vậy:

- Chạy mặc định vẫn hợp lệ; Few-shot không được tải nếu không tìm thấy file tương ứng và script sẽ in cảnh báo.
- Khi hệ thống có thư mục `layers/02_few_shot/` hoặc file Few-shot theo category, script có thể tải chúng bình thường.
- Có thể tắt Few-shot bằng `--no-few-shot` nếu muốn ghép chỉ các layer hiện có.

## 4. Kiểm tra dữ liệu Few-shot/Eval

Chạy script validation mẫu:

```powershell
python prompt\sample\validate_data.py ^
  --schema prompt\sample\record.schema.json ^
  --fewshot prompt\sample\sample_fewshot.jsonl ^
  --eval prompt\sample\sample_eval.jsonl
```

Trong PowerShell, có thể dùng dấu backtick thay cho dấu `^`:

```powershell
python prompt/sample/validate_data.py `
  --schema prompt/sample/record.schema.json `
  --fewshot prompt/sample/sample_fewshot.jsonl `
  --eval prompt/sample/sample_eval.jsonl
```

Script kiểm tra JSON hợp lệ, JSON Schema, ID trùng, prefix category, modality, thứ tự request sequence, duplicate input và rò rỉ app giữa Few-shot và Eval.

## 5. Chạy phân tích với Ollama

**GPU 6 GB.** Dùng `qwen3:4b` và nén KV cache. Đặt biến môi trường rồi thoát hẳn và mở lại Ollama:

```powershell
setx OLLAMA_FLASH_ATTENTION 1
setx OLLAMA_KV_CACHE_TYPE q8_0
setx OLLAMA_NUM_PARALLEL 1
ollama pull qwen3:4b
```

Tạo prompt bằng `assemble.py`, khởi động Ollama, rồi chạy **từng lab một**:

```powershell
# Ước lượng token trước, không gọi Ollama
python test_prompt.py --ir ../web/ir/restaurant --dry-run

python test_prompt.py --ir ../web/ir/vampi
python test_prompt.py --ir ../web/ir/restaurant
python test_prompt.py --ir ../web/ir/crapi
```

| Tham số | Ý nghĩa |
|---|---|
| `--ir` | File IR hoặc thư mục chứa đúng một file IR (mặc định `openapi_ir/`) |
| `--model` | Mô hình Ollama (mặc định `qwen3:4b`) |
| `--num-ctx` | Cửa sổ ngữ cảnh, gồm cả prompt và đầu ra (mặc định 32768) |
| `--resume` | File `result.json` của lượt trước: chỉ chạy các operation còn thiếu |
| `--dry-run` | Chỉ in số token ước lượng của từng operation |

Script chọn ngữ cảnh cho từng operation bằng `api_context_selector.py`: producer và consumer trực tiếp trên đồ thị phụ thuộc
(không tính các operation chỉ cần token từ login) và các operation trong collection ngoài cùng chứa operation đó.
Prompt không vừa `num_ctx` thì bị từ chối và ghi vào `failed`, không gửi đi để tránh Ollama cắt ngầm.

Kết quả được lưu sau **mỗi** operation vào `output/<MODEL>_<openapi_ir.title>/`, ví dụ `output/qwen3_4b_VAmPI/`
(ký tự không hợp lệ trên Windows và khoảng trắng được thay bằng `_`):

- `result.json`: đầu vào của bước kịch bản hóa.
- `debug.json`: thời gian và số token.
- `run_config.json`: mô hình, `num_ctx`, phần trăm mô hình nằm trên GPU, các operation lỗi.

Chạy lại cùng model và IR thì lượt trước được đổi tên kèm thời điểm ghi (ví dụ `result_20261219_203000.json`), không bị ghi đè.

Nếu `gpu_percent` dưới 100 thì thời gian đo không đại diện: giảm `--num-ctx` hoặc kiểm tra lại nén KV cache.
Khi `SAVE_DEBUG_FILES = True`, prompt và payload của từng operation được ghi ra thư mục làm việc hiện tại
(`debug_prompt_<index>.txt`, `debug_payload_<index>.json`).

## 6. Kiểm tra kết quả

```powershell
$result = Get-ChildItem output\*\result.json | Sort-Object LastWriteTime -Descending | Select-Object -First 1
Get-Content $result.FullName
python -m json.tool $result.FullName
```

Mỗi phản hồi của Ollama theo `04_output.v3.schema.json` có một object `endpoint`. Sau khi gộp, `output/<MODEL>_<openapi_ir.title>/result.json` theo cấu trúc `04_output.v2.schema.json`, bao gồm:

- `endpoints`: danh sách endpoint được phân tích.
- `endpoint`: thông tin `endpoint_id`, `path`, `method`, `operation_id` và `summary`.
- `security_assessment`: đánh giá `BOLA`, `BFLA` và `BOPLA`.
- Mỗi category có `status` và `findings`.

## Xử lý lỗi thường gặp

### Ollama không kết nối được

Kiểm tra Ollama đang chạy:

```powershell
Invoke-RestMethod -Uri "http://localhost:11434/api/tags"
```

Nếu chưa chạy, khởi động Ollama hoặc chạy thử model:

```powershell
ollama run llama3.1:8b
```

### Không tìm thấy prompt

Chạy lại:

```powershell
python assemble.py --version v1
```

Rồi kiểm tra thư mục `assembled/` có file `.md` mới.

### Không tìm thấy OpenAPI IR

Kiểm tra đường dẫn `--ir`. Nếu thư mục có nhiều file IR, script yêu cầu chọn một file.

### Model không trả JSON hợp lệ

- Kiểm tra `OLLAMA_URL` trong `test_prompt.py`.
- Kiểm tra model đúng tên `llama3.1:8b`.
- Xem `debug_payload_<index>.json` để kiểm tra schema và dữ liệu đầu vào.
- Xem `debug_prompt_<index>.txt` để kiểm tra prompt đã gửi cho endpoint tương ứng.

## Ghi chú bảo mật

Kết quả của mô hình là giả thuyết bảo mật dựa trên đặc tả, không phải bằng chứng xác nhận lỗ hổng. Cần đối chiếu thêm với backend, authentication, authorization và dữ liệu runtime trước khi kết luận.

## Tổng kết tuần 30/11–06/12/2026

> Bảng tổng hợp các thay đổi và kiểm thử liên quan đến prompt architecture trong tuần. Các commit được ghi nhận đến ngày 02/12; kết quả thử nghiệm ngày 06/12 và thay đổi chưa commit được ghi riêng.

| Thời điểm | Hạng mục | Kết quả |
|---|---|---|
| 02/12 | System prompt | Bổ sung bản system prompt sửa đổi theo OWASP API Security Top 10 (2023), làm rõ cách đánh giá BOLA, BFLA và BOPLA. |
| 02/12 | Output schema và chạy prompt | Cập nhật JSON Schema đầu ra và `test_prompt.py` để hỗ trợ quy trình phân tích, kiểm tra và lưu phản hồi từ Ollama. |
| 02/12 | Tài liệu sử dụng | Bổ sung README này, mô tả cấu trúc thư mục, yêu cầu cài đặt, cách ghép prompt, validation dữ liệu và chạy phân tích. |
| 06/12 | Đánh giá độ bao và chất lượng đầu ra, sử dụng kết quả trung gian sinh ra từ vAmPI | Độ bao endpoint đạt **1/14**. Trong [`result.json`](output/result.json), một số nhận định thiếu căn cứ rõ trong evidence, gồm mô tả thao tác đặc quyền và cập nhật thuộc tính ở endpoint `GET`; đây là dấu hiệu hallucination cần kiểm tra và cải thiện prompt/schema. |
| Đang thực hiện, chưa commit | Cấu trúc phản hồi | Điều chỉnh schema để đặt `security_assessment` bên trong từng endpoint và tinh giản các trường bắt buộc của finding; đồng thời cập nhật kiểm thử prompt/dữ liệu debug liên quan. |

### Tài liệu và thành phần liên quan

- System prompt: [`layers/01_system_prompt_revised.md`](layers/01_system_prompt_revised.md).
- Output schema: [`layers/04_output.schema.json`](layers/04_output.schema.json).
- Schema phản hồi từng endpoint: [`layers/04_output.v3.schema.json`](layers/04_output.v3.schema.json).
- Schema kết quả đã gộp: [`layers/04_output.v2.schema.json`](layers/04_output.v2.schema.json).
- Script gửi prompt tới Ollama: [`test_prompt.py`](test_prompt.py).
- Lịch sử các prompt đã ghép: [`assembled/`](assembled/).
