
from typing import Any, Dict, Optional, Tuple

MAX_DEPTH = 6

# key trong spec -> key trong output
CONSTRAINT_KEYS = {
    "format": "format",
    "enum": "enum",
    "default": "default",
    "minimum": "minimum",
    "maximum": "maximum",
    "exclusiveMinimum": "exclusive_minimum",
    "exclusiveMaximum": "exclusive_maximum",
    "minLength": "min_length",
    "maxLength": "max_length",
    "pattern": "pattern",
    "minItems": "min_items",
    "maxItems": "max_items",
    "example": "example",
    # hướng sử dụng thuộc tính: readOnly chỉ có trong response, writeOnly chỉ có trong request
    # (gợi ý cho phân tích BOPLA, không phải bằng chứng backend thực thi quyền)
    "readOnly": "read_only",
    "writeOnly": "write_only",
}

# Swagger 2.0: schema nằm ngay trên parameter (không có khóa "schema")
V2_PARAM_SCHEMA_KEYS = (
    "type", "format", "items", "enum", "default", "minimum", "maximum",
    "exclusiveMinimum", "exclusiveMaximum", "minLength", "maxLength",
    "pattern", "minItems", "maxItems",
)


def resolve_ref(spec: dict, ref: str) -> dict:
    """Resolve '#/components/schemas/X' trong cùng file. Ref ngoài file -> {}."""
    if not isinstance(ref, str) or not ref.startswith("#/"):
        return {}
    node: Any = spec
    for part in ref[2:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        if not isinstance(node, dict) or part not in node:
            return {}
        node = node[part]
    return node if isinstance(node, dict) else {}


def deref(spec: dict, obj: Any) -> Any:
    """Nếu obj là {'$ref': ...} thì trả về nội dung đã resolve (1 cấp)."""
    if isinstance(obj, dict) and "$ref" in obj:
        return resolve_ref(spec, obj["$ref"])
    return obj


def _infer_type(schema: dict) -> Optional[str]:
    if "properties" in schema or "additionalProperties" in schema:
        return "object"
    if "items" in schema:
        return "array"
    sample = None
    if schema.get("enum"):
        sample = schema["enum"][0]
    elif "default" in schema:
        sample = schema["default"]
    elif "example" in schema:
        sample = schema["example"]
    if sample is None:
        return None
    if isinstance(sample, bool):      # bool phải check trước int
        return "boolean"
    if isinstance(sample, int):
        return "integer"
    if isinstance(sample, float):
        return "number"
    if isinstance(sample, str):
        return "string"
    if isinstance(sample, list):
        return "array"
    if isinstance(sample, dict):
        return "object"
    return None


def _merge_allof(spec: dict, schema: dict) -> dict:
    merged: Dict[str, Any] = {k: v for k, v in schema.items() if k != "allOf"}
    for part in schema["allOf"]:
        part = deref(spec, part)
        if not isinstance(part, dict):
            continue
        for k, v in part.items():
            if k == "properties":
                merged.setdefault("properties", {}).update(v)
            elif k == "required":
                merged["required"] = list(dict.fromkeys(merged.get("required", []) + v))
            else:
                merged.setdefault(k, v)
    return merged


def _normalize_type(raw: Any) -> Tuple[Optional[str], bool]:
    """Xử lý type dạng list của OpenAPI 3.1: ['string','null']."""
    if isinstance(raw, list):
        nullable = "null" in raw
        types = [t for t in raw if t != "null"]
        if not types:
            return "null", nullable
        return (types[0] if len(types) == 1 else "|".join(types)), nullable
    return raw, False


def simplify_schema(
    schema: Any, spec: dict, depth: int = 0, _stack: Tuple[str, ...] = ()
) -> Dict[str, Any]:
    """
    Trả về dict dạng:
      {type, nullable, type_inferred, format?, enum?, default?, minimum?, ...,
       properties?, required?, items?, additional_properties?, variants?}
    type == "any" khi spec không khai báo và không suy luận được.
    """
    if not isinstance(schema, dict):
        return {"type": "any", "nullable": False, "type_inferred": True}

    # ---- $ref ----
    if "$ref" in schema:
        ref = schema["$ref"]
        if ref in _stack:
            return {"type": "object", "nullable": False, "type_inferred": False,
                    "circular_ref": ref}
        target = resolve_ref(spec, ref)
        siblings = {k: v for k, v in schema.items() if k != "$ref"}
        return simplify_schema({**target, **siblings}, spec, depth, _stack + (ref,))

    if depth > MAX_DEPTH:
        return {"type": "object", "nullable": False, "type_inferred": False,
                "truncated": True}

    if "allOf" in schema:
        schema = _merge_allof(spec, schema)

    out: Dict[str, Any] = {}
    nullable = bool(schema.get("nullable", False) or schema.get("x-nullable", False))

    # ---- anyOf / oneOf ----
    for key in ("anyOf", "oneOf"):
        if key in schema:
            variants = [simplify_schema(v, spec, depth + 1, _stack) for v in schema[key]]
            non_null = [v for v in variants if v.get("type") != "null"]
            nullable = nullable or len(non_null) < len(variants)
            if len(non_null) == 1:
                out = dict(non_null[0])
            elif non_null:
                types = list(dict.fromkeys(v["type"] for v in non_null))
                out = {"type": "|".join(types), "type_inferred": False,
                       "variants": non_null}
            else:
                out = {"type": "null", "type_inferred": False}
            break

    # ---- type của chính schema (nếu có) ----
    declared, null_from_type = _normalize_type(schema.get("type"))
    nullable = nullable or null_from_type
    if declared and "type" not in out:
        out["type"] = declared
        out["type_inferred"] = False

    # ---- constraints (parent ghi đè branch, vd default nằm ngoài anyOf) ----
    for src, dst in CONSTRAINT_KEYS.items():
        if src in schema:
            out[dst] = schema[src]

    # ---- object / array ----
    if "properties" in schema:
        out["properties"] = {
            name: simplify_schema(p, spec, depth + 1, _stack)
            for name, p in schema["properties"].items()
        }
    if "required" in schema and isinstance(schema["required"], list):
        out["required"] = schema["required"]
    if "additionalProperties" in schema:
        ap = schema["additionalProperties"]
        out["additional_properties"] = (
            ap if isinstance(ap, bool) else simplify_schema(ap, spec, depth + 1, _stack)
        )
    if "items" in schema:
        out["items"] = simplify_schema(schema["items"], spec, depth + 1, _stack)

    # ---- suy luận type nếu thiếu ----
    if "type" not in out:
        inferred = _infer_type({**schema, **{k: v for k, v in out.items()
                                             if k in ("properties", "items", "enum", "default")}})
        out["type"] = inferred or "any"
        out["type_inferred"] = True

    out["nullable"] = nullable
    return out


def schema_from_v2_param(p: dict) -> dict:
    """Swagger 2.0 non-body param: lấy các key schema ngay trên param."""
    return {k: p[k] for k in V2_PARAM_SCHEMA_KEYS if k in p}