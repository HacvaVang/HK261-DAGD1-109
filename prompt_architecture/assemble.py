#!/usr/bin/env python3
"""
Assemble các layer thành một prompt hoàn chỉnh.

Cấu trúc:
    layers/
    ├── 01_system_prompt.md
    ├── 02_few_shot/
    │   ├── bola.jsonl
    │   ├── bfla.jsonl
    │   ├── mass_assignment.jsonl
    │   └── excessive_data_exposure.jsonl
    ├── 03_cot_template.md
    └── 04_output_schema.json

Ví dụ:
    # Mặc định: gộp cả 4 layer
    python3 assemble.py --version v1

    # Chỉ gộp System Prompt và CoT
    python3 assemble.py --version v1 --no-few-shot --no-output-schema

    # Chỉ gộp Few-shot và Output Schema
    python3 assemble.py --version v2 \
        --no-system-prompt --no-cot-template

    # Chọn nhóm Few-shot cụ thể
    python3 assemble.py --version v3 \
        --categories bola bfla

    # Tắt một layer bằng flag
    python3 assemble.py --version v4 --no-system-prompt

    # Hiển thị trợ giúp
    python3 assemble.py --help
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT_DIR = Path(__file__).resolve().parent
LAYERS_DIR = ROOT_DIR / "layers"
OUTPUT_DIR = ROOT_DIR / "assembled"

ALL_CATEGORIES = [
    "bola",
    "bfla",
    "mass_assignment",
    "excessive_data_exposure",
]

LAYER_FILES = {
    "system_prompt": LAYERS_DIR / "01_system_prompt.md",
    "cot_template": LAYERS_DIR / "03_cot_template.md",
    "output_schema": LAYERS_DIR / "04_output_schema.json",
}


# ============================================================
# 2. LOAD LAYER FUNCTIONS
# ============================================================

def read_text_file(path: Path) -> str:
    """Đọc nội dung file UTF-8. Báo lỗi nếu file không tồn tại."""
    if not path.exists():
        raise FileNotFoundError(f"Không tìm thấy file: {path}")

    return path.read_text(encoding="utf-8").strip()


def load_system_prompt() -> str:
    """Layer 1: System Prompt."""
    return read_text_file(LAYER_FILES["system_prompt"])


def load_few_shot(categories: list[str]) -> str:
    """
    Layer 2: Few-shot Examples.

    Đọc các file JSONL tương ứng với category được chọn.
    Mỗi dòng trong file phải là một JSON object.
    """
    blocks = []

    for category in categories:
        file_path = LAYERS_DIR / "02_few_shot" / f"{category}.jsonl"

        if not file_path.exists():
            print(
                f"[WARNING] Không tìm thấy Few-shot: {file_path}. "
                "Bỏ qua category này.",
                file=sys.stderr,
            )
            continue

        examples = []

        with file_path.open("r", encoding="utf-8") as file:
            for line_number, line in enumerate(file, start=1):
                if not line.strip():
                    continue

                try:
                    examples.append(json.loads(line))
                except json.JSONDecodeError as error:
                    raise ValueError(
                        f"JSON không hợp lệ tại {file_path}, "
                        f"dòng {line_number}: {error}"
                    ) from error

        if not examples:
            print(
                f"[WARNING] Không có example trong {file_path}.",
                file=sys.stderr,
            )
            continue

        blocks.append(f"### Ví dụ cho nhóm: {category.upper()}\n")

        for index, example in enumerate(examples, start=1):
            required_fields = [
                "type",
                "input",
                "reasoning_trace",
                "label",
                "confidence",
            ]

            missing_fields = [
                field for field in required_fields
                if field not in example
            ]

            if missing_fields:
                raise ValueError(
                    f"Example {index} trong {file_path} "
                    f"thiếu các trường: {', '.join(missing_fields)}"
                )

            input_data = json.dumps(
                example["input"],
                ensure_ascii=False,
                indent=2,
            )

            blocks.append(
                f"#### Example {index}\n"
                f"- Type: {example['type']}\n"
                f"- Input:\n"
                f"```json\n{input_data}\n```\n"
                f"- Reasoning:\n"
                f"{example['reasoning_trace']}\n\n"
                f"- Label: {example['label']}\n"
                f"- Confidence: {example['confidence']}\n"
            )

    return "\n".join(blocks).strip()


def load_cot_template() -> str:
    """Layer 3: Chain-of-Thought Template."""
    return read_text_file(LAYER_FILES["cot_template"])


def load_output_schema() -> str:
    """Layer 4: Output Schema."""
    return read_text_file(LAYER_FILES["output_schema"])


# ============================================================
# 3. ASSEMBLY FUNCTIONS
# ============================================================

def add_section(title: str, content: str) -> str:
    """Tạo một section thống nhất cho prompt."""
    return f"# {title}\n\n{content.strip()}"


def assemble_prompt(args: argparse.Namespace) -> str:
    """
    Gộp các layer được bật thành một prompt hoàn chỉnh.

    Layer được thêm theo đúng thứ tự:
        1. System Prompt
        2. Few-shot Examples
        3. CoT Template
        4. Output Schema
    """
    sections = []

    # Layer 1: System Prompt
    if args.system_prompt:
        content = load_system_prompt()
        sections.append(
            add_section("LAYER 1 — SYSTEM PROMPT", content)
        )

    # Layer 2: Few-shot Examples
    if args.few_shot:
        content = load_few_shot(args.categories)

        if content:
            sections.append(
                add_section("LAYER 2 — FEW-SHOT EXAMPLES", content)
            )
        else:
            print(
                "[WARNING] Few-shot được bật nhưng không có example hợp lệ.",
                file=sys.stderr,
            )

    # Layer 3: Chain-of-Thought Template
    if args.cot_template:
        content = load_cot_template()
        sections.append(
            add_section("LAYER 3 — CHAIN-OF-THOUGHT TEMPLATE", content)
        )

    # Layer 4: Output Schema
    if args.output_schema:
        content = load_output_schema()
        sections.append(
            "# LAYER 4 — OUTPUT SCHEMA (JSON, BẮT BUỘC TUÂN THEO)\n\n"
            f"```json\n{content}\n```"
        )

    if not sections:
        raise ValueError(
            "Bạn chưa bật layer nào. "
            "Hãy bật ít nhất một layer để tạo prompt."
        )

    # Metadata
    timestamp = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")

    enabled_layers = [
        name
        for name, enabled in [
            ("system_prompt", args.system_prompt),
            ("few_shot", args.few_shot),
            ("cot_template", args.cot_template),
            ("output_schema", args.output_schema),
        ]
        if enabled
    ]

    metadata = [
        "<!-- ASSEMBLED PROMPT -->",
        f"<!-- Version: {args.version} -->",
        f"<!-- Timestamp: {timestamp} -->",
        f"<!-- Categories: {', '.join(args.categories) if args.few_shot else 'N/A'} -->",
        f"<!-- Enabled layers: {', '.join(enabled_layers)} -->",
    ]

    return "\n".join(metadata) + "\n\n" + "\n\n---\n\n".join(sections) + "\n"


def save_prompt(prompt: str, version: str) -> Path:
    """Lưu prompt vào thư mục assembled/ với version và timestamp."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().astimezone().strftime("%Y%m%d_%H%M%S")
    output_file = OUTPUT_DIR / f"{version}_{timestamp}.md"

    output_file.write_text(prompt, encoding="utf-8")

    return output_file


# ============================================================
# 4. ARGUMENT PARSER
# ============================================================

def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gộp các layer thành một AI prompt hoàn chỉnh.",
        formatter_class=argparse.RawTextHelpFormatter,
        epilog="""
Ví dụ:
  python3 assemble.py --version v1

  python3 assemble.py --version v1 --no-few-shot

  python3 assemble.py --version v2 \\
      --no-system-prompt --no-output-schema

  python3 assemble.py --version v3 --categories bola bfla
        """,
    )

    # Version
    parser.add_argument(
        "--version",
        required=True,
        help="Tên version, ví dụ: v1, v2, v3-cot-fix.",
    )

    # Layer flags: mặc định tất cả đều được bật.
    # Dùng --no-<flag> để tắt từng layer.
    parser.add_argument(
        "--system-prompt",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Bật/tắt Layer 1: System Prompt (mặc định: bật).",
    )

    parser.add_argument(
        "--few-shot",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Bật/tắt Layer 2: Few-shot Examples (mặc định: bật).",
    )

    parser.add_argument(
        "--cot-template",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Bật/tắt Layer 3: CoT Template (mặc định: bật).",
    )

    parser.add_argument(
        "--output-schema",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Bật/tắt Layer 4: Output Schema (mặc định: bật).",
    )

    # Few-shot categories
    parser.add_argument(
        "--categories",
        nargs="+",
        choices=ALL_CATEGORIES,
        default=ALL_CATEGORIES,
        metavar="CATEGORY",
        help=(
            "Các nhóm Few-shot muốn sử dụng. "
            f"Mặc định: {' '.join(ALL_CATEGORIES)}."
        ),
    )

    return parser.parse_args()


# ============================================================
# 5. MAIN
# ============================================================

def main() -> None:
    args = parse_arguments()

    try:
        print("=" * 60)
        print("AI PROMPT ASSEMBLER")
        print("=" * 60)

        print(f"Version       : {args.version}")
        print(f"System Prompt : {'ON' if args.system_prompt else 'OFF'}")
        print(f"Few-shot      : {'ON' if args.few_shot else 'OFF'}")
        print(f"CoT Template  : {'ON' if args.cot_template else 'OFF'}")
        print(f"Output Schema : {'ON' if args.output_schema else 'OFF'}")

        if args.few_shot:
            print(f"Categories    : {', '.join(args.categories)}")

        print("-" * 60)

        prompt = assemble_prompt(args)
        output_file = save_prompt(prompt, args.version)

        print("[SUCCESS] Đã assemble prompt thành công!")
        print(f"[OUTPUT]  {output_file}")
        print(f"[SIZE]    {len(prompt):,} characters")
        print("=" * 60)

    except (FileNotFoundError, ValueError) as error:
        print(f"[ERROR] {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
