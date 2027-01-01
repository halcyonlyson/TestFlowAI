import httpx

from backend import api_runner
from tests.support import admin_client
from backend.main import create_app


def setup_case(api):
    api.post("/projects", json={"name": "Env project"})
    api.post("/requirements", json={"project_id": 1, "title": "Checkout"})
    api.post("/test-cases", json={"requirement_id": 1, "title": "Submit", "description": "demo",
                                  "preconditions": "ready", "test_steps": ["submit"],
                                  "expected_result": "saved", "priority": "HIGH", "test_type": "UI"})
    api.post("/test-cases/1/approve")
    suite = api.post("/test-suites", json={"project_id": 1, "name": "Smoke"}).json()
    api.post(f"/test-suites/{suite['id']}/cases", json={"test_case_id": 1})
    return suite


def test_environment_crud_health_and_run_snapshot(tmp_path, monkeypatch):
    with admin_client(create_app(tmp_path / "environment.sqlite3")) as api:
        setup_case(api)
        env = api.post("/environments", json={"project_id": 1, "name": "QA", "kind": "TEST",
                                               "base_url": "https://api.example.org", "version": "2027.01"}).json()
        assert env["active"] is True
        assert api.post("/environments", json={"project_id": 1, "name": "QA", "kind": "TEST",
                                                "base_url": "https://api.example.org", "version": "2027.02"}).status_code == 409
        async def resolve(host): return "93.184.216.34"
        monkeypatch.setattr(api_runner, "resolve", resolve)
        monkeypatch.setattr(api_runner.httpx, "AsyncHTTPTransport", lambda **kw: httpx.MockTransport(
            lambda request: httpx.Response(200, json={"ok": True})))
        health = api.post(f"/environments/{env['id']}/health")
        assert health.status_code == 200 and health.json()["ok"] is True
        run = api.post("/test-runs", json={"project_id": 1, "name": "QA run",
                                           "suite_id": 1, "environment_id": env["id"]}).json()
        assert run["environment_snapshot"]["base_url"] == "https://api.example.org"
        assert api.put(f"/environments/{env['id']}", json={"project_id": 1, "name": "QA", "kind": "TEST",
                                                           "base_url": "https://api.example.org", "version": "2027.03"}).status_code == 200
        assert api.get(f"/test-runs/{run['id']}").json()["environment_snapshot"]["version"] == "2027.01"
        assert api.get("/audit-logs?resource_type=environment").status_code == 200


def test_environment_security_project_and_inactive(tmp_path):
    with admin_client(create_app(tmp_path / "environment-security.sqlite3")) as api:
        setup_case(api)
        for url in ("http://api.example.org", "https://127.0.0.1", "https://api.example.org:8443", "https://x@api.example.org"):
            assert api.post("/environments", json={"project_id": 1, "name": url[-5:], "kind": "DEV",
                                                    "base_url": url, "version": "1"}).status_code == 422
        env = api.post("/environments", json={"project_id": 1, "name": "Inactive", "kind": "DEV",
                                               "base_url": "https://api.example.org", "version": "1", "active": False}).json()
        assert api.post("/test-runs", json={"project_id": 1, "name": "bad", "suite_id": 1,
                                            "environment_id": env["id"]}).status_code == 409
        api.post("/projects", json={"name": "Other"})
        assert api.get("/environments?project_id=2").status_code == 200
        assert api.put(f"/environments/{env['id']}", json={"project_id": 2, "name": "Inactive", "kind": "DEV",
                                                           "base_url": "https://api.example.org", "version": "1"}).status_code == 409
