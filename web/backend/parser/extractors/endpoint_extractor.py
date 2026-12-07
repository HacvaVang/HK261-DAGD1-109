from typing import Any, Dict, List, Optional, Tuple

from .schema_simplifier import deref, simplify_schema, schema_from_v2_param

HTTP_METHODS = {"get", "post", "put", "patch", "delete", "options", "head"}
PARAM_FIELDS = ("format", "enum", "default", "minimum", "maximum",
                "min_length", "max_length", "pattern")


# ------------------------------------------------------------------ parameters
def _normalize_param(p: Dict[str, Any], spec: dict) -> Dict[str, Any]:
    raw_schema = p["schema"] if "schema" in p else schema_from_v2_param(p)
    s = simplify_schema(raw_schema, spec)
    location = p.get("in")
    out = {
        "name": p.get("name"),
        "location": location,
        "description": p.get("description"),
        "type": s.get("type"),
        "required": True if location == "path" else bool(p.get("required", False)),
        "nullable": s.get("nullable", False),
        "type_inferred": s.get("type_inferred", False),
    }
    for f in PARAM_FIELDS:
        out[f] = s.get(f)
    if s.get("type") == "array":
        out["items"] = s.get("items")
    return out


def _merge_parameters(path_level: List[dict], op_level: List[dict]) -> List[dict]:
    merged = {}
    for p in list(path_level) + list(op_level):
        if isinstance(p, dict):
            merged[(p.get("name"), p.get("in"))] = p
    return list(merged.values())


# ------------------------------------------------------------------------ auth
def _extract_auth(operation: dict, global_security: list) -> Tuple[bool, List[str]]:
    """
    security ở operation override global. security: [] => không cần auth.
    Nếu có requirement rỗng {} trong danh sách => auth là tùy chọn (anonymous được phép).
    """
    security = operation.get("security", global_security)
    if not security:
        return False, []
    schemes: List[str] = []
    optional = False
    for s in security:
        if isinstance(s, dict):
            if not s:
                optional = True
            schemes.extend(s.keys())
    return (not optional), list(dict.fromkeys(schemes))


# ---------------------------------------------------------------- request body
def _pick_media(content: dict) -> Optional[str]:
    if not content:
        return None
    if "application/json" in content:
        return "application/json"
    for ct in content:
        if "json" in ct:
            return ct
    return next(iter(content))


def _extract_request_body(operation: dict, params: List[dict], spec: dict) -> Optional[dict]:
    # --- OpenAPI 3.x ---
    rb = deref(spec, operation.get("requestBody"))
    if isinstance(rb, dict) and rb:
        content = rb.get("content", {})
        ct = _pick_media(content)
        schema = simplify_schema(content[ct].get("schema", {}), spec) if ct else None
        return {
            "required": bool(rb.get("required", False)),
            "description": rb.get("description"),
            "content_type": ct,
            "other_content_types": [c for c in content if c != ct],
            "json_schema": schema,
        }

    # --- Swagger 2.0: in: body ---
    consumes = operation.get("consumes") or spec.get("consumes") or ["application/json"]
    for p in params:
        if p.get("in") == "body":
            return {
                "required": bool(p.get("required", False)),
                "description": p.get("description"),
                "content_type": consumes[0],
                "other_content_types": consumes[1:],
                "json_schema": simplify_schema(p.get("schema", {}), spec),
            }

    # --- Swagger 2.0: in: formData ---
    form = [p for p in params if p.get("in") == "formData"]
    if form:
        props = {p["name"]: simplify_schema(schema_from_v2_param(p), spec) for p in form}
        ct = next((c for c in consumes if "form" in c), "application/x-www-form-urlencoded")
        return {
            "required": any(p.get("required") for p in form),
            "content_type": ct,
            "other_content_types": [],
            "json_schema": {"type": "object", "nullable": False, "type_inferred": False,
                       "properties": props,
                       "required": [p["name"] for p in form if p.get("required")]},
        }
    return None


# ------------------------------------------------------------------- responses
def _extract_responses(operation: dict, spec: dict) -> List[dict]:
    results = []
    produces = operation.get("produces") or spec.get("produces") or []
    for code, resp in (operation.get("responses") or {}).items():
        resp = deref(spec, resp)
        if not isinstance(resp, dict):
            continue
        raw_schema, ct = None, None
        if "content" in resp:                       # OpenAPI 3.x
            ct = _pick_media(resp["content"])
            raw_schema = resp["content"][ct].get("schema") if ct else None
        elif "schema" in resp:                      # Swagger 2.0
            raw_schema = resp["schema"]
            ct = produces[0] if produces else None
        # schema rỗng {} nghĩa là spec không mô tả cấu trúc -> None
        schema = simplify_schema(raw_schema, spec) if raw_schema else None
        results.append({
            "status_code": str(code),
            "description": resp.get("description"),
            "content_type": ct,
            "json_schema": schema,
        })
    return results


# ------------------------------------------------------------------------ main
def extract_endpoints(spec: dict) -> List[dict]:
    paths = spec.get("paths", {})
    global_security = spec.get("security", [])
    results = []

    for path, path_item in paths.items():
        if not isinstance(path_item, dict):
            continue
        path_level = [deref(spec, p) for p in path_item.get("parameters", [])]

        for method, operation in path_item.items():
            if method.lower() not in HTTP_METHODS or not isinstance(operation, dict):
                continue

            op_level = [deref(spec, p) for p in operation.get("parameters", [])]
            raw_params = _merge_parameters(path_level, op_level)
            normalized = [
                _normalize_param(p, spec) for p in raw_params
                if p.get("in") in ("path", "query", "header")
            ]
            auth_required, auth_schemes = _extract_auth(operation, global_security)

            results.append({
                "path": path,
                "method": method.upper(),
                "operation_id": operation.get("operationId"),
                "summary": operation.get("summary"),
                "description": operation.get("description"),
                "tags": operation.get("tags", []),
                "deprecated": bool(operation.get("deprecated", False)),
                "auth_required": auth_required,
                "auth_schemes": auth_schemes,
                "path_params": [p for p in normalized if p["location"] == "path"],
                "query_params": [p for p in normalized if p["location"] == "query"],
                "header_params": [p for p in normalized if p["location"] == "header"],
                "request_body": _extract_request_body(operation, raw_params, spec),
                "responses": _extract_responses(operation, spec),
            })
    return results