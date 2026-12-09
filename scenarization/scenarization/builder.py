"""Sequence Builder: Template + ODG -> ordered API Call Sequence với biến tượng trưng."""
from collections import defaultdict
from .models import CallStep, Finding, Operation
from .resolver import Index
from .templates import Template
from .expr import VAR_RE, pred, ref, val

OK = [200, 201, 204]

class BuildError(Exception): pass

class Builder:
    def __init__(self, idx: Index, finding: Finding, target: Operation):
        self.idx, self.f, self.target = idx, finding, target
        self.steps: list[CallStep] = []
        self.vars: dict[str, dict[str, str]] = {}
        self.gen: dict[str, int] = defaultdict(lambda: 1)
        self.warnings: list[str] = []
        self.roles: dict[str, str] = {}       # baseline/target/verify -> step_id
        self.emitted: set = set()
        self.actors_used: list[str] = []

    # ---- biến ----
    def var(self, rtype, name):
        g = self.gen[rtype]
        return f"{rtype}.{name}" + (f".g{g}" if g > 1 else "")

    def bind(self, op: Operation, p: str) -> str | None:
        if op.resource_type and p in {i.name for i in op.resource_identifiers}:
            return self.var(op.resource_type, p)
        for e in self.idx.producers(op.operation_id):
            if e.field == p:
                prod = self.idx.ops[e.producer]
                return self.var(prod.resource_type or prod.operation_id, e.producer_field or p)
        return None

    def can_bind(self, op):
        return all((v := self.bind(op, p)) and v in self.vars for p in op.path_params)

    # ---- phát step ----
    def emit(self, op, actor, purpose, inject=False, extract=False, assertions=None):
        sid = f"s{len(self.steps) + 1}"
        req: dict = {}
        pp = {}
        for p in op.path_params:
            v = self.bind(op, p)
            if not v or v not in self.vars:
                raise BuildError(f"Không giải quyết được path param '{p}' của {op.operation_id} (thiếu producer trong ODG)")
            pp[p] = "$var." + v
        if pp: req["path_params"] = pp
        if op.auth_required: req["headers"] = {"Authorization": f"Bearer $actor.{actor}.token"}
        body = {}
        suf = f".g{self.gen[op.resource_type]}" if op.crud == "C" and self.gen[op.resource_type] > 1 else ""
        for fld in op.request_fields:
            body[fld] = f"$gen.{fld}{suf}"
            self.vars.setdefault(f"gen.{fld}{suf}", {"kind": "generated", "source": "runtime data generator"})
        if (op.action or "").upper() in ("AUTHENTICATE", "LOGIN"):
            body = {f: f"$actor.{actor}.{f}" for f in op.request_fields}
            for f in op.request_fields:
                self.vars.setdefault(f"actor.{actor}.{f}", {"kind": "preprovisioned", "source": "actor credentials in runtime config"})
        if inject:
            for prop in self.f.target_properties: body[prop] = f"$inject.{prop}"
        if body: req["body"] = body
        deps = sorted({self.vars[m]["produced_by"] for m in VAR_RE.findall(str(req)) if m in self.vars and "produced_by" in self.vars[m]})
        if self.steps and purpose in ("SECURITY_TEST", "VERIFICATION", "BASELINE"):
            deps = sorted(set(deps) | {self.steps[-1].step_id})
        ext = {}
        if extract:
            for i in op.resource_identifiers:
                key = self.var(op.resource_type or op.operation_id, i.name)
                if i.response_field: ext[key] = f"response.body.{i.response_field}"
                elif i.location == "body": ext[key] = f"request.body.{i.name}"
                else: self.warnings.append(f"{op.operation_id}: không biết lấy identifier '{i.name}' từ đâu"); continue
                self.vars[key] = {"kind": "extracted", "source": f"${sid}.{ext[key]}", "produced_by": sid}
        a = assertions if assertions is not None else ([pred("STATUS_IN", ref(f"${sid}.response.status"), val(OK))]
                                                      if purpose in ("SETUP", "AUTHENTICATION", "BASELINE") else [])
        self.steps.append(CallStep(step_id=sid, purpose=purpose, operation={"method": op.method, "path": op.path, "operation_id": op.operation_id},
                                   actor=actor, request=req, depends_on=deps, extract=ext, assertions=a,
                                   save_response=purpose in ("BASELINE", "SECURITY_TEST", "VERIFICATION")))
        return sid

    # ---- các giai đoạn ----
    def authenticate(self, actors):
        login = self.idx.auth_op()
        for a in dict.fromkeys(actors):
            self.vars[f"actor.{a}.token"] = {"kind": "extracted", "source": "preprovisioned"}
            if login:
                sid = self.emit(login, a, "AUTHENTICATION")
                self.steps[-1].extract = {f"actor.{a}.token": f"response.body.{login.token_field}"}
                self.vars[f"actor.{a}.token"] = {"kind": "extracted", "source": f"${sid}.response.body.{login.token_field}", "produced_by": sid}
            else:
                self.warnings.append(f"Không có operation AUTHENTICATE: giả định token của '{a}' được cấp sẵn ở runtime")

    def setup(self, deps_only=False, fresh=False):
        t, rtype = self.target, self.target.resource_type
        create = None if deps_only else self.idx.find(rtype, "C", exclude=t.operation_id)
        if fresh and create: self.gen[rtype] += 1
        ops = self.idx.chain(create.operation_id) + [create.operation_id] if create else self.idx.chain(t.operation_id)
        for oid in ops:
            op = self.idx.ops[oid]
            key = (oid, self.gen[op.resource_type])
            if key in self.emitted: continue
            self.emitted.add(key)
            self.emit(op, self.f.authorized_actor, "SETUP", extract=True)

    def run(self, tpl: Template):
        self.authenticate([self.f.authorized_actor, self.f.test_actor])
        t = self.target
        for sp in tpl.steps:
            actor = self.f.authorized_actor if sp.actor == "authorized" else self.f.test_actor
            if sp.role == "SETUP":
                mut = t.crud in ("U", "D") or t.state_effect in ("modify", "delete")
                if sp.fresh and not mut: continue
                self.setup(fresh=sp.fresh)
            elif sp.role == "DEPS": self.setup(deps_only=True)
            elif sp.role in ("BASE_READ", "VERIFY_READ"):
                op = t if (t.crud == "R" and sp.role == "BASE_READ") else next((o for o in self.idx.reads(t.resource_type) if self.can_bind(o)), None)
                key = "baseline" if sp.role == "BASE_READ" else "verify"
                if op is None or (key == "verify" and t.crud == "RM" and False):
                    self.warnings.append(f"Không có operation READ khả dụng cho bước {key}: bỏ bước, hậu điều kiện chỉ dựa trên status")
                    continue
                self.roles[key] = self.emit(op, actor, sp.purpose)
            elif sp.role == "TARGET":
                sid = self.emit(t, actor, sp.purpose, inject=sp.inject)
                self.roles["baseline" if sp.purpose == "BASELINE" else "target"] = sid
        if "target" not in self.roles: raise BuildError("Thiếu bước SECURITY_TEST")
