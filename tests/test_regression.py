import json
from types import SimpleNamespace

import httpx
import pytest
from sqlalchemy import text

from backend.impact import changes, overlap, proposal
from tests.test_cases import api
from tests.test_workspace import CASE, group, post

REQ = "/requirements/1"
HISTORY = REQ + "/revisions"
PROJECT = "/projects/1/"
PLAN = PROJECT + "regression-plan"
REVIEW = REQ + "/regression/1/review"
RUN = dict(test_case_id=1, result="PASS", actual_result="Observed")


def change(client, title, description=""):
    return client.put(REQ, json=dict(project_id=1, title=title, description=description))


def proposals(client):
    response = client.get(PLAN)
    assert response.status_code == 200
    return response.json()


def decide(client, item, decision="CONFIRMED"):
    url = f"/requirements/{item['requirement_id']}/regression/{item['case_id']}/review"
    return client.post(url, json=dict(proposal_id=item["id"], decision=decision))


def approved(api, req=1, **updates):
    case = post(api, "/test-cases", requirement_id=req, **(CASE | updates))
    return post(api, f"/test-cases/{case['id']}/approve")


def test_history_and_noop(api):
    original = api.get(HISTORY).json()
    assert len(original) == 1 and original[0]["before"] is None
    assert change(api, "  Demo A  ").is_success
    assert api.get(HISTORY).json() == original
    assert change(api, "Demo A", "New condition").is_success
    assert change(api, "Next", "New condition").is_success
    history = api.get(HISTORY).json()
    assert [v["number"] for v in history] == [3, 2, 1]
    assert history[1]["before"] == original[0]["after"]
    assert history[0]["before"] == history[1]["after"]
    assert history[0]["after"]["title"] == "Next"
    assert all(row["timestamp"] and row["actor_id"] == 1 for row in history)
    assert len(api.get("/audit-logs?resource_type=requirement&action=update").json()) == 2


def test_successive_direct_changes(api):
    case = approved(api)
    first = post(api, "/executions", **RUN)
    assert first["requirement_revision"] == 1
    assert change(api, "Totally unrelated wording").is_success
    item, = proposals(api)
    assert item["kind"] == "DIRECT" and item["risk"] == "HIGH"
    assert item["regression_status"] == "NEEDS_REVIEW"
    assert api.get("/test-cases/1").json() == case
    assert api.get("/executions/1").json() == first
    assert api.get(PROJECT+"dashboard").json()["results"]["PASS"] == 0
    assert decide(api, item).is_success
    assert decide(api, item, "EXCLUDED").status_code == 409
    assert proposals(api)[0]["regression_status"] == "RETEST"
    assert len(api.get("/executions").json()) == 1
    post(api, "/executions", **(RUN | {"result":"BLOCKED"}))
    assert proposals(api)[0]["regression_status"] == "RETEST"
    second = post(api, "/executions", **RUN)
    assert second["requirement_revision"] == 2
    assert proposals(api)[0]["regression_status"] == "COMPLETED"
    assert change(api, "Demo A").is_success
    assert decide(api, item).status_code == 409
    new, = proposals(api)
    assert new["revision"] == 3 and new["id"] != item["id"]
    assert decide(api, new, "EXCLUDED").is_success
    row = api.get(PROJECT+"traceability").json()[0]
    assert row["revision"] == 3 and row["current"] is None
    assert all(run["stale"] for run in row["history"])
    assert not row["regression_pending"]
    dashboard = api.get(PROJECT+"dashboard").json()
    assert dashboard["stale_results"] == 3 and dashboard["regression_pending"] == 0
    assert dashboard["execution_coverage"] == 0
    assert api.get("/executions/1").json() == first
    assert "Stale" in api.get(PROJECT+"results.csv").text


@pytest.mark.parametrize("decision", ["EXCLUDED", "CONFIRMED"])
def test_potential_and_unrelated(api, decision):
    approved(api, 2)
    approved(api, 2, title="Logout", description="Session", test_steps=["Exit"], expected_result="Signed out")
    first = post(api, "/executions", **RUN)
    assert change(api, "Basket").is_success
    item, = proposals(api)
    assert item["case_id"] == 1 and item["kind"] == "POTENTIAL"
    assert item["score"] == 1 and item["risk"] == "HIGH"
    assert api.get(PROJECT+"dashboard").json()["results"]["PASS"] == 1
    assert decide(api, item, decision).is_success
    dash = api.get(PROJECT+"dashboard").json()
    assert dash["stale_results"] == dash["regression_pending"] == int(decision == "CONFIRMED")
    assert api.get("/executions/1").json() == first
    if decision == "CONFIRMED":
        post(api, "/executions", **RUN)
        assert proposals(api)[0]["regression_status"] == "COMPLETED"


@pytest.mark.parametrize("priority,score,expected", [
    ("HIGH", .91, "HIGH"), ("LOW", .91, "MEDIUM"), ("HIGH", .41, "MEDIUM"), ("MEDIUM", .2, "LOW")
])
def test_risk(priority, score, expected):
    case = SimpleNamespace(id=1, regression_key="case", priority=priority)
    assert proposal(case, False, score)["risk"] == expected


def test_business_change_only():
    prior = dict(title="Stable title", description="Basket")
    parts = changes(prior, dict(prior, description="Delivery"))
    assert overlap(parts, SimpleNamespace(**CASE)) == 1
    assert not changes(prior, prior)


def test_project_scope_and_audit(group):
    admin, lead, tester = group
    assert change(tester, "Basket").status_code == 403
    assert change(lead, "Basket").is_success
    item, = proposals(tester)
    assert item["case_id"] == 1
    assert tester.get("/requirements/2/revisions").status_code == 404
    assert lead.get("/projects/2/regression-plan").status_code == 404
    assert decide(tester, item).status_code == 403
    assert decide(admin, dict(item, case_id=2)).status_code == 409
    assert decide(lead, item).is_success
    event, = lead.get("/audit-logs?action=regression_review").json()
    assert event["actor_id"] == 2 and event["project_id"] == 1
    assert event["metadata"]["decision"] == "CONFIRMED"
    assert admin.delete("/projects/1/members/2").is_success
    assert lead.get(HISTORY).status_code == 403
    assert lead.get(PLAN).status_code == 403


def test_old_plan_conflict(api):
    approved(api, priority="LOW")
    change(api, "First update")
    item, = proposals(api)
    assert item["risk"] == "MEDIUM"
    change(api, "Second update")
    assert decide(api, item).status_code == 409
    assert proposals(api)[0]["review_status"] == "PENDING"


def test_audit_failure_rolls_back(api):
    approved(api)
    change(api, "Change")
    item, = proposals(api)
    with api.app.state.engine.begin() as conn:
        conn.execute(text("""CREATE TRIGGER deny_regression BEFORE INSERT ON audit_logs
          BEGIN SELECT RAISE(ABORT, 'forced failure'); END"""))
    assert decide(api, item).status_code == 500
    assert proposals(api)[0]["review_status"] == "PENDING"
    assert change(api, "Another").status_code == 409
    assert len(api.get(HISTORY).json()) == 2


@pytest.mark.parametrize("mode,status", [("ok",200), ("bad",502), ("timeout",504), ("changed",409)])
def test_semantic_advisory_only(api, monkeypatch, mode, status):
    approved(api)
    change(api, "New business rule")
    item, = proposals(api)
    url = REQ + "/regression/1/semantic"
    body = {"proposal_id":item["id"], "share_public_data":True}
    assert api.post(url, json=body).status_code == 503
    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "fake")
    monkeypatch.setenv("OPENAI_MODEL", "test")
    async def mock(self, endpoint, **kwargs):
        payload = json.loads(kwargs["json"]["messages"][1]["content"])
        assert set(payload) == {"before", "after", "case"}
        if mode == "changed":
            change(api, "Later change")
        if mode == "timeout":
            raise httpx.ReadTimeout("timeout")
        raw = "{}" if mode == "bad" else json.dumps({"impact":"related", "reason":"changed_behavior"})
        return httpx.Response(200, request=httpx.Request("POST", endpoint),
                              json={"choices":[{"message":{"content":raw},"finish_reason":"stop"}]})
    monkeypatch.setattr(httpx.AsyncClient, "post", mock)
    assert api.post(url, json=dict(body, share_public_data=False)).status_code == 422
    assert api.post(url, json=body).status_code == status
    assert proposals(api)[0]["review_status"] == "PENDING"
    assert api.get("/executions").json() == []
