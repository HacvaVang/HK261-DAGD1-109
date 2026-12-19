import importlib
import json
# from jsonschema import Draft202012Validator
import urllib.request
import urllib.error
from pathlib import Path
from api_context_selector import (
    APIContextSelector,
    api_context_selector,
)

# ============================================================
# CẤU HÌNH
# ============================================================

# test_prompt.py nằm trong thư mục prompt_architecture,
# vì vậy đi lên một cấp để tới thư mục gốc của project.
PROJECT_DIR = Path(__file__).resolve().parent

OUTPUT_SCHEMA_DIR = PROJECT_DIR / "layers" / "04_output.v4.schema.json"
ASSEMBLE_DIR = PROJECT_DIR / "assembled"
IR_DIR = PROJECT_DIR / "openapi_ir"
RESULT_DIR = PROJECT_DIR / "output"

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_LIST = ["qwen3:4b", "llama3.1:8b"]
MODEL = MODEL_LIST[0]
# Bật/tắt việc lưu prompt và phản hồi thô để debug
SAVE_DEBUG_FILES = True


def sanitize_folder_name(value: str) -> str:
    """Convert a model or IR title to a safe Windows folder name."""
    return "".join(
        "_" if character in '<>:"/\\|?*' or character.isspace() else character
        for character in value
    ).strip("._")


def create_output_directory(model: str, title: str) -> Path:
    """Create the output folder using model and OpenAPI IR title."""
    folder_name = f"{sanitize_folder_name(model)}_{sanitize_folder_name(title)}"
    output_directory = RESULT_DIR / folder_name
    output_directory.mkdir(parents=True, exist_ok=True)
    return output_directory


# ============================================================
# ĐỌC DỮ LIỆU ĐẦU VÀO
# ============================================================

def read_openapi(folder: Path) -> list[tuple[Path, dict]]:
    """Đọc các file IR có dependency_stats, resource_tree và endpoints."""
    ir_files = []

    if not folder.exists():
        print(f"[WARNING] Không tìm thấy folder OpenAPI IR: {folder}")
        return ir_files

    paths = sorted(
        p for p in folder.rglob("*")
        if p.is_file() and p.suffix.lower() in {".json", ".yaml"}
    )

    print(f"[INFO] Tìm thấy {len(paths)} file OpenAPI IR.")

    for path in paths:
        try:
            text = path.read_text(encoding="utf-8-sig")
            if path.suffix.lower() == ".json":
                ir_data = json.loads(text)
            else:
                try:
                    yaml = importlib.import_module("yaml")
                except ModuleNotFoundError as error:
                    raise RuntimeError(
                        "Cần cài PyYAML để đọc OpenAPI IR dạng YAML."
                    ) from error
                try:
                    ir_data = yaml.safe_load(text)
                except yaml.YAMLError as error:
                    raise ValueError(f"YAML không hợp lệ: {error}") from error

            if not isinstance(ir_data, dict):
                raise ValueError("IR phải là một object.")

            if "data" in ir_data:
                ir_data = ir_data["data"]
            if not isinstance(ir_data, dict):
                raise ValueError("Trường data trong response phải là một object.")

            required_fields = {"dependency_stats", "resource_tree", "endpoints"}
            missing_fields = required_fields - ir_data.keys()
            if missing_fields:
                raise ValueError(
                    "IR thiếu các trường: " + ", ".join(sorted(missing_fields))
                )
            if not isinstance(ir_data["endpoints"], list):
                raise ValueError("Trường endpoints phải là một danh sách.")
            if not all(isinstance(endpoint, dict) for endpoint in ir_data["endpoints"]):
                raise ValueError("Mỗi endpoint phải là một object.")

            ir_files.append((path, ir_data))
            print(f"[READ] {path}")
        except (OSError, UnicodeError, json.JSONDecodeError, RuntimeError, ValueError) as error:
            print(f"[SKIP] {path}: {error}")

    return ir_files


def build_static_context(source: Path, ir_data: dict) -> str:

    ir_json = json.dumps(ir_data["endpoints"], ensure_ascii=False, indent=2)
    odg_json = json.dumps(ir_data["dependency_stats"], ensure_ascii=False, indent=2)
    resource_tree_json = json.dumps(ir_data["resource_tree"], ensure_ascii=False, indent=2)

    return f"""
Phân tích TARGET OPERATION để nhận diện các lỗ hổng tiềm năng thuộc BOLA, BOPLA và BFLA.
Đây là IR, ODG và Resource Tree đã được chiết xuất để làm ngữ cảnh hỗ trợ suy luận liên API.
Chỉ trả về kết quả đánh giá của TARGET OPERATION. Không tạo finding riêng cho các operation khác.
Nếu không đủ bằng chứng, vẫn phải trả về kết quả đánh giá cho TARGET OPERATION theo output schema.

## Đây là SOURCE FILE được cung cấp.
{source}

## OpenAPI IR
{ir_json}

## ODG
{odg_json}

## Resource Tree
{resource_tree_json}
""".strip()


def build_user_prompt(static_context: str, target: dict) -> str:
    return (
        f"{static_context}\n\n"
        "Từ thông tin được cung cấp ở trên, nhận diện lỗ hổng cho ENDPOINT sau.\n\n"
        "## Target Endpoint\n"
        f"{json.dumps(target, ensure_ascii=False, indent=2)}"
    )


def read_prompt(folder: Path) -> str:
    """Đọc file .md mới chỉnh sửa gần nhất trong folder assembled."""
    if not folder.exists():
        print(f"[WARNING] Không tìm thấy folder assembled: {folder}")
        return ""

    prompt_files = [
        p for p in folder.rglob("*")
        if p.is_file() and p.suffix.lower() == ".md"
    ]

    if not prompt_files:
        print(f"[WARNING] Không tìm thấy file .md trong: {folder}")
        return ""

    latest_prompt = max(prompt_files, key=lambda p: p.stat().st_mtime)

    try:
        text = latest_prompt.read_text(encoding="utf-8-sig")
        print(f"[READ] Prompt file được cập nhật gần nhất: {latest_prompt}")
        return text
    except Exception as error:
        print(f"[SKIP] Không thể đọc {latest_prompt}: {error}")
        return ""


# ============================================================
# GỌI OLLAMA VÀ HIỂN THỊ DEBUG
# ============================================================

def call_ollama(system_prompt: str, user_prompt: str, output_schema: dict, debug_prefix: str, endpoint_id: str) -> tuple[str, dict]:

    payload = {
        "model": MODEL,
        "keep_alive": "60m",
        "messages": [
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_prompt
            },
        ],
        "stream": False,
        # Structured Output
        "format": output_schema,

        "think": False,
        "options": {
            "temperature": 0.1,
            "num_ctx": 24576,
            "num_predict": 4096,
            "num_batch": 256,
            "num_gpu": 99
        }
    }

    if SAVE_DEBUG_FILES:
        Path(f"debug_prompt_{debug_prefix}.txt").write_text(
            "===== SYSTEM PROMPT =====\n"
            + system_prompt
            + "\n\n===== USER PROMPT =====\n"
            + user_prompt,
            encoding="utf-8",
        )

        Path(f"debug_payload_{debug_prefix}.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    print(f"[{endpoint_id}] REQUEST START", flush=True)
    with urllib.request.urlopen(request, timeout=600) as response:
        print(f"[{endpoint_id}] RESPONSE RECEIVED", flush=True)
        response_body = response.read().decode("utf-8")
    print(f"[{endpoint_id}] STREAM COMPLETED", flush=True)
    result = json.loads(response_body)

    if result.get("error"):
        raise RuntimeError(result["error"])

    if not result.get("done"):
        raise RuntimeError(
            "Ollama response did not complete."
        )

    message = result.get("message", {})
    answer = message.get("content", "") if isinstance(message, dict) else ""
    if not answer.strip():
        raise RuntimeError(
            "Ollama returned an empty response."
        )

    metrics = {
        "model": result.get("model"),
        "total_seconds": result.get("total_duration", 0) / 1e9,
        "load_seconds": result.get("load_duration", 0) / 1e9,
        "prompt_tokens": result.get("prompt_eval_count", 0),
        "prompt_eval_seconds": result.get("prompt_eval_duration", 0) / 1e9,
        "output_tokens": result.get("eval_count", 0),
        "eval_seconds": result.get("eval_duration", 0) / 1e9,
        "done_reason": result.get("done_reason")
    }

    metrics["generation_tps"] = (
    metrics["output_tokens"] / metrics["eval_seconds"]
    if metrics["eval_seconds"] > 0 else 0
)
    print(repr(answer[-500:]))
    # if result.get("done_reason") == "length":
    #     raise RuntimeError(
    #         "LLM output reached the generation limit."
    #     )

    return answer, metrics


def _normalize_endpoint_result(
    parsed_answer: dict, endpoint: dict, endpoint_id: str
) -> dict:
    if not isinstance(parsed_answer, dict):
        raise ValueError(
            f"Phản hồi cho {endpoint_id} phải là một object JSON."
        )

    if "endpoint" in parsed_answer:
        endpoint_result = parsed_answer["endpoint"]
        if not isinstance(endpoint_result, dict):
            raise ValueError(
                f"Phản hồi cho {endpoint_id} phải có một object endpoint."
            )
    else:
        endpoint_result = parsed_answer

    if (
        "endpoint_id" in endpoint_result
        and endpoint_result["endpoint_id"] != endpoint_id
    ):
        raise ValueError(
            f"Endpoint trả về không khớp với endpoint đầu vào: {endpoint_id}."
        )

    endpoint_result = dict(endpoint_result)
    endpoint_result["endpoint_id"] = endpoint_id
    for field in ("path", "method", "operation_id", "summary"):
        if field in endpoint:
            endpoint_result[field] = endpoint[field]

    return endpoint_result


def process_endpoint(index: int, static_context: str, endpoint: dict, system_prompt: str, output_schema: dict) -> tuple[int, str, dict, str, dict]:
    endpoint_id = endpoint.get("endpoint_id", f"endpoint_{index}")
    user_prompt = build_user_prompt(static_context, endpoint)
    answer, metrics = call_ollama(
        system_prompt,
        user_prompt,
        output_schema,
        debug_prefix=f"{index:03d}",
        endpoint_id=endpoint_id,
    )
    parsed_answer = json.loads(answer)
    endpoint_result = _normalize_endpoint_result(
        parsed_answer, endpoint, endpoint_id
    )

    print(f"[{endpoint_id}] VALIDATION COMPLETED", flush=True)
    return index, endpoint_id, endpoint_result, answer, metrics


# ============================================================
# CHƯƠNG TRÌNH CHÍNH
# ============================================================

def main():
    print("========== AI-ASSISTED API VULNERABILITY SCANNER ==========")
    print(f"[PATH] Project directory : {PROJECT_DIR}")
    print(f"[PATH] Assembled         : {ASSEMBLE_DIR} | exists={ASSEMBLE_DIR.exists()}")
    print(f"[PATH] OpenAPI IR        : {IR_DIR} | exists={IR_DIR.exists()}")

    print("\n[STEP 1/4] Đọc prompt đã assemble...")
    assemble_data = read_prompt(ASSEMBLE_DIR)

    if not assemble_data:
        print("[ERROR] Không tìm thấy hoặc không đọc được file prompt .md.")
        return
    print("\n[STEP 2/4] Đọc dữ liệu OpenAPI IR...")
    ir_files = read_openapi(IR_DIR)

    if not ir_files:
        print("[ERROR] Không tìm thấy hoặc không đọc được file .json/.yaml.")
        return

    system_prompt = assemble_data
    endpoint_count = sum(len(ir_data["endpoints"]) for _, ir_data in ir_files)

    if endpoint_count == 0:
        print("[ERROR] Không tìm thấy endpoint nào trong OpenAPI IR.")
        return

    print("\n========== INPUT SUMMARY ==========")
    print(f"[INFO] Độ dài system prompt: {len(system_prompt):,} ký tự")
    print(f"[INFO] Số file OpenAPI IR:   {len(ir_files)}")
    print(f"[INFO] Số endpoint:          {endpoint_count}")

    print("\n[STEP 3/4] Gửi từng endpoint cho Ollama và theo dõi phản hồi...")
    try:
        with open(OUTPUT_SCHEMA_DIR, encoding="utf-8") as f:
            output_schema = json.load(f)

        endpoint_jobs = []
        current_index = 0
        for source, ir_data in ir_files:
            selector = APIContextSelector(ir_data)
            for endpoint in ir_data["endpoints"]:
                current_index += 1
                endpoint_id = endpoint.get("endpoint_id", f"endpoint_{current_index}")
                print(
                    f"\n[QUEUE {current_index}/{endpoint_count}] "
                    f"{endpoint_id} ({source.name})"
                )
                endpoint_jobs.append(
                    (current_index, source, selector, endpoint)
                )

        # results_by_index = {}
        # metrics_by_index = {}
        endpoint_results = list()
        endpoint_metrics = list()
        for index, source, selector, endpoint in endpoint_jobs:
            selected_context, debug = api_context_selector(
                selector,
                endpoint,
                hops=1,
            )
            # print(json.dumps(debug, ensure_ascii=False, indent=2))
            static_context = build_static_context(source, selected_context)
            _, endpoint_id, endpoint_result, _, metrics = process_endpoint(
                index,
                static_context,
                endpoint,
                system_prompt,
                output_schema,
            )
            # results_by_index[index] = {"endpoint": endpoint_result}
            # metrics_by_index[index] = {"endpoint_id": endpoint_id, **metrics}
            endpoint_results.append({"endpoint": endpoint_result})
            endpoint_metrics.append({"endpoint_id": endpoint_id, **metrics})
            
            print(f"\n[DONE {index}/{endpoint_count}] {endpoint_id}")
            print(json.dumps(metrics, ensure_ascii=False, indent=2))

        # endpoint_results = [
        #     results_by_index[index] for index in sorted(results_by_index)
        # ]
        # endpoint_metrics = [
        #     metrics_by_index[index] for index in sorted(metrics_by_index)
        # ]

        print("\n[STEP 4/4] Lưu kết quả...")
        titles = sorted({
            ir_data["title"]
            for _, ir_data in ir_files
            if isinstance(ir_data.get("title"), str) and ir_data["title"].strip()
        })
        ir_title = "_".join(titles) if titles else "untitled"
        output_directory = create_output_directory(MODEL, ir_title)
        result_path = output_directory / "result.json"
        debug_stat_path = output_directory / "debug.json"
        result_path.write_text(
            json.dumps({"endpoints": endpoint_results}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"[SUCCESS] Đã lưu kết quả vào {result_path}")

        debug_stat_path.write_text(
            json.dumps(endpoint_metrics, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"[DEBUG] Đã lưu thống kê vào {debug_stat_path}")

        print("[VALIDATION] Phản hồi JSON của tất cả endpoint hợp lệ.")

    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        print(f"\n[HTTP ERROR] Ollama trả về HTTP {error.code}: {details}")
    except urllib.error.URLError as error:
        print(f"\n[CONNECTION ERROR] Không kết nối được Ollama: {error}")
        print("[HINT] Kiểm tra Ollama đã chạy chưa và URL có đúng không.")
    except TimeoutError:
        print("\n[TIMEOUT] Ollama xử lý quá lâu (quá 600 giây).")
    except Exception as error:
        print(f"\n[ERROR] {type(error).__name__}: {error}")


if __name__ == "__main__":
    main()
