import json
# from jsonschema import Draft202012Validator
import time
import urllib.request
import urllib.error
from pathlib import Path


# ============================================================
# CẤU HÌNH
# ============================================================

# test_prompt.py nằm trong thư mục prompt_architecture,
# vì vậy đi lên một cấp để tới thư mục gốc của project.
PROJECT_DIR = Path(__file__).resolve().parent

OUTPUT_SCHEMA_DIR = PROJECT_DIR / "layers" / "04_output.schema.json"
ASSEMBLE_DIR = PROJECT_DIR / "assembled"
IR_DIR = PROJECT_DIR / "openapi_ir"

OLLAMA_URL = "http://localhost:11434/api/chat"

# Bật/tắt việc lưu prompt và phản hồi thô để debug
SAVE_DEBUG_FILES = True


SYSTEM_PROMPT = """
Bạn là chuyên gia kiểm thử bảo mật API.
Phân tích dữ liệu OpenAPI để tìm dấu hiệu tiềm ẩn lỗ hổng thuộc các hệ:
- BOLA
- BFLA
- BOPLA

Chỉ dựa trên bằng chứng trong dữ liệu. Nếu chưa đủ thông tin để xác nhận,
hãy ghi rõ là nguy cơ cần kiểm thử, không khẳng định API có lỗ hổng.

Trả lời bằng tiếng Anh, ưu tiên JSON với các trường:
summary, findings.
Mỗi finding gồm:
vulnerability_type, method, endpoint, evidence, reason,
test_steps, expected_secure_behavior.

Trong trường reason, hãy giải thích ngắn gọn mối liên hệ giữa evidence
và nguy cơ bảo mật. Không tự tạo endpoint hoặc bằng chứng.
""".strip()


# ============================================================
# ĐỌC DỮ LIỆU ĐẦU VÀO
# ============================================================

def read_openapi(folder: Path) -> list[str]:
    """Đọc các file .json và .yaml trong folder và các folder con."""
    contents = []

    if not folder.exists():
        print(f"[WARNING] Không tìm thấy folder OpenAPI IR: {folder}")
        return contents

    paths = sorted(
        p for p in folder.rglob("*")
        if p.is_file() and p.suffix.lower() in {".json", ".yaml"}
    )

    print(f"[INFO] Tìm thấy {len(paths)} file OpenAPI IR.")

    for path in paths:
        try:
            text = path.read_text(encoding="utf-8-sig")
            contents.append(f"\n--- FILE: {path} ---\n{text}")
            print(f"[READ] {path}")
        except Exception as error:
            print(f"[SKIP] {path}: {error}")

    return contents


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

def call_ollama(user_prompt: str, output_schema: dict) -> tuple[str, dict]:

    payload = {
        "model": "llama3.1:8b",
        "keep_alive": "60m",
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": user_prompt
            },
        ],
        "stream": True,
        
        # Structured Output
        "format": output_schema,

        "options": {
            "temperature": 0,
            "num_ctx": 40960
        },
    }

    if SAVE_DEBUG_FILES:
        Path("debug_prompt.txt").write_text(
            "===== SYSTEM PROMPT =====\n"
            + SYSTEM_PROMPT
            + "\n\n===== USER PROMPT =====\n"
            + user_prompt,
            encoding="utf-8",
        )

        Path("debug_payload.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        print("[DEBUG] Đã lưu prompt và payload.")

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    print(f"\n[OLLAMA] Model: llama3.1:8b")
    print(f"[OLLAMA] Endpoint: {OLLAMA_URL}")
    print("[OLLAMA] Output mode: JSON Schema")
    print("[OLLAMA] Đang gửi prompt...")

    print("\n========== PHẢN HỒI TỪ LLM (STREAM) ==========\n")

    start_time = time.perf_counter()
    response_parts = []
    final_chunk = {}

    with urllib.request.urlopen(request, timeout=600) as response:

        for raw_line in response:
            if not raw_line.strip():
                continue

            chunk = json.loads(
                raw_line.decode("utf-8")
            )

            # Kiểm tra lỗi trong streaming response
            if chunk.get("error"):
                raise RuntimeError(chunk["error"])

            message = chunk.get("message", {})
            token_text = message.get("content", "")

            if token_text:
                print(token_text, end="", flush=True)
                response_parts.append(token_text)

            if chunk.get("done"):
                final_chunk = chunk
                break

    elapsed = time.perf_counter() - start_time
    answer = "".join(response_parts)

    # Kiểm tra stream đã hoàn thành
    if not final_chunk:
        raise RuntimeError(
            "Ollama stream ended without a final chunk."
        )

    if not answer.strip():
        raise RuntimeError(
            "Ollama returned an empty response."
        )

    print("\n\n========== KẾT THÚC PHẢN HỒI ==========")
    print(f"[DEBUG] Thời gian gọi model: {elapsed:.2f} giây")

    stats = {
        "done_reason": final_chunk.get("done_reason"),
        "total_duration_ns": final_chunk.get("total_duration"),
        "load_duration_ns": final_chunk.get("load_duration"),
        "prompt_eval_count": final_chunk.get("prompt_eval_count"),
        "prompt_eval_duration_ns": final_chunk.get(
            "prompt_eval_duration"
        ),
        "eval_count": final_chunk.get("eval_count"),
        "eval_duration_ns": final_chunk.get(
            "eval_duration"
        ),
        "elapsed_seconds": round(elapsed, 2),
    }

    print("\n========== THỐNG KÊ ==========")
    print(json.dumps(stats, ensure_ascii=False, indent=2))

    if stats["done_reason"] == "length":
        raise RuntimeError(
            "LLM output reached the generation limit."
        )

    return answer, stats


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
    ir_data = read_openapi(IR_DIR)

    if not ir_data:
        print("[ERROR] Không tìm thấy hoặc không đọc được file .json/.yaml.")
        return

    user_prompt = f"""
Phân tích dữ liệu từ hai nguồn dưới đây để phát hiện dấu hiệu
BOLA, BFLA và BOPLA.

## ASSEMBLE
{assemble_data}

## OPENAPI IR
{''.join(ir_data)}
""".strip()

    print("\n========== INPUT SUMMARY ==========")
    print(f"[INFO] Độ dài system prompt: {len(SYSTEM_PROMPT):,} ký tự")
    print(f"[INFO] Độ dài user prompt:   {len(user_prompt):,} ký tự")
    print(f"[INFO] Số file OpenAPI IR:   {len(ir_data)}")

    print("\n[STEP 3/4] Gửi dữ liệu cho Ollama và theo dõi phản hồi...")
    try:
        with open(OUTPUT_SCHEMA_DIR, encoding="utf-8") as f:
            output_schema = json.load(f)
        
        answer, stats = call_ollama(user_prompt, output_schema)

        print("\n[STEP 4/4] Lưu kết quả...")
        Path("result.json").write_text(answer, encoding="utf-8")
        print("[SUCCESS] Đã lưu kết quả vào result.json")

        if SAVE_DEBUG_FILES:
            Path("debug_stats.json").write_text(
                json.dumps(stats, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            print("[DEBUG] Đã lưu thống kê vào debug_stats.json")

        # Kiểm tra phản hồi có phải JSON hợp lệ không.
        try:
            parsed = json.loads(answer)
            print("[VALIDATION] Phản hồi là JSON hợp lệ.")
            print(f"[VALIDATION] Kiểu dữ liệu JSON: {type(parsed).__name__}")
        except json.JSONDecodeError as error:
            print(f"[VALIDATION WARNING] Phản hồi chưa phải JSON hợp lệ: {error}")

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
