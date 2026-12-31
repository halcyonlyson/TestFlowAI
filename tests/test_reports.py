import csv
import io

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.reports import safe_cell

BASE = "/projects/1/"
CASE = dict(title="Lưu", description="", preconditions="", test_steps=["Lưu"],
            expected_result="Thành công", priority="HIGH", test_type="Functional")
BUG = dict(title="@bug", description="Demo", steps_to_reproduce=["Lưu"],
           expected_result="OK", actual_result="Error", severity="HIGH", priority="HIGH")


def post(api, path, **data):
    response = api.post("/" + path, json=data)
    assert response.is_success, response.text
    return response.json()["id"]


@pytest.fixture
def api(tmp_path):
    with TestClient(create_app(tmp_path / "reports.sqlite3")) as client:
        post(client, "projects", name="One")
        post(client, "projects", name="Two")
        yield client


def case(api, req, status="approve"):
    key = post(api, "test-cases", requirement_id=req, **CASE)
    if status:
        post(api, f"test-cases/{key}/{status}")
    return key


def run(api, key, result):
    return post(api, "executions", test_case_id=key, result=result,
                actual_result='Tiếng Việt, "ok"\nx', notes="=1+1")


def stats(api):
    return api.get(BASE + "dashboard").json()


def report(api, name):
    response = api.get(BASE + name + ".csv")
    assert response.content.startswith(b"\xef\xbb\xbf")
    assert "attachment" in response.headers["content-disposition"]
    return list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"))))


def test_empty(api):
    data = stats(api)
    for field in ["requirement_coverage", "execution_coverage", "pass_rate", "blocked_rate"]:
        assert data[field] is None
    assert api.get(BASE + "traceability").json() == []
    assert not report(api, "results") and not report(api, "traceability")
    for path in ["dashboard", "traceability", "results.csv", "traceability.csv"]:
        assert api.get("/projects/99/" + path).status_code == 404


def test_metrics_and_scope(api):
    for title in ["Covered", "Draft only", "Missing"]:
        post(api, "requirements", project_id=1, title=title)
    other = post(api, "requirements", project_id=2, title="Private")
    post(api, "bugs", execution_id=run(api, case(api, other), "FAIL"), **BUG)
    case(api, 2, None)
    case(api, 2, "reject")
    one = case(api, 1)
    assert stats(api)["execution_coverage"] == 0
    run(api, one, "BLOCKED")
    assert stats(api)["pass_rate"] is None
    failure = run(api, one, "FAIL")
    for index, path in enumerate([[], ["IN_PROGRESS"], ["IN_PROGRESS", "RESOLVED"],
                                  ["IN_PROGRESS", "RESOLVED", "CLOSED"],
                                  ["IN_PROGRESS", "RESOLVED", "REOPENED"]]):
        bug = post(api, "bugs", execution_id=failure,
                   **dict(BUG, severity="LOW" if index == 0 else "HIGH"))
        for status in path:
            assert api.patch(f"/bugs/{bug}/status", json={"status": status}).is_success
    run(api, one, "PASS")
    run(api, case(api, 1), "FAIL")
    run(api, case(api, 1), "BLOCKED")
    case(api, 1)
    data = stats(api)
    assert data["requirements"] == 3 and data["covered_requirements"] == 1
    assert data["test_cases"] == {"APPROVED": 4, "REJECTED": 1, "DRAFT": 1}
    assert data["results"] == {"PASS": 1, "FAIL": 1, "BLOCKED": 1}
    assert data["requirement_coverage"] == data["blocked_rate"] == 33.33
    assert data["execution_coverage"] == 75 and data["pass_rate"] == 50
    assert data["open_bugs"] == 3 and set(data["bugs_by_status"].values()) == {1}
    assert data["bugs_by_severity"] == {"LOW": 1, "HIGH": 4, "MEDIUM": 0, "CRITICAL": 0}
    rows = api.get(BASE + "traceability").json()
    assert len(rows) == 7 and rows[-1]["case_id"] is None
    assert not any(row["covered"] for row in rows[-3:])
    assert rows[0]["current"]["result"] == "PASS"
    assert len(rows[0]["history"][0]["bugs"]) == 5
    results = report(api, "results")
    assert len(results) == 5 and sum(r["Scope"] == "Current" for r in results) == 3
    matrix = report(api, "traceability")
    assert len(matrix) == 13 and matrix[-1]["Requirement"] == "Missing"
    assert "Private" not in str(matrix)
    assert sum(row["Bug"] == "'@bug" for row in matrix) == 5


def test_snapshot_and_csv(api):
    req = post(api, "requirements", project_id=1, title="+SUM(1,2)")
    key = case(api, req)
    run(api, key, "PASS")
    assert api.put("/test-cases/1", json=dict(CASE, requirement_id=req, test_steps=["New"])).is_success
    assert stats(api)["requirement_coverage"] == 0
    post(api, "test-cases/1/approve")
    assert stats(api)["execution_coverage"] == 0
    assert stats(api)["pass_rate"] is None
    row = api.get(BASE + "traceability").json()[0]
    assert row["current"] is None and not row["history"][0]["matches_content"]
    result = report(api, "results")[0]
    assert result["Scope"] == "Outdated" and result["Notes"] == "'=1+1"
    assert result["Actual result"] == 'Tiếng Việt, "ok"\nx'
    assert report(api, "traceability")[0]["Requirement"] == "'+SUM(1,2)"
    run(api, key, "FAIL")
    assert stats(api)["pass_rate"] == 0


@pytest.mark.parametrize("value", ["=1", "+1", "-1", "@x", " \t=1", "\rfoo", "\nfoo", "\ufeff@x"])
def test_formula(value):
    assert safe_cell(value) == "'" + value
