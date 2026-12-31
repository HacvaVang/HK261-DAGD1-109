"""Bộ chọn ngữ cảnh và vòng chạy của test_prompt.py, dùng Ollama giả (không cần GPU)."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import prompt_architecture.prompt as runner
from api_context_selector import APIContextSelector

IR = ROOT.parent / "web" / "ir"
ANSWER = json.dumps({"semantic_metadata": {}, "status": {}, "findings": []})


def selector(lab):
    return APIContextSelector(json.loads((IR / lab / f"{lab}.json").read_text(encoding="utf-8")))


def test_nested_collection_keeps_its_parent_resource():
    picked = selector("vampi").resource_selection("PUT /users/v1/{username}/password")
    assert {"GET /users/v1", "GET /users/v1/{username}", "DELETE /users/v1/{username}"} <= picked


def test_service_prefix_does_not_pull_in_the_whole_service():
    picked = selector("crapi").resource_selection("GET /workshop/api/shop/orders/{order_id}")
    assert "PUT /workshop/api/shop/orders/{order_id}" in picked
    assert not any("/mechanic" in key or "/products" in key for key in picked)


def test_operation_outside_any_collection_uses_nearest_namespace():
    picked = selector("crapi").resource_selection("POST /identity/api/auth/login")
    assert "POST /identity/api/auth/signup" in picked
    assert not any("/vehicle" in key for key in picked)


def test_login_is_context_for_its_consumers_but_not_the_reverse():
    s = selector("crapi")
    login = "POST /identity/api/auth/login"
    assert login in s.dependency_selection("GET /identity/api/v2/user/dashboard")
    assert "GET /identity/api/v2/user/dashboard" not in s.dependency_selection(login)


def test_too_long_prompt_is_rejected_before_calling_ollama(monkeypatch):
    monkeypatch.setattr(runner.urllib.request, "urlopen", lambda *a, **k: pytest.fail("đã gọi Ollama"))
    with pytest.raises(runner.PromptTooLongError):
        runner.call_ollama("s", "x" * 200_000, {}, "001", "GET /x")


@pytest.fixture
def run(monkeypatch, tmp_path):
    """Chạy main() trên vAmPI; trả về (mã thoát, file result, file debug, file run_config, danh sách đã gọi)."""
    (tmp_path / "assembled").mkdir()
    (tmp_path / "assembled" / "v1.md").write_text("system", encoding="utf-8")
    monkeypatch.setattr(runner, "ASSEMBLE_DIR", tmp_path / "assembled")
    monkeypatch.setattr(runner, "SAVE_DEBUG_FILES", False)
    monkeypatch.setattr(runner, "loaded_model_status", lambda model: {"gpu_percent": 100.0})

    def go(name, fail=None, extra=()):
        called = []

        def fake(system, user, schema, debug_prefix, endpoint_id, model, num_ctx):
            called.append(endpoint_id)
            if fail and endpoint_id in fail:
                raise fail[endpoint_id]
            return ANSWER, {"model": model, "total_seconds": 1.0, "prompt_tokens": 10}

        monkeypatch.setattr(runner, "RESULT_DIR", tmp_path / name)
        monkeypatch.setattr(runner, "call_ollama", fake)
        monkeypatch.setattr(sys, "argv", ["test_prompt.py", "--ir", str(IR / "vampi"), *extra])
        code = runner.main()
        files = [tmp_path / name / "qwen3_4b_VAmPI" / f"{kind}.json" for kind in ("result", "debug", "run_config")]
        return code, *files, called

    return go


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_full_run_saves_every_operation(run):
    code, result, stat, config, called = run("a")
    assert code == 0 and len(called) == 14
    assert len(read(result)["endpoints"]) == len(read(stat)) == 14
    assert read(config)["model"] == "qwen3:4b" and read(config)["failed"] == {}


def test_one_failure_does_not_lose_the_others_and_resume_runs_only_the_missing(run):
    bad = "GET /me"
    code, result, _, config, called = run("a", fail={bad: RuntimeError("hỏng")})
    assert code == 1 and len(called) == 14
    assert len(read(result)["endpoints"]) == 13 and list(read(config)["failed"]) == [bad]

    code, result, stat, _, called = run("b", extra=["--resume", str(result)])
    assert code == 0 and called == [bad]
    assert len(read(result)["endpoints"]) == len(read(stat)) == 14


def test_resume_in_place_and_rerun_keep_the_previous_run(run):
    bad = "GET /me"
    _, result, _, _, _ = run("a", fail={bad: RuntimeError("hỏng")})
    code, result, stat, _, called = run("a", extra=["--resume", str(result)])
    assert code == 0 and called == [bad]
    assert len(read(result)["endpoints"]) == len(read(stat)) == 14
    archived = list(result.parent.glob("result_*.json"))
    assert len(archived) == 1 and len(read(archived[0])["endpoints"]) == 13


def test_lost_connection_stops_but_keeps_finished_work(run):
    code, result, _, _, called = run("a", fail={"GET /me": ConnectionResetError("mất")})
    assert code == 1 and called[-1] == "GET /me"
    assert len(read(result)["endpoints"]) == len(called) - 1


def test_folder_with_several_specs_is_refused(monkeypatch, tmp_path):
    (tmp_path / "v1.md").write_text("system", encoding="utf-8")
    monkeypatch.setattr(runner, "ASSEMBLE_DIR", tmp_path)
    monkeypatch.setattr(runner, "call_ollama", lambda *a, **k: pytest.fail("đã gọi Ollama"))
    monkeypatch.setattr(sys, "argv", ["test_prompt.py", "--ir", str(IR)])
    assert runner.main() == 1
