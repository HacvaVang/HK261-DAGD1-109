"""Logical expression AST (Precondition / Postcondition / Assertion).
E ::= Predicate(args) | AND(E..) | OR(E..) | NOT(E);  leaf args: {"ref": "$..."} | {"value": ...}
Giai đoạn 1 chỉ SINH biểu thức; giai đoạn 2 ánh xạ predicate -> hàm đánh giá (TRUE/FALSE/UNKNOWN)."""
import re
from typing import Any, Iterator

PREDICATES = {  # name -> số tham số
    "EQ": 2,
    "NEQ": 2,
    "IN": 2,
    "STATUS_IN": 2,
    "FIELD_EXISTS": 2,
    "FIELD_EQUALS": 3,
    "CONTAINS_VALUE": 2,
    "SAME_RESOURCE": 2,
    "EXISTS": 1,
    "OWNS": 2,
    "VALUE_UNCHANGED": 2,
    "VALUE_CHANGED": 2,
}
Expr = dict[str, Any]

def ref(s: str) -> Expr: return {"ref": s}
def val(v: Any) -> Expr: return {"value": v}
def pred(name: str, *args: Expr) -> Expr: return {"type": "predicate", "name": name, "args": list(args)}
def AND(*e: Expr) -> Expr:
    e = [x for x in e if x]; return e[0] if len(e) == 1 else {"type": "and", "args": e}
def OR(*e: Expr) -> Expr:
    e = [x for x in e if x]; return e[0] if len(e) == 1 else {"type": "or", "args": e}
def NOT(e: Expr) -> Expr: return {"type": "not", "args": [e]}

def validate_expr(e: Expr, errors: list[str], where: str = "expr") -> None:
    if "ref" in e or "value" in e: return
    t = e.get("type")
    if t == "predicate":
        n = e.get("name")
        if n not in PREDICATES: errors.append(f"{where}: predicate không tồn tại: {n}"); return
        if len(e.get("args", [])) != PREDICATES[n]:
            errors.append(f"{where}: {n} cần {PREDICATES[n]} tham số")
        for a in e.get("args", []): validate_expr(a, errors, f"{where}.{n}")
    elif t in ("and", "or", "not"):
        a = e.get("args", [])
        if not a or (t == "not" and len(a) != 1): errors.append(f"{where}: {t} sai số tham số")
        for x in a: validate_expr(x, errors, f"{where}.{t}")
    else:
        errors.append(f"{where}: node không hợp lệ: {e}")

def iter_refs(e: Any) -> Iterator[str]:
    if isinstance(e, dict):
        if "ref" in e: yield e["ref"]
        for v in e.values(): yield from iter_refs(v)
    elif isinstance(e, list):
        for v in e: yield from iter_refs(v)

VAR_RE = re.compile(r"\$((?:var|actor|gen|inject)\.[\w.#-]+)")
STEP_RE = re.compile(r"\$(s\d+)\.")
