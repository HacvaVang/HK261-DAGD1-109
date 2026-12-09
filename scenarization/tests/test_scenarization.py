import json, pathlib, copy
import pytest
from scenarization import scenarize
from scenarization.models import LLMOutput
from scenarization.odg import build_odg
from scenarization.templates import select_template
from scenarization.validator import validate
from scenarization.models import TestScenario as Scn

FX = json.load(open(pathlib.Path(__file__).parent.parent / "fixtures/vampi_llm_output.json"))

@pytest.fixture(scope="module")
def res(): return scenarize(copy.deepcopy(FX))

def scn(res, fid): return next(s for s in res["scenarios"] if s["finding_id"] == fid)
def seq(s): return [(c["purpose"], c["operation"]["operation_id"], c["actor"]) for c in s["call_sequence"]]

def test_template_selection_crud_aware():
    assert select_template("BOLA", "U", None).template_id == "BOLA_OBJECT_UPDATE"
    assert select_template("BOPLA", "C", None).template_id == "BOPLA_CREATE_INJECTION"
    assert select_template("BFLA", "NONE", None).template_id == "BFLA_FUNCTION_ACCESS"
    assert select_template("BOLA", "NONE", None) is None

def test_odg_heuristic_has_no_self_dependency():
    odg = build_odg(LLMOutput(**FX).operations)
    assert all(e.consumer != e.producer for e in odg.edges)

def test_bola_read(res):
    s = scn(res, "F1")
    assert seq(s)[-3:] == [("SETUP", "add_book", "userA"), ("BASELINE", "get_book", "userA"), ("SECURITY_TEST", "get_book", "userB")]
    assert s["owasp_category"] == "API1:2023" and s["abstract_sequence"] == "C^A,R^A,R^B"
    tgt = s["call_sequence"][-1]
    assert tgt["request"]["path_params"]["book_title"] == "$var.book.book_title"
    assert s["variables"]["book.book_title"]["source"].endswith("request.body.book_title")

def test_bola_update_has_verification_and_dependency(res):
    s = scn(res, "F2")
    assert [p for p, *_ in seq(s)][-4:] == ["SETUP", "BASELINE", "SECURITY_TEST", "VERIFICATION"]
    assert "VALUE_UNCHANGED" in json.dumps(s["post_condition"])
    assert any(c["operation"]["operation_id"] == "login" for c in s["call_sequence"])

def test_bopla_create_injection(res):
    s = scn(res, "F4")
    tgt = next(c for c in s["call_sequence"] if c["purpose"] == "SECURITY_TEST")
    assert tgt["request"]["body"]["admin"] == "$inject.admin"
    assert s["metadata"]["retest_with_alternative_value"] is True
    assert "inject.admin" in s["variables"]

def test_bopla_property_read(res):
    s = scn(res, "F5")
    assert s["post_condition"]["type"] == "not"

def test_bfla_fresh_setup_for_mutating_op(res):
    s = scn(res, "F6")
    setups = [c for c in s["call_sequence"] if c["purpose"] == "SETUP" and c["operation"]["operation_id"] == "register_user"]
    assert len(setups) == 2                                   # baseline & test chạy trên 2 instance tương đương
    assert any(k.endswith(".g2") for k in s["variables"])
    tgt = next(c for c in s["call_sequence"] if c["purpose"] == "SECURITY_TEST")
    assert tgt["request"]["path_params"]["username"].endswith(".g2")

def test_report_explains_every_non_generated_finding(res):
    r = res["report"]
    assert r["skipped"][0]["finding"] == "F7"
    assert {x["finding"] for x in r["unsupported"]} == {"F8"}
    assert {x["finding"] for x in r["failed"]} == {"F9"}
    assert res["stats"]["generated"] + sum(map(len, r.values())) == 9

def test_all_generated_scenarios_pass_validator(res):
    for d in res["scenarios"]:
        assert validate(Scn(**d)) == []

def test_missing_producer_reports_failure():
    d = copy.deepcopy(FX)
    d["operations"] = [o for o in d["operations"] if o["operation_id"] != "add_book"]
    r = scenarize(d)
    assert any(x["finding"] == "F1" and "path param" in x["reason"] for x in r["report"]["failed"])

def test_validator_catches_use_before_define(res):
    s = Scn(**copy.deepcopy(scn(res, "F1")))
    s.call_sequence[-1].request["path_params"]["book_title"] = "$var.book.nope"
    assert any("chưa định nghĩa" in e for e in validate(s))
