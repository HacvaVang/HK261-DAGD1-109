"""Hybrid generation with separate baseline and security endpoint coverage."""
from .instantiator import Instantiator, InstantiationError, operation_metadata
from .models.context import InstantiationRequest
from .template_selector import select_candidates


def scenarize(context, library):
    engine = Instantiator(context)
    scenarios, report = [], []
    for endpoint in sorted(context.endpoints, key=lambda e: e["endpoint_id"]):
        eid = endpoint["endpoint_id"]
        metadata, _ = operation_metadata(context, endpoint)
        candidates = select_candidates(metadata, library) + library.get_by_category("BASELINE")
        findings = context.semantic_results.get(eid, {}).get("findings", [])
        for finding in findings:
            if not any(t.category == finding.get("category") for t in candidates):
                report.append({"endpoint_id": eid, "template_id": None, "generation_strategy": "HYPOTHESIS_DRIVEN",
                               "reason": f"No applicable template for finding category {finding.get('category')}"})
        for template in sorted(candidates, key=lambda t: t.template_id):
            matched = [f for f in findings if f.get("category") == template.category]
            requests = [InstantiationRequest(template_id=template.template_id, target_endpoint_id=eid,
                                            generation_strategy="HYPOTHESIS_DRIVEN", finding=f) for f in matched]
            if not requests:
                requests = [InstantiationRequest(template_id=template.template_id, target_endpoint_id=eid,
                                                 generation_strategy="COVERAGE_DRIVEN")]
            for ordinal, request in enumerate(requests, 1):
                try:
                    scenario = engine.instantiate(template, request)
                    scenario.scenario_id += f":{ordinal}"
                    scenarios.append(scenario.model_dump())
                except (InstantiationError, ValueError) as error:
                    report.append({"endpoint_id": eid, "template_id": template.template_id,
                                   "generation_strategy": request.generation_strategy, "reason": str(error)})
    baseline = sorted({s["target_endpoint_id"] for s in scenarios if s["category"] == "BASELINE"})
    security = sorted({s["target_endpoint_id"] for s in scenarios if s["category"] != "BASELINE"})
    total = len(context.endpoints)
    return {"scenarios": scenarios, "report": report,
            "coverage": {"total_endpoints": total, "baseline_endpoints": baseline,
                         "security_policy_status": "conditional_unverified",
                         "templates_generated": sorted({s["template_id"] for s in scenarios}),
                         "security_endpoints": security, "baseline_ratio": len(baseline) / total if total else 0,
                         "security_ratio": len(security) / total if total else 0}}
