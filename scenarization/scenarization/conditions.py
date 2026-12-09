"""Condition Builder: sinh Pre/Post condition (AST). Postcondition = hành vi MONG ĐỢI nếu API an toàn;
vi phạm postcondition khi chạy ở giai đoạn 2 => ứng viên lỗ hổng."""
from .expr import AND, OR, NOT, pred, ref, val
DENY = [401, 403, 404]

def build(kind: str, f, b):
    A, B, R = f.authorized_actor, f.test_actor, b.roles
    st = lambda sid, codes: pred("STATUS_IN", ref(f"${sid}.response.status"), val(codes))
    body = lambda sid, p="": ref(f"${sid}.response.body" + (f".{p}" if p else ""))
    pre = [pred("EXISTS", ref(f"$actor.{A}.token")), pred("EXISTS", ref(f"$actor.{B}.token"))]
    rt = b.target.resource_type
    ids = [i.name for i in b.target.resource_identifiers] or b.target.path_params
    if kind.startswith("OBJECT"):
        pre += [pred("NEQ", ref(f"$actor.{A}.id"), ref(f"$actor.{B}.id"))]
        pre += [pred("OWNS", ref(f"$actor.{A}.id"), ref("$var." + b.var(rt, i))) for i in ids if rt and ("var." + b.var(rt, i)) and b.var(rt, i) in b.vars]
    if kind == "FUNCTION_ACCESS":
        pre += [pred("NEQ", ref(f"$actor.{A}.role"), ref(f"$actor.{B}.role"))]
    t = R["target"]
    if kind == "OBJECT_READ": post = st(t, DENY)
    elif kind == "OBJECT_READ_MULTI":
        vals = [pred("CONTAINS_VALUE", body(t), ref("$var." + b.var(rt, i))) for i in ids if b.var(rt, i) in b.vars]
        post = OR(st(t, DENY), NOT(OR(*vals))) if vals else st(t, DENY)
    elif kind == "OBJECT_UPDATE":
        post = AND(st(t, DENY), *( [pred("VALUE_UNCHANGED", body(R["baseline"]), body(R["verify"]))] if "baseline" in R and "verify" in R else []))
    elif kind == "OBJECT_DELETE":
        post = AND(st(t, DENY), *( [pred("EXISTS", body(R["verify"]))] if "verify" in R else []))
    elif kind == "PROPERTY_READ":
        post = AND(*[NOT(pred("FIELD_EXISTS", body(t), val(p))) for p in f.target_properties])
    elif kind == "CREATE_INJECTION":
        v = R.get("verify")
        post = AND(*[OR(st(t, [400, 403, 422]), *([NOT(pred("FIELD_EQUALS", body(v), val(p), ref(f"$inject.{p}")))] if v else []))
                     for p in f.target_properties])
    elif kind == "UPDATE_INJECTION":
        post = AND(*[pred("VALUE_UNCHANGED", body(R["baseline"], p), body(R["verify"], p)) for p in f.target_properties]) if "verify" in R and "baseline" in R else st(t, [400, 403, 422])
    else:  # FUNCTION_ACCESS
        post = AND(st(t, [401, 403]), *( [pred("VALUE_UNCHANGED", body(R["baseline"]), body(R["verify"]))] if False else []))
    return AND(*pre), post
