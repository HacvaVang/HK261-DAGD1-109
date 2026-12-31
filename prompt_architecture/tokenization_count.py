"""Compare full-IR and selected-context input tokens without running an LLM.

Run from the repository root:
    python prompt_architecture/tokenization_count.py
    python prompt_architecture/tokenization_count.py --ir path/to/ir.json

Requires transformers (and PyYAML for YAML IR). The first run downloads only
the Qwen tokenizer, not model weights.
"""

import argparse
import json
import sys
from pathlib import Path

if __package__:
    # prompt.py uses sibling imports when loaded, including in module mode.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from api_context_selector import DEPENDENCY_HOPS, APIContextSelector, api_context_selector
from prompt import ASSEMBLE_DIR, IR_DIR, build_static_context, build_user_prompt, read_openapi, read_prompt


MODEL = "Qwen/Qwen3-4B"
OUTPUT_DIR = Path(__file__).resolve().parent
SYSTEM_PROMPT_FILE = None  # Set to a Path to override the latest assembled prompt.
LOCAL_FILES_ONLY = False  # True uses only cached tokenizer files.


def count(system_prompt, user_prompt, tokenizer):
    """Count the complete chat input, including the generation prompt."""
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    token_ids = tokenizer.apply_chat_template(
        messages,
        tokenize=True,
        return_dict=False,
        add_generation_prompt=True,
        truncation=False,
        enable_thinking=True,
    )
    return len(token_ids)


def summarize(rows):
    """Use summed request tokens for the overall percentage reduction."""
    without = sum(row["without_selector_tokens"] for row in rows)
    with_selector = sum(row["with_selector_tokens"] for row in rows)
    return {
        "requests": len(rows),
        "without_selector_tokens": without,
        "with_selector_tokens": with_selector,
        "tokens_saved": without - with_selector,
        "reduction_percent": round(100 * (without - with_selector) / without, 2) if without else 0.0,
    }


def compare_ir(source, ir_data, system_prompt, tokenizer, hops=DEPENDENCY_HOPS, on_operation=None):
    selector = APIContextSelector(ir_data)
    full_context = build_static_context(source, ir_data)
    rows = []
    for endpoint in ir_data["endpoints"]:
        selected, debug = api_context_selector(selector, endpoint, hops=hops)
        without = count(
            system_prompt, build_user_prompt(full_context, endpoint), tokenizer
        )
        with_selector = count(
            system_prompt,
            build_user_prompt(build_static_context(source, selected), endpoint),
            tokenizer,
        )
        row = {
            "endpoint_id": endpoint["endpoint_id"],
            "original_operations": debug["original_count"],
            "selected_operations": debug["selected_count"],
            "without_selector_tokens": without,
            "with_selector_tokens": with_selector,
            "tokens_saved": without - with_selector,
            "reduction_percent": round(100 * (without - with_selector) / without, 2) if without else 0.0,
        }
        rows.append(row)
        if on_operation is not None:
            on_operation(row)
        print(
            f"{without:>10,} {with_selector:>10,} {row['tokens_saved']:>10,} "
            f"{row['reduction_percent']:>7.2f}% "
            f"{debug['selected_count']:>3}/{debug['original_count']:<3} "
            f"{endpoint['endpoint_id']}",
            flush=True,
        )
    return {"source": str(source), "endpoints": rows, "summary": summarize(rows)}


def write_report(path, report):
    """Replace the report atomically after each completed operation."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ir", type=Path, default=IR_DIR, help="IR file or directory (all valid IR files are compared).")
    parser.add_argument("--output", type=Path, default=OUTPUT_DIR, help="Output directory for tokenization_count_<filename>.json reports.")
    args = parser.parse_args()
    try:
        system_prompt = (
            SYSTEM_PROMPT_FILE.read_text(encoding="utf-8-sig")
            if SYSTEM_PROMPT_FILE else read_prompt(ASSEMBLE_DIR)
        )
        if not system_prompt.strip():
            raise ValueError("No system prompt found; set SYSTEM_PROMPT_FILE or assemble a prompt first.")
        ir_files = read_openapi(args.ir)
        if not ir_files:
            raise ValueError(f"No valid OpenAPI IR files found in {args.ir}")
        try:
            from transformers import AutoTokenizer
        except ModuleNotFoundError as error:
            raise RuntimeError("Install the tokenizer dependency: python -m pip install transformers") from error
        tokenizer = AutoTokenizer.from_pretrained(MODEL, local_files_only=LOCAL_FILES_ONLY)
        reports = []
        report_metadata = {
            "model": MODEL,
            "system_prompt": str(SYSTEM_PROMPT_FILE) if SYSTEM_PROMPT_FILE else "latest assembled Markdown",
            "dependency_hops": DEPENDENCY_HOPS,
            "chat_template": {"return_dict": False, "add_generation_prompt": True, "truncation": False, "enable_thinking": True},
            "count_scope": "Complete system + user chat input per target, including IR, ODG, resource tree and generation prompt; no output tokens.",
        }
        for source, ir_data in ir_files:
            print(f"\n{source}\n   Without       With      Saved Reduction Selected Endpoint")
            file_report = {"source": str(source), "endpoints": [], "summary": summarize([])}
            reports.append(file_report)
            output_path = args.output / f"tokenization_count_{source.stem}.json"
            report = {**report_metadata, "files": [file_report], "summary": summarize([])}

            def save_operation(row):
                file_report["endpoints"].append(row)
                file_report["summary"] = summarize(file_report["endpoints"])
                report["summary"] = file_report["summary"]
                write_report(output_path, report)

            compare_ir(source, ir_data, system_prompt, tokenizer, on_operation=save_operation)
            print(f"Report: {output_path.resolve()}")
        summary = summarize([operation for item in reports for operation in item["endpoints"]])
        print(f"\nTotal without selector: {summary['without_selector_tokens']:,}")
        print(f"Total with selector:    {summary['with_selector_tokens']:,}")
        print(f"Saved: {summary['tokens_saved']:,} tokens ({summary['reduction_percent']:.2f}%)")
    except (OSError, ValueError, RuntimeError, KeyError) as error:
        parser.exit(1, f"Error: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
