"""Deterministic operation, reference and dependency checks."""
import re

from .models.scenario import AbstractTestScenario

ARITIES = {"SAME_ROLE": {2}, "DISTINCT_IDENTITY": {2}, "OWNS": {2}, "CHILD_OF": {2},
           "EQUIVALENT_CONTEXT": {2}, "RESTRICTED": {2}, "FUNCTION": {1}, "EXISTS": {1},
           "READ_SUCCEEDED": {2}, "READ_MULTI_SUCCEEDED": {1}, "PERMITTED": {2, 3, 4},
           "DISCLOSED_TO": {2, 3}, "VALUE_UNCHANGED": {1}, "CREATED_WITH_LINK": {3},
           "ACCEPTED_VALUE": {2}, "EXECUTED": {2}, "SUCCEEDED": {2}, "STEP_SUCCEEDED": {1},
           "EXTRACTED_VALUE_PRESENT": {1}, "DIFFERENT_FROM_FIELD": {3}}


def validate_scenario(scenario: AbstractTestScenario, context) -> list[str]:
    from .instantiator import response_fields
    errors = []
    endpoints = {e["endpoint_id"]: e for e in context.endpoints}
    positions = {s.step_id: i for i, s in enumerate(scenario.call_sequence)}
    if len(positions) != len(scenario.call_sequence):
        errors.append("Duplicate step_id")
    if scenario.target_endpoint_id not in endpoints:
        errors.append("Unknown target endpoint")
    checkpoint = positions.get(scenario.precondition_before)
    if checkpoint is None:
        errors.append("Unknown precondition checkpoint")
    targets = [s for s in scenario.call_sequence if s.purpose == "SECURITY_TEST"]
    if scenario.category != "BASELINE" and len(targets) != 1:
        errors.append("Security scenario must contain exactly one SECURITY_TEST")
    if targets and (targets[0].endpoint_id != scenario.target_endpoint_id or targets[0].step_id != scenario.precondition_before):
        errors.append("Invalid SECURITY_TEST target or checkpoint")
    for i, step in enumerate(scenario.call_sequence):
        endpoint = endpoints.get(step.endpoint_id)
        if endpoint is None:
            errors.append(f"{step.step_id}: unknown operation")
            continue
        if step.actor not in scenario.actors:
            errors.append(f"{step.step_id}: unknown actor")
        for dependency in step.depends_on:
            if dependency not in positions or positions[dependency] >= i:
                errors.append(f"{step.step_id}: invalid dependency {dependency}")
        for param in endpoint.get("path_params", []):
            if param["name"] not in step.request.get("path_params", {}):
                errors.append(f"{step.step_id}: missing path parameter {param['name']}")
        if endpoint.get("auth_required") and "auth_token" not in step.request:
            errors.append(f"{step.step_id}: missing authentication binding")
        for name in re.findall(r'\$([\w.-]+)', str(step.request)):
            variable = scenario.variables.get(name)
            if variable is None:
                errors.append(f"{step.step_id}: unknown variable {name}")
            elif variable.produced_by:
                if positions.get(variable.produced_by, len(positions)) >= i:
                    errors.append(f"{step.step_id}: variable used before production {name}")
                if variable.produced_by not in step.depends_on:
                    errors.append(f"{step.step_id}: missing producer dependency {name}")
        for name, path in step.extract.items():
            variable = scenario.variables.get(name)
            if variable is None or variable.produced_by != step.step_id or variable.extraction != path:
                errors.append(f"{step.step_id}: inconsistent extraction {name}")
            if not path.startswith("$.body.") or path[7:].replace("[0]", "[]") not in response_fields(endpoint):
                errors.append(f"{step.step_id}: extraction absent from response schema {path}")
    for name, variable in scenario.variables.items():
        if variable.source == "extracted":
            producer = next((s for s in scenario.call_sequence if s.step_id == variable.produced_by), None)
            if producer is None or name not in producer.extract:
                errors.append(f"Missing variable producer: {name}")
    for symbol, binding in scenario.bindings.items():
        for name in re.findall(r'\$([\w.-]+)', str(binding.get("fields", {}))):
            if name not in scenario.variables:
                errors.append(f"Unknown resource variable: {symbol}.{name}")
        for sid in binding.get("observations", []):
            if sid not in positions:
                errors.append(f"Unknown resource observation: {sid}")
    for phase in ("precondition", "security_policy", "postcondition"):
        for predicate in getattr(scenario, phase):
            if len(predicate.arguments) not in ARITIES.get(predicate.name, set()):
                errors.append(f"Invalid predicate: {predicate.name}")
            for term in predicate.arguments:
                collection = {"actor": scenario.actors, "resource": scenario.bindings,
                              "property": scenario.bindings, "operation": scenario.bindings,
                              "variable": scenario.variables, "step": positions}.get(term.kind)
                if collection is not None and term.value not in collection:
                    errors.append(f"Unknown {term.kind} reference: {term.value}")
                if term.kind == "step" and term.value in positions and phase != "postcondition":
                    if checkpoint is not None and positions[term.value] >= checkpoint:
                        errors.append(f"Condition references future step: {term.value}")
                if term.kind == "variable" and term.value in scenario.variables and phase != "postcondition":
                    producer = scenario.variables[term.value].produced_by
                    if producer and checkpoint is not None and positions.get(producer, len(positions)) >= checkpoint:
                        errors.append(f"Condition references future variable: {term.value}")
    return errors
