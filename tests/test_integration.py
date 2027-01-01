"""Cross-feature checks using disposable projects, accounts and database schemas."""
import asyncio

import httpx
from alembic import command
from alembic.config import Config

from backend import api_runner
from tests.test_workspace import group, post, BUG
from tests.test_api_runner import DATA, TARGET


def test_mock_draft_to_defect_and_retest(group):
    admin, lead, tester = group
    project = "/projects/1/"
    requirement = "/requirements/1"
    draft, = post(tester, requirement + "/generate-test-cases", count=1)
    case = f"/test-cases/{draft['id']}"
    run = {"test_case_id": draft["id"], "result": "FAIL", "actual_result": "=demo"}
    assert tester.post("/executions", json=run).status_code == 409
    post(lead, case + "/approve")
    failure = post(tester, "/executions", **run)
    bug = post(tester, "/bugs", execution_id=failure["id"], **BUG)
    for status in ("IN_PROGRESS", "RESOLVED", "CLOSED"):
        response = lead.patch(f"/bugs/{bug['id']}/status", json={"status": status})
        assert response.json()["status"] == status
    assert "'=demo" in lead.get(project + "results.csv").text
    assert lead.put(requirement, json={"project_id": 1, "title": "Revised"}).is_success
    plan = lead.get(project + "regression-plan").json()
    item = next(p for p in plan if p["case_id"] == draft["id"])
    decision = dict(proposal_id=item["id"], decision="CONFIRMED")
    post(lead, requirement + f"/regression/{draft['id']}/review", **decision)
    assert tester.get(project + "dashboard").json()["stale_results"] == 2
    post(tester, "/executions", **(run | {"result":"PASS", "actual_result":"Verified"}))
    rows = lead.get(project + "traceability").json()
    record = next(r for r in rows if r["case_id"] == draft["id"])
    assert record["current"]["result"] == "PASS" and not record["regression_pending"]
    assert record["history"][0]["stale"]
    assert record["history"][0]["bugs"][0]["status"] == "CLOSED"
    assert tester.get(f"/executions/{failure['id']}").json() == failure
    assert lead.get("/audit-logs?action=regression_review").json()[0]["actor_id"] == 2
    assert admin.delete("/projects/1/members/3").is_success
    assert tester.get(project + "traceability").status_code == 403


def test_new_endpoints_reject_other_project(group):
    admin, lead, tester = group
    req = "/requirements/2"
    case = "/test-cases/2/"
    config = post(admin, req + "/generate-test-cases", count=1)[0]
    other = str(config["id"])
    pair = {"revision": "0"*32 + ":" + "1"*32}
    review = {"proposal_id":"0"*32}
    checks = [
        ("GET", "/projects/2/api-targets", None),
        ("PUT", "/projects/2/api-targets", {"targets":[TARGET]}),
        ("GET", case+"api-config", None), ("PUT", case+"api-config", DATA),
        ("POST", case+"api-run", {"revision":"0"*32}),
        ("GET", case+"duplicates", None),
        ("POST", case+"duplicates/"+other+"/review", dict(pair, decision="dismiss")),
        ("POST", case+"duplicates/"+other+"/semantic", dict(pair, share_public_data=True)),
        ("GET", req+"/revisions", None), ("GET", "/projects/2/regression-plan", None),
        ("POST", req+"/regression/2/review", dict(review, decision="CONFIRMED")),
        ("POST", req+"/regression/2/semantic", dict(review, share_public_data=True)),
    ]
    for actor in (lead, tester):
        for method, path, body in checks:
            response = actor.request(method, path, json=body)
            assert response.status_code in {403, 404}, (method, path, response.status_code)
    assert admin.get("/projects/2/api-targets").json()["targets"] == []


def test_runner_rechecks_dns_and_redacts(group, monkeypatch):
    admin, lead, tester = group
    route = "/test-cases/1/api-"
    assert admin.put("/projects/1/api-targets", json={"targets":[TARGET]}).is_success
    saved = tester.put(route+"config", json=DATA).json()
    post(lead, "/test-cases/1/approve")
    records = iter(["93.184.216.34", "127.0.0.1"])
    calls = []

    async def lookup(self, host, port, **kwargs):
        assert host == "api.example.org." and port == 443
        return [(0, 0, 0, "", (next(records), port))]

    def reply(request):
        calls.append(request.url.host)
        return httpx.Response(200, json={"items":[{"ok":True}], "marker":"private_marker"})

    monkeypatch.setattr(asyncio.BaseEventLoop, "getaddrinfo", lookup)
    monkeypatch.setattr(api_runner.httpx, "AsyncHTTPTransport",
                        lambda **kw: httpx.MockTransport(reply))
    for result in ("PASS", "BLOCKED"):
        execution = post(tester, route+"run", revision=saved["revision"])
        assert execution["result"] == result
    assert calls == ["93.184.216.34"]
    for path in ("/executions", "/audit-logs", "/projects/1/results.csv", "/projects/1/traceability"):
        assert "private_marker" not in admin.get(path).text


def test_upgrade_populated_v13(pg):
    # The pg fixture creates a random schema exclusively for this test.
    cfg = Config("alembic.ini")
    with pg.begin() as conn:
        cfg.attributes["connection"] = conn
        assert conn.exec_driver_sql("SELECT current_schema()").scalar().startswith("tf_")
        command.downgrade(cfg, "v13")
        conn.exec_driver_sql("INSERT INTO projects VALUES (9, 'Demo', '')")
        conn.exec_driver_sql("INSERT INTO requirements VALUES (13, 9, 'Legacy', '')")
        conn.exec_driver_sql("""INSERT INTO test_cases
            (id, requirement_id, title, description, preconditions, test_steps, expected_result,
             priority, test_type, source, review_status, version)
            VALUES (21,13,'Case','','','["Read"]','Done','HIGH','UI','MANUAL','APPROVED',1)""")
        conn.exec_driver_sql("""INSERT INTO executions
            (id, test_case_id, result, actual_result, notes, executed_at, snapshot)
            VALUES (31,21,'PASS','Done','','2026-01-01T00:00:00+00:00','{"title":"Case"}')""")
        command.upgrade(cfg, "head")
        command.check(cfg)
        assert conn.exec_driver_sql("""SELECT requirement_revision, snapshot->>'title', api_result
            FROM executions WHERE id=31""").one() == (1, "Case", None)
        assert conn.exec_driver_sql("""SELECT length(content_revision),length(regression_key),
            api_config FROM test_cases WHERE id=21""").one() == (32,32,None)
        assert conn.exec_driver_sql("SELECT version_num FROM alembic_version").scalar() == "v21"
