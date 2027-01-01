import secrets

from fastapi.testclient import TestClient
from tests.support import admin_client, login
from backend.main import create_app


def prepare(api):
    api.post("/projects", json={"name": "Assigned project"})
    api.post("/requirements", json={"project_id": 1, "title": "Checkout"})
    api.post("/test-cases", json={"requirement_id": 1, "title": "Submit", "description": "demo",
                                  "preconditions": "ready", "test_steps": ["submit"],
                                  "expected_result": "saved", "priority": "HIGH", "test_type": "UI"})
    api.post("/test-cases/1/approve")
    suite = api.post("/test-suites", json={"project_id": 1, "name": "Smoke"}).json()
    api.post(f"/test-suites/{suite['id']}/cases", json={"test_case_id": 1})
    return api.post("/test-runs", json={"project_id": 1, "name": "Run", "suite_id": suite["id"]}).json()


def test_assign_reassign_revoke_and_tester_result(tmp_path):
    with admin_client(create_app(tmp_path / "assignment.sqlite3")) as admin:
        run = prepare(admin)
        password = secrets.token_urlsafe(20)
        tester = admin.post("/users", json={"username": "runner", "role": "TESTER", "password": password}).json()
        admin.post("/projects/1/members", json={"user_id": tester["id"]})
        path = f"/test-runs/{run['id']}/cases/{run['cases'][0]['id']}"
        assigned = admin.patch(path + "/assignment", json={"user_id": tester["id"]}).json()
        item = assigned["cases"][0]
        assert item["assigned_to_id"] == tester["id"] and item["assigned_at"]
        client = TestClient(admin.app)
        assert login(client, "runner", password).status_code == 200
        assert client.get("/test-runs/assigned").json()[0]["id"] == run["id"]
        assert client.patch(path, json={"result": "PASS", "actual_result": "saved"}).status_code == 200
        assert admin.patch(path + "/assignment", json={"user_id": None}).status_code == 409
        client.close()


def test_assignment_project_role_and_revoke_before_result(tmp_path):
    with admin_client(create_app(tmp_path / "assignment-scope.sqlite3")) as admin:
        run = prepare(admin)
        password = secrets.token_urlsafe(20)
        tester = admin.post("/users", json={"username": "runner2", "role": "TESTER", "password": password}).json()
        other = admin.post("/users", json={"username": "other", "role": "TESTER", "password": secrets.token_urlsafe(20)}).json()
        admin.post("/projects/1/members", json={"user_id": tester["id"]})
        admin.post("/projects", json={"name": "Other"})
        admin.post("/projects/2/members", json={"user_id": other["id"]})
        path = f"/test-runs/{run['id']}/cases/{run['cases'][0]['id']}/assignment"
        assert admin.patch(path, json={"user_id": other["id"]}).status_code == 409
        assert admin.patch(path, json={"user_id": tester["id"]}).status_code == 200
        client = TestClient(admin.app)
        assert login(client, "runner2", password).status_code == 200
        assert client.get("/test-runs/assigned").status_code == 200
        assert admin.delete(f"/projects/1/members/{tester['id']}").status_code == 204
        assert client.get("/test-runs/assigned").status_code == 403
        client.close()
        assert admin.patch(path, json={"user_id": other["id"]}).status_code == 409
        assert admin.patch(path, json={"user_id": None}).status_code == 200
        assert admin.patch(path, json={"user_id": None}).status_code == 409
        logs = admin.get("/audit-logs?resource_type=test_run_case").json()
        assert {log["action"] for log in logs} >= {"assign", "unassign"}
