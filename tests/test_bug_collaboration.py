import secrets

from tests.test_workspace import group


def test_bug_comments_project_scope_validation_and_csrf(group):
    admin, lead, tester = group
    assert tester.post("/bugs/1/comments", json={"content": "Observed after checkout"}).status_code == 201
    comments = lead.get("/bugs/1/comments").json()
    assert comments[0]["author_username"] == "tester"
    assert lead.get("/bugs/2/comments").status_code == 404
    assert tester.post("/bugs/1/comments", json={"content": " "}).status_code == 422
    assert tester.post("/bugs/1/comments", json={"content": "x" * 2001}).status_code == 422
    token = tester.headers.pop("X-CSRF-Token")
    assert tester.post("/bugs/1/comments", json={"content": "without csrf"}).status_code == 403
    tester.headers["X-CSRF-Token"] = token


def test_bug_assignment_lifecycle_and_membership(group):
    admin, lead, tester = group
    password = secrets.token_urlsafe(20)
    other = admin.post("/users", json={"username": "other-runner", "role": "TESTER", "password": password}).json()
    admin.post("/projects/2/members", json={"user_id": other["id"]})
    path = "/bugs/1/assignment"
    assert tester.patch(path, json={"user_id": 3}).status_code == 403
    assigned = lead.patch(path, json={"user_id": 3})
    assert assigned.status_code == 200
    assert assigned.json()["assigned_to_id"] == 3
    assert lead.patch(path, json={"user_id": other["id"]}).status_code == 409
    admin.post("/projects/1/members", json={"user_id": other["id"]})
    assert lead.patch(path, json={"user_id": other["id"]}).status_code == 200
    assert lead.patch(path, json={"user_id": 3}).status_code == 200
    assert lead.patch(path, json={"user_id": None}).status_code == 200
    assert lead.patch(path, json={"user_id": None}).status_code == 409
    assert lead.patch(path, json={"user_id": 3}).status_code == 200
    assert admin.delete("/projects/1/members/3").status_code == 204
    assert tester.get("/bugs/1").status_code == 403
    logs = admin.get("/audit-logs?resource_type=bug").json()
    assert {row["action"] for row in logs} >= {"assign", "reassign", "unassign"}
