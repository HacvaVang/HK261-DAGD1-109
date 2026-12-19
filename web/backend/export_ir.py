"""
Xuất IR của ba lab ra web/ir/<lab>/<lab>.json để khối suy luận LLM và kịch bản hóa dùng làm đầu vào.
Chạy từ thư mục backend/:   python export_ir.py

Khác với response của POST /parsers/parse-swagger ở đúng một chỗ: dependency_stats có dạng
{"edges": [danh sách cạnh], "stats": {...}}, là dạng mà prompt_architecture và scenarization đang đọc.
(API trả về dependency_stats.edges là SỐ cạnh; danh sách cạnh nằm ở depends_on của từng endpoint.)

Mỗi lab một thư mục, vì test_prompt.py gộp mọi file trong IR_DIR vào cùng một lượt chạy.
"""
import asyncio
import json
from pathlib import Path

from service.parsers_service import handle_parse

HERE = Path(__file__).parent
SPECS = HERE / "tests" / "specs"
OUT = HERE.parent / "ir"
LABS = {
    "vampi": "vampi-openapi3.yml",
    "crapi": "crapi-openapi-spec.json",
    "restaurant": "restaurant-openapi.json",
}


def build(spec_name: str) -> dict:
    response = asyncio.run(handle_parse((SPECS / spec_name).read_bytes(), spec_name))
    if response.status != "success":
        raise SystemExit(f"{spec_name}: {response.message}")
    ir = response.model_dump()
    data = ir["data"]
    edges = [{"consumer": ep["endpoint_id"], **dep} for ep in data["endpoints"] for dep in ep["depends_on"]]
    assert len(edges) == data["dependency_stats"]["edges"]
    data["dependency_stats"] = {"edges": edges, "stats": data["dependency_stats"]}
    return ir


if __name__ == "__main__":
    for lab, spec_name in LABS.items():
        ir = build(spec_name)
        path = OUT / lab / f"{lab}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(ir, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        data = ir["data"]
        print(f"{lab}: {data['endpoint_count']} operation, {len(data['dependency_stats']['edges'])} cạnh -> {path}")
