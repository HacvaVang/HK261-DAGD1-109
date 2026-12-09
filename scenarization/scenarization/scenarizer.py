import json
from .models import LLMOutput, ODG, TestScenario
from .odg import build_odg
from .resolver import Index
from .templates import select_template
from .builder import Builder, BuildError
from .conditions import build as build_conditions
from .validator import validate

OWASP = {"BOLA": "API1:2023", "BOPLA": "API3:2023", "BFLA": "API5:2023"}

def scenarize(llm: LLMOutput | dict, odg: ODG | dict | None = None) -> dict:
    llm = llm if isinstance(llm, LLMOutput) else LLMOutput(**llm)
    odg = ODG(**odg) if isinstance(odg, dict) else (odg or build_odg(llm.operations))
    idx = Index(llm.operations, odg)
    scenarios, report = [], {"skipped": [], "unsupported": [], "failed": []}
    for f in llm.findings:
        if f.status != "potential":
            report["skipped"].append({"finding": f.finding_id, "reason": f"status={f.status}"}); continue
        target = idx.ops.get(f.operation_id)
        if not target:
            report["failed"].append({"finding": f.finding_id, "reason": f"operation '{f.operation_id}' không tồn tại"}); continue
        tpl = select_template(f.category, target.crud, f.test_kind)
        if not tpl:
            report["unsupported"].append({"finding": f.finding_id, "reason": f"không có template cho {f.category}+CRUD={target.crud}"}); continue
        if f.category == "BOPLA" and not f.target_properties:
            report["failed"].append({"finding": f.finding_id, "reason": "BOPLA cần target_properties"}); continue
        b = Builder(idx, f, target)
        try:
            b.run(tpl)
        except BuildError as e:
            report["failed"].append({"finding": f.finding_id, "template": tpl.template_id, "reason": str(e)}); continue
        kind = tpl.template_id.split("_", 1)[1]
        pre, post = build_conditions(kind, f, b)
        for p in f.target_properties:
            if kind != "PROPERTY_READ" or True:
                b.vars[f"inject.{p}"] = {"kind": "generated", "source": "attacker-chosen value"} if "INJECTION" in kind else b.vars.get(f"inject.{p}", {})
            if kind == "PROPERTY_READ" and target.response_fields and p not in target.response_fields:
                b.warnings.append(f"property '{p}' không có trong response_fields của {target.operation_id}")
        b.vars = {k: v for k, v in b.vars.items() if v}
        s = TestScenario(
            scenario_id=f"SCN_{len(scenarios) + 1:03d}", finding_id=f.finding_id,
            target_operation={"operation_id": target.operation_id, "endpoint": target.path, "method": target.method},
            owasp_category=OWASP[f.category], vulnerability_type=f"{f.category}_{kind}",
            template_id=tpl.template_id, abstract_sequence=tpl.abstract,
            actors={f.authorized_actor: {"role": "authorized"}, f.test_actor: {"role": "tester"}},
            variables=b.vars,
            security_assumptions=[f"expected_policy={f.expected_policy} (source={f.policy_source}): giả thuyết của LLM, chưa xác nhận"],
            pre_condition=pre, call_sequence=b.steps, post_condition=post, warnings=b.warnings,
            metadata={"retest_with_alternative_value": "INJECTION" in kind})
        errs = validate(s)
        if errs: report["failed"].append({"finding": f.finding_id, "reason": "validation: " + "; ".join(errs)}); continue
        scenarios.append(s)
    return {"scenarios": [s.model_dump() for s in scenarios], "report": report,
            "stats": {"findings": len(llm.findings), "generated": len(scenarios)}}
