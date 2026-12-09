from .expr import validate_expr, iter_refs, VAR_RE, STEP_RE
from .models import TestScenario

def validate(s: TestScenario) -> list[str]:
    errs: list[str] = []
    ids = [c.step_id for c in s.call_sequence]
    if len(set(ids)) != len(ids): errs.append("step_id trùng")
    if not any(c.purpose == "SECURITY_TEST" for c in s.call_sequence): errs.append("thiếu SECURITY_TEST")
    pos = {sid: i for i, sid in enumerate(ids)}
    actors = set(s.actors)
    for i, c in enumerate(s.call_sequence):
        if c.actor not in actors: errs.append(f"{c.step_id}: actor '{c.actor}' chưa khai báo")
        for d in c.depends_on:
            if d not in pos or pos[d] >= i: errs.append(f"{c.step_id}: depends_on '{d}' không hợp lệ")
        for m in (x[4:] if x.startswith("var.") else x for x in VAR_RE.findall(str(c.request))):
            if m not in s.variables: errs.append(f"{c.step_id}: biến chưa định nghĩa: {m}")
            else:
                p = s.variables[m].get("produced_by")
                if p and pos.get(p, 99) >= i: errs.append(f"{c.step_id}: dùng biến '{m}' trước khi step {p} tạo ra")
        for a in c.assertions: validate_expr(a, errs, c.step_id)
    for name, e in (("pre", s.pre_condition), ("post", s.post_condition)):
        validate_expr(e, errs, name)
        for r in iter_refs(e):
            for m in (x[4:] if x.startswith("var.") else x for x in VAR_RE.findall(r)):
                if m not in s.variables and not m.startswith(("actor.", "inject.")): errs.append(f"{name}: biến chưa định nghĩa: {m}")
            for sid in STEP_RE.findall(r):
                if sid not in pos: errs.append(f"{name}: tham chiếu step không tồn tại: {sid}")
    return errs
