"""
Chạy từ thư mục backend/:   pytest tests/ -v
Cần: pip install pytest
"""
import json
from pathlib import Path

from parser.extractors.endpoint_extractor import extract_endpoints
from parser.models import EndpointModel

HERE = Path(__file__).parent


def _load(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def _index(spec):
    eps = [EndpointModel(**e) for e in extract_endpoints(spec)]
    return {(e.method, e.path): e for e in eps}


# ------------------------------------------------------------ Swagger 2.0
def test_v2_endpoint_count():
    assert len(extract_endpoints(_load("swagger2_petstore.json"))) == 5


def test_v2_ref_parameter_and_constraints():
    e = _index(_load("swagger2_petstore.json"))[("GET", "/pets")]
    limit = next(p for p in e.query_params if p.name == "limit")
    assert (limit.type, limit.minimum, limit.maximum, limit.default) == ("integer", 1, 100, 20)


def test_v2_array_param_items():
    e = _index(_load("swagger2_petstore.json"))[("GET", "/pets")]
    status = next(p for p in e.query_params if p.name == "status")
    assert status.type == "array"
    assert status.items["type"] == "string"
    assert status.items["enum"] == ["available", "sold"]


def test_v2_path_level_header_applies_to_all_methods():
    idx = _index(_load("swagger2_petstore.json"))
    for key in [("GET", "/pets"), ("POST", "/pets")]:
        assert [p.name for p in idx[key].header_params] == ["X-Trace"]


def test_v2_body_param():
    e = _index(_load("swagger2_petstore.json"))[("POST", "/pets")]
    assert e.request_body.required is True
    assert e.request_body.content_type == "application/json"
    schema = e.request_body.json_schema
    assert schema["required"] == ["name"]
    assert schema["properties"]["status"]["enum"] == ["available", "sold"]


def test_v2_formdata_becomes_multipart_body():
    e = _index(_load("swagger2_petstore.json"))[("POST", "/pets/{petId}/image")]
    assert e.request_body.content_type == "multipart/form-data"
    props = e.request_body.json_schema["properties"]
    assert set(props) == {"file", "caption"}
    assert e.request_body.json_schema["required"] == ["file"]


def test_v2_allof_merge():
    e = _index(_load("swagger2_petstore.json"))[("GET", "/pets/{petId}")]
    schema = e.responses[0].json_schema
    assert {"id", "name", "bark"} <= set(schema["properties"])
    assert schema["required"] == ["name"]


def test_v2_circular_ref_does_not_hang():
    e = _index(_load("swagger2_petstore.json"))[("POST", "/pets")]
    pets = e.request_body.json_schema["properties"]["owner"]["properties"]["pets"]
    assert pets["items"]["circular_ref"] == "#/definitions/Pet"


def test_v2_security_override():
    idx = _index(_load("swagger2_petstore.json"))
    assert idx[("GET", "/pets")].auth_schemes == ["api_key"]
    assert idx[("GET", "/pets/{petId}")].auth_required is False       # security: []
    assert idx[("DELETE", "/pets/{petId}")].auth_schemes == ["oauth"]  # override


def test_v2_response_ref_and_content_type():
    e = _index(_load("swagger2_petstore.json"))[("POST", "/pets")]
    r404 = next(r for r in e.responses if r.status_code == "404")
    assert r404.content_type == "application/json"
    assert r404.json_schema["properties"]["msg"]["nullable"] is True  # x-nullable


# --------------------------------------------------------- OpenAPI 3.1 (FastAPI)
def test_v3_anyof_nullable_param():
    spec = {
        "openapi": "3.1.0",
        "paths": {"/logs": {"get": {"parameters": [
            {"name": "page", "in": "query",
             "schema": {"anyOf": [{"type": "integer", "minimum": 1}, {"type": "null"}],
                        "default": 1}},
            {"name": "value", "in": "query", "schema": {"title": "Value"}},
            {"name": "auto", "in": "query", "schema": {"default": False}},
        ], "responses": {"200": {"description": "ok",
                                   "content": {"application/json": {"schema": {}}}}}}}},
    }
    p = {x.name: x for x in _index(spec)[("GET", "/logs")].query_params}
    assert (p["page"].type, p["page"].nullable, p["page"].minimum, p["page"].default) == ("integer", True, 1, 1)
    assert (p["value"].type, p["value"].type_inferred) == ("any", True)
    assert (p["auto"].type, p["auto"].type_inferred) == ("boolean", True)
    assert _index(spec)[("GET", "/logs")].responses[0].json_schema is None


# --------------------------------------------------------- description, readOnly / writeOnly
def test_descriptions_and_property_direction():
    spec = {
        "openapi": "3.0.3",
        "paths": {"/users/{id}": {"put": {
            "description": "Admin only: update any user",
            "parameters": [{"name": "id", "in": "path", "description": "user id",
                            "schema": {"type": "integer"}}],
            "requestBody": {"description": "fields to update", "content": {"application/json": {
                "schema": {"type": "object", "properties": {
                    "id": {"type": "integer", "readOnly": True},
                    "password": {"type": "string", "writeOnly": True},
                    "role": {"type": "string"}}}}}},
            "responses": {"200": {"description": "ok"}}}}},
    }
    e = _index(spec)[("PUT", "/users/{id}")]
    assert e.description == "Admin only: update any user"
    assert e.path_params[0].description == "user id"
    assert e.request_body.description == "fields to update"
    props = e.request_body.json_schema["properties"]
    assert props["id"]["read_only"] is True
    assert props["password"]["write_only"] is True
    assert "read_only" not in props["role"]          # không khai báo thì không thêm khóa


# --------------------------------------------------------- loader: spec không hợp lệ
def test_invalid_spec_falls_back_with_warning():
    from parser.pipeline import run
    bad = b'{"openapi": "3.0.3", "paths": {"/a": {"get": {"responses": {"200": {}}}}}}'   # thiếu info, description
    res = run(bad, "bad.json")
    assert res.endpoint_count == 1
    assert res.warnings and "đọc thô" in res.warnings[0]


def test_valid_spec_has_no_warning():
    from parser.pipeline import run
    res = run((HERE / "specs" / "petstore3.yaml").read_bytes(), "petstore3.yaml")
    assert res.warnings == []


def test_non_object_spec_is_rejected():
    import pytest
    from parser.loader import SpecLoadError
    from parser.pipeline import run
    with pytest.raises(SpecLoadError):
        run(b"just a string", "x.yaml")


# --------------------------------------------------------- Dependency Graph (pipeline)
def test_pipeline_attaches_depends_on():
    from parser.pipeline import run
    res = run((HERE / "specs" / "vampi-openapi3.yml").read_bytes(), "vampi-openapi3.yml")
    assert res.dependency_stats["edges"] > 0
    assert all(e.endpoint_id == f"{e.method} {e.path}" for e in res.endpoints)
    assert any(e.depends_on for e in res.endpoints)


# ----------------------------------------------------------- Resource Tree (pipeline)
def _find(node, path):
    if node.path == path:
        return node
    for c in node.children:
        r = _find(c, path)
        if r:
            return r
    return None


def test_resource_tree_petstore():
    from parser.pipeline import run
    res = run((HERE / "specs" / "petstore3.yaml").read_bytes(), "petstore3.yaml")
    root = res.resource_tree.root
    pet = _find(root, "/pet")
    item = _find(root, "/pet/{petId}")
    assert (pet.kind, pet.resource) == ("collection", "pet")
    assert (item.kind, item.resource, item.id_param) == ("item", "pet", "petId")
    assert {o.method: o.action for o in item.operations} == {"GET": "read", "POST": "update", "DELETE": "delete"}
    assert "POST /pet" in {s.producer for s in item.id_sources}
    assert "POST /store/order" not in {s.producer for s in item.id_sources}   # khóa ngoại, không phải nguồn
    assert (_find(root, "/pet/findByStatus").kind, _find(root, "/pet/findByStatus").resource) == ("action", "pet")
    assert res.resource_tree.stats["items_without_id_source"] == []


def test_resource_tree_compresses_namespaces():
    from parser.pipeline import run
    res = run((HERE / "specs" / "crapi-openapi-spec.json").read_bytes(), "crapi.json")
    root = res.resource_tree.root
    assert "community/api/v2" in {c.segment for c in root.children}
    item = _find(root, "/identity/api/v2/vehicle/{vehicleId}")
    assert item.resource == "vehicle"
    assert "GET /identity/api/v2/vehicle/vehicles" in {s.producer for s in item.id_sources}
    every_ep = {e.endpoint_id for e in res.endpoints}
    in_tree, stack = set(), [root]
    while stack:
        n = stack.pop(); stack.extend(n.children)
        in_tree |= {o.endpoint_id for o in n.operations}
    assert in_tree == every_ep                                              # không mất endpoint nào
