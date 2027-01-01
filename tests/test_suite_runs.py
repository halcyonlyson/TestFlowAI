import pytest

from tests.support import admin_client
from backend.main import create_app


CASE = {"requirement_id": 1, "title": "Checkout", "description": "demo", "preconditions": "ready",
        "test_steps": ["submit"], "expected_result": "saved", "priority": "HIGH", "test_type": "UI"}


@pytest.fixture
def api(tmp_path):
    with admin_client(create_app(tmp_path / "suite.sqlite3")) as client:
        client.post("/projects", json={"name": "Store"})
        client.post("/requirements", json={"project_id": 1, "title": "Checkout"})
        client.post("/test-cases", json=CASE)
        client.post("/test-cases/1/approve")
        yield client


def test_suite_and_run_snapshot_result(api):
    suite = api.post("/test-suites", json={"project_id": 1, "name": "Smoke"}).json()
    assert suite["case_ids"] == []
    assert api.post(f"/test-suites/{suite['id']}/cases", json={"test_case_id": 1}).status_code == 200
    assert api.post(f"/test-suites/{suite['id']}/cases", json={"test_case_id": 1}).status_code == 409
    run = api.post("/test-runs", json={"project_id": 1, "name": "Nightly", "suite_id": suite["id"]}).json()
    assert run["status"] == "PLANNED" and run["cases"][0]["result"] == "NOT_RUN"
    snapshot = run["cases"][0]["snapshot"]
    assert api.patch(f"/test-runs/{run['id']}/status", json={"status": "RUNNING"}).status_code == 200
    updated = api.patch(f"/test-runs/{run['id']}/cases/{run['cases'][0]['id']}",
                        json={"result": "FAIL", "actual_result": "error"}).json()
    assert updated["cases"][0]["execution_id"] == 1
    assert updated["cases"][0]["snapshot"] == snapshot
    assert api.patch(f"/test-runs/{run['id']}/cases/{run['cases'][0]['id']}",
                     json={"result": "PASS", "actual_result": "saved"}).status_code == 409
    assert api.get("/executions/1").json()["snapshot"] == snapshot
    assert api.get("/audit-logs?resource_type=test_run").status_code == 200


def test_run_rejects_duplicates_wrong_project_and_bad_status(api):
    api.post("/projects", json={"name": "Other"})
    assert api.post("/test-runs", json={"project_id": 1, "name": "Bad", "test_case_ids": [1, 1]}).status_code == 409
    assert api.post("/test-runs", json={"project_id": 2, "name": "Bad", "test_case_ids": [1]}).status_code == 409
    suite = api.post("/test-suites", json={"project_id": 1, "name": "Smoke"}).json()
    run = api.post("/test-runs", json={"project_id": 1, "name": "One", "suite_id": suite["id"], "test_case_ids": []})
    assert run.status_code == 422


def test_run_uses_current_project_scope(api):
    assert api.get("/test-suites?project_id=2").status_code == 404
    assert api.get("/test-runs/99").status_code == 404
