"""Dựng lại spec FastAPI cũ của Nam (20 endpoint, response đều rỗng) để làm tập kiểm thử."""
def build():
    T = "/api/tenants/{tenant}"
    def op(method, path, query=(), auth=True, body=False):
        params = [{"name": n, "in": "path", "required": True, "schema": {"type": "string"}}
                  for n in __import__("re").findall(r"\{(\w+)\}", path)]
        params += [{"name": q, "in": "query", "required": False,
                    "schema": {"anyOf": [{"type": "string"}, {"type": "null"}]}} for q in query]
        o = {"operationId": method + path, "parameters": params,
             "responses": {"200": {"description": "ok", "content": {"application/json": {"schema": {}}}}}}
        if auth: o["security"] = [{"HTTPBearer": []}]
        if body: o["requestBody"] = {"required": True, "content": {"application/json": {"schema": {"type": "object", "additionalProperties": True}}}}
        return method.lower(), path, o
    ops = [
        op("GET", f"{T}/entities/lists", ["type", "relationship", "start", "end"]),
        op("GET", f"{T}/entities/types/{{type}}/values/{{value}}"),
        op("POST", f"{T}/enrichments/types/{{type}}/values/{{value}}"),
        op("POST", f"{T}/graphs/ingest", ["auto_ingest"], body=True),
        op("POST", f"{T}/graphs/ingest/batch", ["auto_ingest"], body=True),
        op("GET", f"{T}/graphs/get-types", ["relationship"]),
        op("GET", f"{T}/graphs/filter-relationships", ["type"]),
        op("GET", f"{T}/graphs/clusters"),
        op("GET", f"{T}/graphs/clusters/types/{{type}}"),
        op("GET", f"{T}/graphs/entities/types/{{type}}/values/{{value}}", ["hop"]),
        op("GET", f"{T}/graphs/path/types/{{type}}/values/{{value}}/dest-types/{{dest_type}}/dest-values/{{dest_value}}"),
        op("GET", f"{T}/logs/audit-logs", ["page", "start_time", "end_time", "action", "entity_id", "entity_type", "limit"]),
        op("GET", f"{T}/logs/events/{{event_id}}"),
        op("GET", "/api/tenants"),
        op("POST", "/api/auth/login", auth=False, body=True),
        op("GET", "/api/auth/me"),
        op("GET", "/", auth=False), op("GET", "/health", auth=False),
        op("GET", "/health/live", auth=False), op("GET", "/health/ready", auth=False),
    ]
    paths = {}
    for m, p, o in ops:
        paths.setdefault(p, {})[m] = o
    return {"openapi": "3.1.0", "info": {"title": "FastAPI", "version": "0.1.0"}, "paths": paths}