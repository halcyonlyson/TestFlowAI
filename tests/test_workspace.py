import json
import secrets

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.main import create_app
from backend.models import AuditLog
from tests.support import admin_client, login

CASE = dict(title="Basket", description="internal sample", preconditions="",
            test_steps=["Open"], expected_result="Visible", priority="HIGH", test_type="UI")
RUN = dict(result="FAIL", actual_result="Hidden")
BUG = dict(title="Missing basket", description="Private content", steps_to_reproduce=["Open"],
           expected_result="Visible", actual_result="Hidden", severity="HIGH", priority="MEDIUM")


def post(client, path, **body):
    response = client.post(path, json=body)
    assert response.is_success, (path, response.status_code, response.text)
    return response.json()


@pytest.fixture
def group(tmp_path, monkeypatch, request):
    target = request.getfixturevalue("pg").url if getattr(request, "param", None) else tmp_path / "team.sqlite3"
    monkeypatch.setenv("AI_PROVIDER", "mock")
    with admin_client(create_app(target)) as admin:
        for i in (1, 2):
            post(admin, "/projects", name=f"Project {i}")
            post(admin, "/requirements", project_id=i, title=f"Requirement {i}")
            post(admin, "/test-cases", requirement_id=i, **CASE)
            post(admin, f"/test-cases/{i}/approve")
            post(admin, "/executions", test_case_id=i, **RUN)
            post(admin, "/bugs", execution_id=i, **BUG)
        clients = []
        for role in ("QA_LEAD", "TESTER"):
            password = secrets.token_urlsafe(24)
            account = post(admin, "/users", username=role, role=role, password=password)
            post(admin, "/projects/1/members", user_id=account["id"])
            client = TestClient(admin.app)
            assert login(client, role, password).status_code == 200
            clients.append(client)
        yield admin, *clients
        for client in clients:
            client.close()


def test_scoped_reads_and_exports(group):
    admin, lead, tester = group
    for api in (lead, tester):
        for path in ("projects", "requirements", "test-cases", "executions", "bugs"):
            assert [r["id"] for r in api.get("/"+path).json()] == [1]
            assert api.get(f"/{path}/1").status_code == 200
            assert api.get(f"/{path}/2").status_code == 404
        for path in ("requirements?project_id=2", "test-cases?requirement_id=2",
                     "executions?test_case_id=2", "bugs?execution_id=2"):
            assert api.get("/"+path).status_code == 404
        for path in ("dashboard", "traceability", "results.csv", "traceability.csv"):
            assert api.get("/projects/2/"+path).status_code == 404
            response = api.get("/projects/1/"+path)
            assert response.status_code == 200 and "Requirement 2" not in response.text
    assert len(admin.get("/projects").json()) == 2


def test_deny_cross_project_writes(group):
    admin, lead, tester = group
    for response in [
        lead.put("/projects/2", json={"name": "Other"}),
        lead.post("/requirements", json={"project_id": 2, "title": "New"}),
        lead.put("/requirements/2", json={"project_id": 1, "title": "Other"}),
        lead.delete("/requirements/2"), lead.post("/test-cases/2/reject"),
        tester.post("/test-cases", json=dict(CASE, requirement_id=2)),
        tester.put("/test-cases/1", json=dict(CASE, requirement_id=2)),
        tester.put("/test-cases/2", json=dict(CASE, requirement_id=1)),
        tester.post("/requirements/2/generate-test-cases", json={}),
        tester.post("/executions", json=dict(RUN, test_case_id=2)),
        tester.post("/bugs", json=dict(BUG, execution_id=2)),
        tester.put("/bugs/1", json=dict(BUG, execution_id=2)),
        tester.patch("/bugs/2/status", json={"status": "IN_PROGRESS"}),
        lead.delete("/bugs/2"),
    ]:
        assert response.status_code == 404, response.text
    assert admin.get("/bugs/2").json()["status"] == "OPEN"
    assert len(admin.get("/test-cases").json()) == 2


def test_multi_project_no_reparent_and_revoke(group):
    admin, lead, tester = group
    post(admin, "/projects/2/members", user_id=2)
    assert len(lead.get("/projects").json()) == 2
    assert lead.get("/projects/2/dashboard").status_code == 200
    for path, body in [("requirements", {"project_id": 2, "title": "moved"}),
                       ("test-cases", dict(CASE, requirement_id=2)),
                       ("bugs", dict(BUG, execution_id=2))]:
        assert lead.put(f"/{path}/1", json=body).status_code == 409
    assert admin.delete("/projects/1/members/2").status_code == 204
    assert lead.get("/projects/1").status_code == 404
    assert lead.get("/test-cases/1").status_code == 404
    assert lead.get("/audit-logs?project_id=1").status_code == 404
    assert all(r["project_id"] == 2 for r in lead.get("/audit-logs").json())
    assert lead.get("/projects/2").status_code == 200
    assert admin.delete("/projects/2/members/2").status_code == 204
    assert lead.get("/auth/me").status_code == 200
    assert lead.get("/projects").status_code == 403
    assert tester.get("/projects/1").status_code == 200


def test_roles_and_membership_constraints(group):
    admin, lead, tester = group
    path = "/projects/1/members"
    assert admin.post(path, json={"user_id": 2}).status_code == 409
    assert admin.post(path, json={"user_id": 1}).status_code == 409
    assert admin.post(path, json={"user_id": 99}).status_code == 404
    assert admin.post(path, json={"user_id": 2, "role": "ADMIN"}).status_code == 422
    assert admin.delete("/projects/2/members/2").status_code == 404
    assert len(admin.get(path).json()) == 2
    for client in (lead, tester):
        assert client.get("/users").status_code == 403
        assert client.patch("/users/2", json={"role": "ADMIN"}).status_code == 403
        assert client.get(path).status_code == 403
        assert client.post(path, json={"user_id": 2}).status_code == 403
        assert client.delete(path+"/3").status_code == 403
        assert client.post("/projects", json={"name": "Other"}).status_code == 403
        assert client.delete("/projects/1").status_code == 403
    assert tester.put("/projects/1", json={"name": "Other"}).status_code == 403
    assert lead.put("/projects/1", json={"name": "Renamed"}).status_code == 200
    assert tester.get("/audit-logs").status_code == 403
    assert tester.delete("/bugs/1").status_code == 403
    assert tester.delete("/test-cases/1").status_code == 403
    req = {"project_id": 1, "title": "New"}
    assert tester.post("/requirements", json=req).status_code == 403
    assert tester.put("/requirements/1", json=req).status_code == 403
    assert tester.delete("/requirements/1").status_code == 403
    new = post(lead, "/requirements", **req)
    assert lead.delete("/requirements/"+str(new["id"])).status_code == 204


def test_review_execution_and_bug_roles(group):
    admin, lead, tester = group
    generated = post(tester, "/requirements/1/generate-test-cases", count=2)
    assert len(generated) == 2
    data = dict(CASE, requirement_id=1)
    case = post(tester, "/test-cases", **data)
    path = "/test-cases/"+str(case["id"])
    for action in ("approve", "reject"):
        assert tester.post(path+"/"+action).status_code == 403
    assert tester.put(path, json=dict(data, reviewed_by_id=2)).status_code == 422
    assert post(lead, path+"/approve")["reviewed_by"] == "qa_lead"
    run = post(tester, "/executions", test_case_id=case["id"], **RUN)
    assert run["executed_by"] == "tester" and run["snapshot"]["reviewed_by_id"] == 2
    changed = tester.put(path, json=dict(data, title="Changed")).json()
    assert changed["review_status"] == "DRAFT" and changed["reviewed_by"] is None
    assert post(lead, path+"/reject")["reviewed_by_id"] == 2
    bug = post(tester, "/bugs", execution_id=run["id"], **BUG)
    bug_path = "/bugs/"+str(bug["id"])
    assert tester.put(bug_path, json=dict(BUG, execution_id=run["id"], title="Edited")).is_success
    for status in ("IN_PROGRESS", "RESOLVED"):
        assert tester.patch(bug_path+"/status", json={"status": status}).status_code == 200
    assert tester.patch(bug_path+"/status", json={"status": "CLOSED"}).status_code == 403
    assert lead.patch(bug_path+"/status", json={"status": "CLOSED"}).status_code == 200
    assert lead.delete(bug_path).status_code == 204
    assert admin.delete("/projects/1/members/2").is_success
    assert admin.patch("/users/3", json={"is_active": False}).is_success
    assert tester.get("/auth/me").status_code == 401
    assert admin.get("/executions/"+str(run["id"])).json() == run
    events = admin.get("/audit-logs?project_id=1").json()
    assert {r["action"] for r in events} >= {"generate", "approve", "reject", "delete", "update"}
    assert any(r["resource_type"] == "execution" and r["actor_id"] == 3 for r in events)


def test_audit_scope_redaction_and_immutability(group):
    admin, lead, tester = group
    sentinel = secrets.token_urlsafe(21)
    admin.patch("/users/3", json={"password": sentinel})
    post(lead, "/requirements", project_id=1, title=sentinel, description=sentinel)
    logs = admin.get("/audit-logs")
    for sensitive in [sentinel, admin.headers["X-CSRF-Token"], admin.cookies[admin.app.state.cookie],
                      "password", "token", "$argon2", "Private content", "internal sample"]:
        assert sensitive not in logs.text
    assert {r["resource_type"] for r in logs.json()} == {
        "user", "membership", "project", "requirement", "test_case", "execution", "bug"}
    scoped = lead.get("/audit-logs").json()
    assert scoped and all(r["project_id"] == 1 and r["resource_type"] not in
                          ("user", "membership") for r in scoped)
    assert lead.get("/audit-logs?resource_type=user").json() == []
    filtered = admin.get("/audit-logs?project_id=1&actor_id=2&resource_type=requirement&action=create")
    assert len(filtered.json()) == 1
    assert admin.delete("/audit-logs/1").status_code == 404
    assert admin.patch("/audit-logs", json={}).status_code == 405
    with Session(admin.app.state.engine) as db:
        event = db.get(AuditLog, 1)
        event.action = "changed"
        with pytest.raises(ValueError):
            db.commit()
        db.rollback()
        db.delete(db.get(AuditLog, 1))
        with pytest.raises(ValueError):
            db.commit()


def test_audit_failure_rolls_back(group):
    admin, lead, tester = group
    with admin.app.state.engine.begin() as conn:
        if conn.dialect.name == "postgresql":
            conn.exec_driver_sql("ALTER TABLE audit_logs ADD CHECK (false) NOT VALID")
        else:
            conn.execute(text("""CREATE TRIGGER reject_audit BEFORE INSERT ON audit_logs
            BEGIN SELECT RAISE(ABORT, 'forced failure'); END"""))
    assert tester.post("/requirements/1/generate-test-cases", json={"count": 3}).status_code == 409
    assert len(admin.get("/test-cases").json()) == 2
    assert admin.delete("/projects/1/members/3").status_code == 409
    assert tester.get("/projects/1").status_code == 200
    assert admin.patch("/users/3", json={"is_active": False}).status_code == 500
    assert tester.get("/auth/me").status_code == 200


def test_project_deletion_cannot_reassign_audit(group):
    admin, lead, tester = group
    old = post(admin, "/projects", name="Old")["id"]
    post(admin, f"/projects/{old}/members", user_id=3)
    assert admin.delete(f"/projects/{old}").status_code == 204
    new = post(admin, "/projects", name="New")["id"]
    assert new != old
    post(admin, f"/projects/{new}/members", user_id=2)
    assert not any(r["project_id"] == old for r in lead.get("/audit-logs").json())
    assert admin.get(f"/audit-logs?project_id={old}&action=delete").json()


def test_revocation_during_ai_generation(group, monkeypatch):
    admin, lead, tester = group

    async def revoke(*args):
        assert admin.delete("/projects/1/members/3").is_success
        return []

    monkeypatch.setattr("backend.case_service.generate_cases", revoke)
    assert tester.post("/requirements/1/generate-test-cases", json={}).status_code == 403
    assert len(admin.get("/test-cases").json()) == 2
