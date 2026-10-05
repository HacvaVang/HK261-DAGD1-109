"""
endpoint_extractor.py
Trích các trường cơ bản của từng endpoint từ spec đã resolve $ref:
path, method, operationId, summary, auth, parameters (path/query).

Lưu ý quan trọng: parameters có thể khai báo ở 2 cấp:
  - path-item level: paths["/x"]["parameters"] -> áp dụng cho MỌI method trong path đó
  - operation level: paths["/x"]["get"]["parameters"] -> chỉ áp dụng cho method đó
MVP này gộp cả 2, operation-level override path-item-level nếu trùng tên.
"""
from typing import List, Dict, Any

HTTP_METHODS = {"get", "post", "put", "patch", "delete", "options", "head"}


def _normalize_param(p: Dict[str, Any]) -> Dict[str, Any]:
    schema = p.get("schema", {})
    return {
        "name": p.get("name"),
        "location": p.get("in"),
        "type": schema.get("type"),
        "format": schema.get("format"),
        "required": p.get("required", False),
    }


def _merge_parameters(
    path_level_params: List[dict], operation_level_params: List[dict]
) -> List[dict]:
    """Operation-level params override path-level params cùng tên + cùng 'in'."""
    merged = {}
    for p in path_level_params:
        key = (p.get("name"), p.get("in"))
        merged[key] = p
    for p in operation_level_params:
        key = (p.get("name"), p.get("in"))
        merged[key] = p
    return list(merged.values())


def _extract_auth(operation: dict, global_security: list) -> tuple[bool, List[str]]:
    """
    security tại operation level override global security (ở root spec).
    Nếu operation có security: [] (rỗng) nghĩa là endpoint này KHÔNG cần auth
    dù global có yêu cầu -> đây là điểm hay bị bỏ sót khi phân tích BOLA/BFLA.
    """
    security = operation.get("security", global_security)
    if not security:
        return False, []
    schemes = []
    for s in security:
        if isinstance(s, dict):
            schemes.extend(s.keys())
    return True, schemes


def extract_endpoints(spec: dict) -> List[dict]:
    """
    Input: spec dict đã resolve $ref (từ loader.load_spec).
    Output: list[dict] theo cấu trúc models.EndpointModel.
    """
    paths = spec.get("paths", {})
    global_security = spec.get("security", [])

    results = []

    for path, path_item in paths.items():
        if not isinstance(path_item, dict):
            continue

        path_level_params = path_item.get("parameters", [])

        for method, operation in path_item.items():
            if method.lower() not in HTTP_METHODS:
                continue
            if not isinstance(operation, dict):
                continue

            operation_params = operation.get("parameters", [])
            all_params = _merge_parameters(path_level_params, operation_params)
            normalized = [_normalize_param(p) for p in all_params]

            auth_required, auth_schemes = _extract_auth(operation, global_security)

            results.append({
                "path": path,
                "method": method.upper(),
                "operation_id": operation.get("operationId"),
                "summary": operation.get("summary"),
                "auth_required": auth_required,
                "auth_schemes": auth_schemes,
                "path_params": [p for p in normalized if p["location"] == "path"],
                "query_params": [p for p in normalized if p["location"] == "query"],
            })

    return results