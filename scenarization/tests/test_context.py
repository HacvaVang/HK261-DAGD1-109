from copy import deepcopy
from pathlib import Path

import pytest
from pydantic import ValidationError

from scenarization.context_loader import load_context
from scenarization.models.context import InstantiationContext, InstantiationRequest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def context():
    return load_context(
        ROOT / "prompt_architecture/response_1796387236965.json",
        ROOT / "prompt_architecture/output/qwen3_4b_vAmPI/result_20261215_011352.json",
    )


def test_real_join(context):
    assert len(context.endpoints) == len(context.semantic_results) == 14
    assert len(context.dependency_edges) == 19
    assert not context.unresolved_information
    assert context.actor_pool == []
    assert sum(len(e["findings"]) for e in context.semantic_results.values()) == 3


@pytest.mark.parametrize("case", ["duplicate", "identity", "dangling"])
def test_invalid_links(context, case):
    data = deepcopy(context.model_dump())
    if case == "duplicate":
        data["endpoints"].append(data["endpoints"][0])
    elif case == "identity":
        next(iter(data["semantic_results"].values()))["path"] = "/wrong"
    else:
        data["dependency_edges"][0]["producer"] = "missing"
    with pytest.raises(ValidationError):
        InstantiationContext.model_validate(data)


def test_request(context):
    request = InstantiationRequest(template_id="T01", target_endpoint_id="GET /createdb",
                                   generation_strategy="COVERAGE_DRIVEN")
    context.validate_request(request)
    with pytest.raises(ValidationError):
        InstantiationRequest(template_id="T01", target_endpoint_id="GET /createdb",
                             generation_strategy="HYPOTHESIS_DRIVEN")
    request.finding = {"category": "invented"}
    with pytest.raises(ValueError, match="Finding"):
        context.validate_request(request)
