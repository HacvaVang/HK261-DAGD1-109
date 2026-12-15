"""
Test hồi quy cho luật gán nhãn của cây tài nguyên thêm ngày 2026-12-15
(sau lần đo đầu: GET đơn thể bị gán 'list' thay vì 'read').
Chạy từ thư mục backend/:   pytest tests/ -v
"""
from pathlib import Path

from parser import pipeline

SPECS = Path(__file__).parent / "specs"


def _actions(spec_file):
    result = pipeline.run((SPECS / spec_file).read_bytes(), spec_file)
    out, stack = {}, [result.resource_tree.model_dump()["root"]]
    while stack:
        n = stack.pop()
        stack.extend(n["children"])
        for op in n["operations"]:
            out[op["endpoint_id"]] = op["action"]
    return out


def test_singleton_get_returning_object_is_read():
    a = _actions("restaurant-openapi.json")
    assert a["GET /profile"] == "read"
    assert a["GET /referral-code"] == "read"


def test_get_returning_array_stays_list():
    a = _actions("restaurant-openapi.json")
    assert a["GET /menu"] == "list"
    assert a["GET /orders"] == "list"


def test_object_wrapping_array_stays_list():
    # {"Books": [...]} và {"credit": n, "products": [...]} vẫn là danh sách
    assert _actions("vampi-openapi3.yml")["GET /books/v1"] == "list"
    assert _actions("crapi-openapi-spec.json")["GET /workshop/api/shop/products"] == "list"


def test_get_without_response_schema_keeps_old_label():
    assert _actions("restaurant-openapi.json")["GET /healthcheck"] == "list"
