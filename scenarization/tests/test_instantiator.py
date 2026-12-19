import copy
import json
from collections import Counter
from pathlib import Path

import pytest

from scenarization import scenarize
from scenarization.context_loader import load_context
from scenarization.instantiator import Instantiator, InstantiationError
from scenarization.models.context import InstantiationRequest
from scenarization.models.scenario import AbstractTestScenario
from scenarization.template_library import TemplateLibrary
from scenarization.template_loader import load_templates
from scenarization.validator import validate_scenario

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def inputs():
    context = load_context(
        ROOT / "prompt_architecture/response_1796387236965.json",
        ROOT / "prompt_architecture/output/qwen3_4b_vAmPI/result_20261215_011352.json",
        [{"actor_id": name, "role": role, "credentials_source": "external"}
         for name, role in [("basic1", "user"), ("basic2", "user"), ("admin", "admin")]],
    )
    return context, TemplateLibrary(load_templates(ROOT / "scenarization/templates"))


def instantiate(inputs, template="T01", target="GET /users/v1/{username}"):
    context, library = inputs
    return Instantiator(context).instantiate(library.get_by_id(template), InstantiationRequest(
        template_id=template, target_endpoint_id=target, generation_strategy="COVERAGE_DRIVEN"))


def test_vampi_hybrid_determinism_and_roundtrip(inputs):
    context, library = inputs
    first = scenarize(context, library)
    assert first == scenarize(context, library)
    assert first["coverage"]["baseline_ratio"] == 1
    assert set(s["category"] for s in first["scenarios"]) == {"BOLA", "BOPLA", "BFLA", "BASELINE"}
    assert any(s["category"] == "BOPLA" and s["generation_strategy"] == "COVERAGE_DRIVEN" for s in first["scenarios"])
    for payload in first["scenarios"]:
        scenario = AbstractTestScenario.model_validate_json(json.dumps(payload))
        assert not validate_scenario(scenario, context)
    assert any("password cannot be observed" in failure["reason"] for failure in first["report"])


@pytest.mark.parametrize("template,target", [
    ("T01", "GET /users/v1/{username}"), ("T02", "GET /users/v1"),
    ("T03", "PUT /users/v1/{username}/email"), ("T04", "DELETE /users/v1/{username}"),
    ("T06", "GET /users/v1/{username}"), ("T07", "GET /users/v1"),
    ("T08", "POST /books/v1"), ("T09", "PUT /users/v1/{username}/email"),
    ("T10", "DELETE /users/v1/{username}"), ("T11", "GET /"),
])
def test_supported_templates(inputs, template, target):
    scenario = instantiate(inputs, template, target)
    assert scenario.target_endpoint_id == target
    assert scenario.precondition and scenario.postcondition


def test_no_actor_fails_explicitly(inputs):
    context, _ = inputs
    context.actor_pool = []
    with pytest.raises(InstantiationError, match="actor"):
        instantiate(inputs)


def test_bola_actors_same_role_distinct_identity(inputs):
    scenario = instantiate(inputs)
    assert scenario.actors["A"]["role"] == scenario.actors["B"]["role"]
    assert scenario.actors["A"]["actor_id"] != scenario.actors["B"]["actor_id"]


def test_bfla_mutating_baseline_uses_independent_resource(inputs):
    scenario = instantiate(inputs, "T10", "DELETE /users/v1/{username}")
    calls = [s for s in scenario.call_sequence if s.endpoint_id == scenario.target_endpoint_id]
    assert len(calls) == 2
    assert calls[0].request["path_params"] != calls[1].request["path_params"]


@pytest.mark.parametrize("mutation", ["variable", "operation", "actor", "dependency", "predicate", "future"])
def test_validator_rejects_invalid_scenario(inputs, mutation):
    scenario = instantiate(inputs)
    step = scenario.call_sequence[-1]
    if mutation == "variable":
        step.request["body"] = "$missing"
    elif mutation == "operation":
        step.endpoint_id = "GET /missing"
    elif mutation == "actor":
        step.actor = "missing"
    elif mutation == "dependency":
        step.depends_on.append(step.step_id)
    elif mutation == "predicate":
        scenario.postcondition[0].name = "INVALID"
    else:
        term = next(p.arguments[0] for p in scenario.precondition if p.name == "STEP_SUCCEEDED")
        term.value = step.step_id
    assert validate_scenario(scenario, inputs[0])


def test_parent_link_missing_is_failure(inputs):
    with pytest.raises(InstantiationError, match="CRUD|parent-link"):
        instantiate(inputs, "T05", "POST /books/v1")


def test_ir_input_preserved(inputs):
    context, library = inputs
    before = copy.deepcopy(context.model_dump())
    scenarize(context, library)
    assert context.model_dump() == before


def test_parent_child_with_explicit_odg(inputs):
    context, _ = inputs
    definitions = [
        ("POST /parents", "parent", "CREATE", {"parent_id": {"type": "string"}}, []),
        ("POST /children", "child", "CREATE", {"child_id": {"type": "string"}, "parent_id": {"type": "string"}}, []),
        ("GET /children/{child_id}", "child", "READ", None, [{"name": "child_id", "required": True}]),
    ]
    for eid, resource, crud, fields, params in definitions:
        method, path = eid.split(" ", 1)
        endpoint = {"endpoint_id": eid, "method": method, "path": path, "operation_id": eid,
                    "path_params": params, "auth_required": False,
                    "responses": [{"status_code": "200", "json_schema": {"type": "object", "properties": {
                        "parent_id": {"type": "string"}, "child_id": {"type": "string"}}}}]}
        if fields:
            endpoint["request_body"] = {"json_schema": {"type": "object", "properties": fields}}
        context.endpoints.append(endpoint)
        context.semantic_results[eid] = {**endpoint, "semantic_metadata": {"crud": crud, "resource_type": resource}}
        context.resource_tree["children"].append({"resource": resource, "kind": "item" if params else "collection",
                                                 "operations": [{"endpoint_id": eid}], "children": []})
    context.dependency_edges.append({"consumer": "POST /children", "producer": "POST /parents",
                                     "param": "parent_id", "location": "body", "kind": "resource_id",
                                     "producer_field": "parent_id"})
    scenario = instantiate(inputs, "T05", "POST /children")
    attack = next(s for s in scenario.call_sequence if s.purpose == "SECURITY_TEST")
    assert attack.request["body"]["parent_id"] == "$parent.identifier"
    assert scenario.variables["parent.identifier"].produced_by in attack.depends_on


def test_missing_credentials_are_reported(inputs):
    for actor in inputs[0].actor_pool:
        actor.pop("credentials_source")
    with pytest.raises(InstantiationError, match="credentials_source"):
        instantiate(inputs, "T11", "GET /me")


def test_dependency_cycle_fails(inputs):
    context, _ = inputs
    endpoint = context.endpoints[0]
    endpoint["query_params"] = [{"name": "loop", "required": True}]
    context.dependency_edges.append({"consumer": endpoint["endpoint_id"], "producer": endpoint["endpoint_id"],
                                     "param": "loop", "location": "query", "producer_field": "message"})
    with pytest.raises(InstantiationError, match="cycle"):
        instantiate(inputs, "T11", endpoint["endpoint_id"])


def test_odg_extraction_and_dependency(inputs):
    scenario = instantiate(inputs, "T11", "GET /users/v1/{username}")
    # Path resources are created from the IR CREATE operation when possible.
    assert any(s.purpose == "SETUP" for s in scenario.call_sequence)
    context, _ = inputs
    context.semantic_results["POST /users/v1/register"]["semantic_metadata"]["crud"] = "UNKNOWN"
    # Direct emit is exercised by a target with an ODG dependency in a query parameter.
    target = context.endpoints[0]
    target["query_params"] = [{"name": "username", "required": True}]
    context.dependency_edges.append({"consumer": target["endpoint_id"], "producer": "GET /users/v1",
                                     "param": "username", "location": "query", "producer_field": "users[].username"})
    scenario = instantiate(inputs, "T11", target["endpoint_id"])
    extracted = [(name, v) for name, v in scenario.variables.items() if v.source == "extracted"]
    assert extracted
    for name, variable in extracted:
        assert variable.produced_by in scenario.call_sequence[-1].depends_on
