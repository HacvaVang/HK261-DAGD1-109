"""
Độ phủ IR: mọi cặp (phương thức, đường dẫn) trong đặc tả phải có mặt đúng một lần trong IR, và IR không có cặp nào thừa.
So từng cặp chứ không so số lượng, vì hai danh sách cùng độ dài vẫn có thể khác phần tử.
Đây là độ phủ của bước ĐỌC đặc tả, không phải độ phủ của bước sinh kịch bản.
"""
from pathlib import Path

import pytest
import yaml

from parser.pipeline import run
from test_pins import PINNED

SPECS = Path(__file__).parent / "specs"
METHODS = {"get", "put", "post", "delete", "patch", "head", "options", "trace"}


@pytest.mark.parametrize("name", sorted(PINNED))
def test_ir_has_exactly_the_operations_of_the_spec(name):
    path = SPECS / name
    spec = yaml.safe_load(path.read_text(encoding="utf-8"))
    expected = sorted((m.upper(), p) for p, item in spec["paths"].items() for m in item if m in METHODS)

    result = run(path.read_bytes(), filename=name)
    got = sorted((e.method.upper(), e.path) for e in result.endpoints)

    assert got == expected
