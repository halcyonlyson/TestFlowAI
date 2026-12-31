from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app


CASE = {
    "requirement_id": 1, "title": "Demo", "description": "Original",
    "preconditions": "Ready", "test_steps": ["Enter value", "Save"],
    "expected_result": "Saved", "priority": "HIGH", "test_type": "Functional",
}
RUN = {"test_case_id": 1, "result": "FAIL", "actual_result": "Error", "notes": "First"}
BUG = {
    "execution_id": 1, "title": "Save failed", "description": "Demo",
    "steps_to_reproduce": CASE["test_steps"], "expected_result": "Saved",
    "actual_result": "Error", "severity": "CRITICAL", "priority": "HIGH",
}


@pytest.fixture
def draft(tmp_path):
    with TestClient(create_app(tmp_path / "history.sqlite3")) as api:
        api.post("/projects", json={"name": "An’s Pet"})
        api.post("/requirements", json={"project_id": 1, "title": "Demo"})
        assert api.post("/test-cases", json=CASE).status_code == 201
        yield api


@pytest.fixture
def api(draft):
    assert draft.post("/test-cases/1/approve").status_code == 200
    return draft


@pytest.fixture
def reported(api):
    assert api.post("/executions", json=RUN).status_code == 201
    assert api.post("/bugs", json=BUG).status_code == 201
    return api


def test_review_required(draft):
    assert draft.post("/executions", json=RUN).status_code == 409
    draft.post("/test-cases/1/reject")
    assert draft.post("/executions", json=RUN).status_code == 409
    assert draft.get("/executions").json() == []


def test_history(api):
    original = api.get("/test-cases/1").json()
    first = api.post("/executions", json=RUN).json()
    assert first["snapshot"] == original
    assert datetime.fromisoformat(first["executed_at"]).tzinfo
    assert first["notes"] == "First"
    changed = dict(CASE, title="Edited", test_steps=["New step"])
    assert api.put("/test-cases/1", json=changed).status_code == 200
    assert api.post("/executions", json=RUN).status_code == 409
    approved = api.post("/test-cases/1/approve").json()
    second = api.post("/executions", json=dict(RUN, result="PASS", actual_result="Saved")).json()
    assert second["snapshot"] == approved
    assert second["id"] != first["id"]
    assert api.get("/executions/1").json() == first
    assert api.get("/executions?test_case_id=1").json() == [second, first]
    api.post("/test-cases", json=CASE)
    assert api.get("/executions?test_case_id=2").json() == []
    assert api.put("/executions/1", json=RUN).status_code == 405
    assert api.delete("/executions/1").status_code == 405
    for parent in ("test-cases", "requirements", "projects"):
        assert api.delete(f"/{parent}/1").status_code == 409
    assert api.get("/executions/1").json() == first


@pytest.mark.parametrize("bad", [
    {"test_case_id": False}, {"test_case_id": 0}, {"result": "SKIP"},
    {"actual_result": " "}, {"notes": "x"*2001}, {"snapshot": {}}, {"executed_at": "now"},
])
def test_invalid_run(api, bad):
    assert api.post("/executions", json={**RUN, **bad}).status_code == 422
    assert api.get("/executions").json() == []


@pytest.mark.parametrize("result", ["PASS", "BLOCKED"])
def test_only_fail(reported, result):
    api = reported
    assert api.post("/executions", json=dict(RUN, result=result)).status_code == 201
    data = dict(BUG, execution_id=2)
    assert api.post("/bugs", json=data).status_code == 409
    assert api.put("/bugs/1", json=data).status_code == 409
    assert api.get("/bugs?execution_id=2").json() == []
    assert api.get("/bugs/1").json()["execution_id"] == 1


@pytest.mark.parametrize("bad", [
    {"title": " "}, {"description": ""}, {"severity": "X"}, {"priority": "urgent"},
    {"steps_to_reproduce": []}, {"steps_to_reproduce": [" "]}, {"actual_result": ""},
    {"expected_result": " "}, {"execution_id": -1}, {"status": "CLOSED"},
    {"created_at": "now"}, {"updated_at": "now"},
])
def test_invalid_bug(reported, bad):
    data = {**BUG, **bad}
    assert reported.post("/bugs", json=data).status_code == 422
    assert reported.put("/bugs/1", json=data).status_code == 422
    assert len(reported.get("/bugs").json()) == 1


def test_bug_crud(reported):
    api = reported
    original = api.get("/bugs/1").json()
    assert original["status"] == "OPEN"
    assert api.get("/bugs?execution_id=1").json() == [original]
    updated = api.put("/bugs/1", json=dict(BUG, title="New title")).json()
    assert updated["title"] == "New title"
    assert updated["created_at"] == original["created_at"]
    assert updated["updated_at"] > original["updated_at"]
    assert api.delete("/bugs/1").status_code == 204
    assert api.get("/bugs/1").status_code == 404
    assert api.get("/executions/1").json()["result"] == "FAIL"
    assert api.delete("/test-cases/1").status_code == 409


def test_all_transitions_and_manual_close(reported):
    api = reported
    allowed = {
        "OPEN": ["IN_PROGRESS"], "IN_PROGRESS": ["RESOLVED"],
        "RESOLVED": ["CLOSED", "REOPENED"], "CLOSED": ["REOPENED"],
        "REOPENED": ["IN_PROGRESS"],
    }
    path = "/bugs/1/status"
    assert api.patch(path, json={"status": "DONE"}).status_code == 422
    assert api.patch(path, json={"status": "IN_PROGRESS", "title": "x"}).status_code == 422
    for target in ["IN_PROGRESS", "RESOLVED", "REOPENED", "IN_PROGRESS", "RESOLVED",
                   "CLOSED", "REOPENED"]:
        current = api.get("/bugs/1").json()
        status = current["status"]
        for invalid in set(allowed) - set(allowed[status]):
            assert api.patch(path, json={"status": invalid}).status_code == 409
        if status == "RESOLVED":
            assert api.post("/executions", json=dict(RUN, result="PASS")).status_code == 201
        assert api.get("/bugs/1").json() == current
        result = api.patch(path, json={"status": target}).json()
        assert result["status"] == target
        assert result["updated_at"] > current["updated_at"]


def test_missing(reported):
    api = reported
    missing = dict(BUG, execution_id=99)
    for response in [
        api.post("/executions", json=dict(RUN, test_case_id=99)),
        api.get("/executions/99"), api.get("/executions?test_case_id=99"),
        api.get("/bugs?execution_id=99"), api.post("/bugs", json=missing),
        api.put("/bugs/1", json=missing), api.get("/bugs/99"),
        api.put("/bugs/99", json=BUG), api.delete("/bugs/99"),
        api.patch("/bugs/99/status", json={"status": "IN_PROGRESS"}),
    ]:
        assert response.status_code == 404
