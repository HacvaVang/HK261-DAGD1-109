#!/usr/bin/env python3
"""
Ghep 4 layer (system prompt, few-shot, CoT template, output schema)
thanh 1 prompt hoan chinh, luu vao assembled/ voi ten co version + timestamp.

Cach dung:
    python3 assemble.py --version v1
    python3 assemble.py --version v1 --categories bola bfla
"""

import argparse
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent
LAYERS = ROOT / "layers"
OUT_DIR = ROOT / "assembled"

ALL_CATEGORIES = ["bola", "bfla", "mass_assignment"]


def load_few_shot(categories):
    blocks = []
    for cat in categories:
        path = LAYERS / "02_few_shot" / f"{cat}.jsonl"
        if not path.exists():
            print(f"[canh bao] khong tim thay {path}, bo qua.")
            continue
        with open(path, encoding="utf-8") as f:
            examples = [json.loads(line) for line in f if line.strip()]
        blocks.append(f"### Vi du cho nhom: {cat.upper()}\n")
        for ex in examples:
            blocks.append(
                f"- [{ex['type']}] Input: {json.dumps(ex['input'], ensure_ascii=False)}\n"
                f"  Reasoning: {ex['reasoning_trace']}\n"
                f"  Label: {ex['label']} | Confidence: {ex['confidence']}\n"
            )
    return "\n".join(blocks)


def assemble(version: str, categories):
    system_prompt = (LAYERS / "01_system_prompt.md").read_text(encoding="utf-8")
    few_shot = load_few_shot(categories)
    cot_template = (LAYERS / "03_cot_template.md").read_text(encoding="utf-8")
    output_schema = (LAYERS / "04_output_schema.json").read_text(encoding="utf-8")

    assembled = f"""<!-- ASSEMBLED PROMPT | version={version} | date={date.today()} -->
<!-- categories={','.join(categories)} -->

{system_prompt}

---

# LAYER 2 — FEW-SHOT EXAMPLES

{few_shot}

---

{cot_template}

---

# LAYER 4 — OUTPUT SCHEMA (JSON, bat buoc tuan theo)

```json
{output_schema}
```
"""

    OUT_DIR.mkdir(exist_ok=True)
    out_path = OUT_DIR / f"{version}_{date.today()}.md"
    out_path.write_text(assembled, encoding="utf-8")
    print(f"Da ghep xong -> {out_path}")
    return out_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", required=True, help="ten version, vd v1, v2-cot-fix")
    parser.add_argument(
        "--categories",
        nargs="+",
        default=ALL_CATEGORIES,
        choices=ALL_CATEGORIES,
        help="chon nhom few-shot muon dua vao (mac dinh: ca 3 nhom)",
    )
    args = parser.parse_args()
    assemble(args.version, args.categories)
