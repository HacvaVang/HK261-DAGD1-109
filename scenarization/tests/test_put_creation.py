"""RESTaurant creates menu items with PUT /menu; the items must still get scenarios."""
import json
from pathlib import Path

import pytest

from scenarization import scenarize
from scenarization.instantiator import creates_by_put
from scenarization.models.context import InstantiationContext
from scenarization.template_library import TemplateLibrary
from scenarization.template_loader import load_templates

ROOT = Path(__file__).resolve().parents[2]
IDENTITY = ("endpoint_id", "path", "method", "operation_id", "summary")


@pytest.fixture(scope="module")
def context():
    """No LLM output needed: CRUD hints come from the method, findings are empty."""
    ir = json.loads((ROOT / "web/ir/restaurant/restaurant.json").read_text(encoding="utf-8"))["data"]
    crud = {"GET": "READ", "POST": "CREATE", "PUT": "UPDATE", "PATCH": "UPDATE", "DELETE": "DELETE"}
    semantic = {e["endpoint_id"]: {**{k: e.get(k) for k in IDENTITY}, "findings": [],
                                   "semantic_metadata": {"crud": crud[e["method"].upper()]}} for e in ir["endpoints"]}
    actors = json.loads((ROOT / "scenarization/fixtures/actors.restaurant.json").read_text(encoding="utf-8"))
    return InstantiationContext(endpoints=ir["endpoints"], dependency_edges=ir["dependency_stats"]["edges"],
                                resource_tree=ir["resource_tree"]["root"], semantic_results=semantic, actor_pool=actors)


def test_only_put_on_a_collection_with_updatable_items_creates(context):
    assert [e["endpoint_id"] for e in context.endpoints if creates_by_put(context, e)] == ["PUT /menu"]


def test_every_operation_has_a_baseline_scenario(context):
    result = scenarize(context, TemplateLibrary(load_templates(ROOT / "scenarization/templates")))
    missing = {e["endpoint_id"] for e in context.endpoints} - set(result["coverage"]["baseline_endpoints"])
    assert not missing


def test_delete_item_uses_the_item_created_in_setup(context):
    result = scenarize(context, TemplateLibrary(load_templates(ROOT / "scenarization/templates")))
    scenario = next(s for s in result["scenarios"]
                    if s["target_endpoint_id"] == "DELETE /menu/{item_id}" and s["category"] == "BFLA")
    attack = next(s for s in scenario["call_sequence"] if s["purpose"] == "SECURITY_TEST")
    setup = next(s for s in scenario["call_sequence"] if s["step_id"] in attack["depends_on"])
    assert setup["endpoint_id"] == "PUT /menu"
    name = attack["request"]["path_params"]["item_id"].lstrip("$")
    assert setup["extract"][name] == "$.body.id"
    assert scenario["actors"]["A"]["role"] != scenario["actors"]["B"]["role"]
