"""
Test hồi quy cho các quy tắc của đồ thị phụ thuộc thêm ngày 2026-12-08 (sau khi đo RESTaurant).
Chạy từ thư mục backend/:   pytest tests/ -v
"""
import json
from pathlib import Path

import yaml

from parser.extractors.endpoint_extractor import extract_endpoints
from parser.graph.dependency_graph import build_dependency_graph

SPECS = Path(__file__).parent / "specs"


def _edges(spec_file):
    text = (SPECS / spec_file).read_text(encoding="utf-8")
    spec = json.loads(text) if spec_file.endswith(".json") else yaml.safe_load(text)
    graph = build_dependency_graph(extract_endpoints(spec))
    return {(e["consumer"], e["param"], e["producer"]) for e in graph["edges"] if e["kind"] != "auth_token"}


def test_nested_echo_is_not_a_source():
    # POST /orders nhận items[].menu_item_id -> response của /orders chỉ trả lại giá trị đó
    edges = _edges("restaurant-openapi.json")
    assert ("POST /orders", "menu_item_id", "GET /orders") not in edges
    assert ("POST /orders", "menu_item_id", "GET /orders/{order_id}") not in edges


def test_compound_resource_name_matches_head_noun():
    # menu_item_id -> tài nguyên 'menu_item'; /menu trả 'id'
    assert ("POST /orders", "menu_item_id", "GET /menu") in _edges("restaurant-openapi.json")


def test_reference_suffix_other_than_id():
    # referral_code <- field 'code' của GET /referral-code
    assert ("POST /apply-referral", "referral_code", "GET /referral-code") in _edges("restaurant-openapi.json")


def test_identity_in_body_of_update_operation():
    edges = _edges("restaurant-openapi.json")
    assert ("PUT /profile", "username", "GET /profile") in edges
    assert ("PUT /users/update_role", "username", "GET /profile") in edges
    # thao tác sửa nhận username rồi trả lại: không phải nguồn
    assert ("PUT /users/update_role", "username", "PUT /profile") not in edges


def test_creator_that_receives_identifier_is_still_a_source():
    # POST /user/createWithList nhận username do client chọn và tạo ra tài khoản đó
    edges = _edges("petstore3.yaml")
    assert ("GET /user/{username}", "username", "POST /user/createWithList") in edges


def test_username_in_body_of_create_or_login_is_not_a_reference():
    # register/login: người dùng tự gõ username, không có cạnh phụ thuộc
    edges = _edges("vampi-openapi3.yml")
    assert not any(c in ("POST /users/v1/register", "POST /users/v1/login") and p == "username"
                   for c, p, _ in edges)
