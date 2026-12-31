import argparse
from datetime import datetime
import http.client
import importlib
import json
# from jsonschema import Draft202012Validator
import urllib.request
import urllib.error
from pathlib import Path
from api_context_selector import (
    DEPENDENCY_HOPS,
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

# num_ctx chứa CẢ prompt lẫn đầu ra. Với GPU 6 GB: dùng qwen3:4b và bật nén KV cache trước khi mở Ollama
# (OLLAMA_FLASH_ATTENTION=1, OLLAMA_KV_CACHE_TYPE=q8_0), xem README mục 5.
NUM_CTX = 32768
NUM_PREDICT = 4096

# Ước lượng token từ số ký tự, hiệu chỉnh theo nhật ký llama3.1:8b trên vAmPI ngày 15/12/2026 (sai số khoảng 110 token);
# cộng thêm 3% vì qwen3:4b đếm nhiều token hơn một chút trên cùng prompt. Số thật là prompt_tokens trong debug.json.
USER_TOKENS_PER_CHAR = 0.2356
SYSTEM_TOKENS_PER_CHAR = 0.243
ESTIMATE_MARGIN = 1.03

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

    paths = [folder] if folder.is_file() else sorted(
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

class PromptTooLongError(RuntimeError):
    """Prompt không vừa num_ctx; gửi đi thì Ollama sẽ cắt ngầm và kết quả mất ngữ cảnh."""


def estimate_prompt_tokens(system_prompt: str, user_prompt: str) -> int:
    tokens = len(system_prompt) * SYSTEM_TOKENS_PER_CHAR + len(user_prompt) * USER_TOKENS_PER_CHAR
    return round(tokens * ESTIMATE_MARGIN)


def call_ollama(system_prompt: str, user_prompt: str, output_schema: dict, debug_prefix: str, endpoint_id: str,
                model: str = MODEL, num_ctx: int = NUM_CTX) -> tuple[str, dict]:

    estimated_tokens = estimate_prompt_tokens(system_prompt, user_prompt)
    if estimated_tokens + NUM_PREDICT > num_ctx:
        raise PromptTooLongError(
            f"Prompt ước lượng {estimated_tokens} token + {NUM_PREDICT} token đầu ra vượt num_ctx={num_ctx}."
        )

    payload = {
        "model": model,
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
        # Bản Ollama mới trả lỗi thay vì cắt prompt; bản cũ bỏ qua hai trường này.
        "truncate": False,
        "shift": False,
        "options": {
            "temperature": 0.1,
            "num_ctx": num_ctx,
            "num_predict": NUM_PREDICT,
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

    if SAVE_DEBUG_FILES:
        response_path = Path(f"debug_response_{debug_prefix}.json")
        response_path.write_text(
            json.dumps({"endpoint_id": endpoint_id, "response": result}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"[{endpoint_id}] DEBUG RESPONSE: {response_path.resolve()}", flush=True)

    if result.get("error"):
        raise RuntimeError(result["error"])

    if not result.get("done"):
        raise RuntimeError(
            "Ollama response did not complete."
        )

    message = result.get("message", {})
    answer = message.get("content", "") if isinstance(message, dict) else ""
    if SAVE_DEBUG_FILES:
        answer_path = Path(f"debug_answer_{debug_prefix}.txt")
        answer_path.write_text(
            f"===== ENDPOINT: {endpoint_id} =====\n{answer}",
            encoding="utf-8",
        )
        print(f"[{endpoint_id}] DEBUG ANSWER: {answer_path.resolve()}", flush=True)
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
        "done_reason": result.get("done_reason"),
        "estimated_prompt_tokens": estimated_tokens,
    }

    metrics["generation_tps"] = (
    metrics["output_tokens"] / metrics["eval_seconds"]
    if metrics["eval_seconds"] > 0 else 0
)
    print(f"[{endpoint_id}] GENERATED ANSWER:\n{answer}", flush=True)
    if metrics["prompt_tokens"] + metrics["output_tokens"] >= num_ctx:
        raise PromptTooLongError(
            f"Đã dùng hết num_ctx={num_ctx} (prompt {metrics['prompt_tokens']}, đầu ra {metrics['output_tokens']}); "
            "kết quả có thể đã bị cắt."
        )
    if result.get("done_reason") == "length":
        raise RuntimeError(f"Đầu ra chạm giới hạn {NUM_PREDICT} token, JSON không trọn vẹn.")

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


def process_endpoint(index: int, static_context: str, endpoint: dict, system_prompt: str, output_schema: dict,
                     model: str = MODEL, num_ctx: int = NUM_CTX) -> tuple[int, str, dict, str, dict]:
    endpoint_id = endpoint.get("endpoint_id", f"endpoint_{index}")
    user_prompt = build_user_prompt(static_context, endpoint)
    answer, metrics = call_ollama(
        system_prompt,
        user_prompt,
        output_schema,
        debug_prefix=f"{index:03d}",
        endpoint_id=endpoint_id,
        model=model,
        num_ctx=num_ctx,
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

def write_json(path: Path, data) -> None:
    """Ghi qua file tạm rồi đổi tên, để bị ngắt giữa chừng cũng không hỏng file đã có."""
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(path)


def archive_previous_run(output_directory: Path) -> None:
    """Đổi tên kết quả của lượt trước (thêm thời điểm ghi) để lượt mới không ghi đè."""
    previous = output_directory / "result.json"
    if not previous.exists():
        return
    stamp = datetime.fromtimestamp(previous.stat().st_mtime).strftime("%Y%m%d_%H%M%S")
    for name in ("result", "debug", "run_config"):
        path = output_directory / f"{name}.json"
        if path.exists():
            path.replace(output_directory / f"{name}_{stamp}.json")
    print(f"[ARCHIVE] Lượt trước được giữ với hậu tố _{stamp}")


def loaded_model_status(model: str) -> dict:
    """Hỏi Ollama mô hình đang nằm bao nhiêu phần trên GPU, để ghi vào nhật ký."""
    try:
        with urllib.request.urlopen(OLLAMA_URL.replace("/api/chat", "/api/ps"), timeout=10) as response:
            models = json.loads(response.read().decode("utf-8")).get("models", [])
    except (OSError, ValueError):
        return {}
    for item in models:
        if model in (item.get("name"), item.get("model")):
            size, vram = item.get("size", 0), item.get("size_vram", 0)
            return {
                "size_bytes": size,
                "size_vram_bytes": vram,
                "gpu_percent": round(100 * vram / size, 1) if size else None,
                "quantization": item.get("details", {}).get("quantization_level"),
            }
    return {}


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Chạy suy luận LLM cho từng operation của MỘT đặc tả.")
    parser.add_argument("--ir", type=Path, default=IR_DIR,
                        help="File IR, hoặc thư mục chứa đúng một file IR (ví dụ ../web/ir/restaurant).")
    parser.add_argument("--model", default=MODEL, help=f"Mô hình Ollama (mặc định {MODEL}).")
    parser.add_argument("--num-ctx", type=int, default=NUM_CTX, help=f"Cửa sổ ngữ cảnh (mặc định {NUM_CTX}).")
    parser.add_argument("--resume", type=Path,
                        help="File result.json của lượt trước: giữ các operation đã xong, chỉ chạy phần còn thiếu.")
    parser.add_argument("--dry-run", action="store_true",
                        help="Chỉ ước lượng số token của từng operation, không gọi Ollama.")
    return parser.parse_args()


def main() -> int:
    args = parse_arguments()
    print("========== AI-ASSISTED API VULNERABILITY SCANNER ==========")
    print(f"[PATH] Assembled         : {ASSEMBLE_DIR} | exists={ASSEMBLE_DIR.exists()}")
    print(f"[PATH] OpenAPI IR        : {args.ir} | exists={args.ir.exists()}")
    print(f"[CONFIG] model={args.model} | num_ctx={args.num_ctx} | num_predict={NUM_PREDICT}")

    print("\n[STEP 1/3] Đọc prompt đã assemble...")
    system_prompt = read_prompt(ASSEMBLE_DIR)
    if not system_prompt:
        print("[ERROR] Không tìm thấy hoặc không đọc được file prompt .md.")
        return 1

    print("\n[STEP 2/3] Đọc dữ liệu OpenAPI IR...")
    ir_files = read_openapi(args.ir)
    if not ir_files:
        print("[ERROR] Không tìm thấy hoặc không đọc được file .json/.yaml.")
        return 1
    if len(ir_files) > 1:
        # Bước kịch bản hóa đọc một IR và một result; gộp nhiều đặc tả vào một result sẽ bị từ chối.
        print("[ERROR] Mỗi lượt chỉ chạy một đặc tả. Chọn một file bằng --ir:")
        for path, _ in ir_files:
            print(f"        --ir {path}")
        return 1

    source, ir_data = ir_files[0]
    endpoints = ir_data["endpoints"]
    if not endpoints:
        print("[ERROR] Không tìm thấy endpoint nào trong OpenAPI IR.")
        return 1

    output_schema = json.loads(OUTPUT_SCHEMA_DIR.read_text(encoding="utf-8"))
    selector = APIContextSelector(ir_data)
    total = len(endpoints)

    def build_context(endpoint: dict) -> tuple[str, dict]:
        selected_context, debug = api_context_selector(selector, endpoint, hops=DEPENDENCY_HOPS)
        return build_static_context(source, selected_context), debug

    if args.dry_run:
        too_long = 0
        for endpoint in endpoints:
            static_context, debug = build_context(endpoint)
            tokens = estimate_prompt_tokens(system_prompt, build_user_prompt(static_context, endpoint))
            fits = tokens + NUM_PREDICT <= args.num_ctx
            too_long += not fits
            print(f"{'OK  ' if fits else 'VƯỢT'} {tokens:>6} token | {debug['selected_count']:>2}/{total} operation "
                  f"| {endpoint['endpoint_id']}")
        print(f"\n[DRY RUN] {total - too_long}/{total} operation vừa num_ctx={args.num_ctx}.")
        return 0 if too_long == 0 else 1

    results, metrics_by_id = {}, {}
    if args.resume:
        known = {endpoint["endpoint_id"] for endpoint in endpoints}
        for entry in json.loads(args.resume.read_text(encoding="utf-8-sig"))["endpoints"]:
            results[entry["endpoint"]["endpoint_id"]] = entry
        if results.keys() - known:
            print(f"[ERROR] {args.resume} không thuộc đặc tả này: {sorted(results.keys() - known)[:3]}")
            return 1
        previous_stat = args.resume.with_name(args.resume.name.replace("result", "debug", 1))
        if previous_stat != args.resume and previous_stat.exists():
            for item in json.loads(previous_stat.read_text(encoding="utf-8-sig")):
                if item["endpoint_id"] in results:
                    metrics_by_id[item["endpoint_id"]] = item
        print(f"[RESUME] Giữ {len(results)} operation đã xong từ {args.resume}")

    output_directory = create_output_directory(args.model, ir_data.get("title") or source.stem)
    archive_previous_run(output_directory)
    result_path = output_directory / "result.json"
    debug_stat_path = output_directory / "debug.json"
    config_path = output_directory / "run_config.json"
    failures = {}

    def save() -> None:
        order = [endpoint["endpoint_id"] for endpoint in endpoints]
        write_json(result_path, {"endpoints": [results[key] for key in order if key in results]})
        write_json(debug_stat_path, [metrics_by_id[key] for key in order if key in metrics_by_id])
        write_json(config_path, {
            "ir": str(source),
            "model": args.model,
            "num_ctx": args.num_ctx,
            "num_predict": NUM_PREDICT,
            "context_selection": {"hops": DEPENDENCY_HOPS},
            "resumed_from": str(args.resume) if args.resume else None,
            "ollama": model_status,
            "total_operations": total,
            "completed": len(results),
            "failed": failures,
        })

    print("\n[STEP 3/3] Gửi từng endpoint cho Ollama; lưu lại sau mỗi operation...")
    model_status = {}
    for index, endpoint in enumerate(endpoints, 1):
        endpoint_id = endpoint["endpoint_id"]
        if endpoint_id in results:
            continue
        print(f"\n[{index}/{total}] {endpoint_id}")
        static_context, debug = build_context(endpoint)
        try:
            _, _, endpoint_result, _, metrics = process_endpoint(
                index, static_context, endpoint, system_prompt, output_schema,
                model=args.model, num_ctx=args.num_ctx,
            )
        except urllib.error.HTTPError as error:
            failures[endpoint_id] = f"HTTP {error.code}: {error.read().decode('utf-8', errors='replace')}"
        except TimeoutError:
            failures[endpoint_id] = "Ollama xử lý quá 600 giây."
        except (OSError, http.client.HTTPException) as error:
            # Ollama không chạy thì mọi operation sau cũng lỗi: dừng, giữ phần đã lưu.
            print(f"[CONNECTION ERROR] Không kết nối được Ollama: {error}")
            failures[endpoint_id] = f"Mất kết nối: {error}"
            save()
            break
        except (RuntimeError, ValueError) as error:
            failures[endpoint_id] = f"{type(error).__name__}: {error}"
        else:
            results[endpoint_id] = {"endpoint": endpoint_result}
            metrics_by_id[endpoint_id] = {"endpoint_id": endpoint_id, **metrics,
                                          "selected_operations": debug["selected_count"]}
            print(json.dumps(metrics, ensure_ascii=False, indent=2))
            if not model_status:
                model_status = loaded_model_status(args.model)
                if model_status.get("gpu_percent") not in (None, 100.0):
                    print(f"[WARNING] Chỉ {model_status['gpu_percent']}% mô hình nằm trên GPU: sẽ chậm, "
                          "thời gian đo không đại diện. Giảm --num-ctx hoặc bật nén KV cache.")
        if endpoint_id in failures:
            print(f"[FAILED] {endpoint_id}: {failures[endpoint_id]}")
        save()

    print(f"\n[RESULT] {len(results)}/{total} operation có kết quả -> {result_path}")
    print(f"[DEBUG]  {debug_stat_path}\n[CONFIG] {config_path}")
    if len(results) < total:
        print(f"[ERROR] Còn {total - len(results)} operation chưa có kết quả. Chạy tiếp phần thiếu bằng:\n"
              f"        python test_prompt.py --ir {args.ir} --resume {result_path}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
