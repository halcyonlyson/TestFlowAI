import asyncio
import json

import httpx
import pytest
from tests.support import admin_client
from sqlalchemy import text

from backend.main import create_app

CASES = "/test-cases"
ITEM = CASES + "/1"
GENERATE = "/requirements/1/generate-test-cases"
CONTENT = {
    "title": "Kiểm tra dữ liệu",
    "description": "Demo",
    "preconditions": "",
    "test_steps": ["Mở", "Nhập"],
    "expected_result": "Thành công",
    "priority": "HIGH",
    "test_type": "Functional",
}
DATA = dict(CONTENT, requirement_id=1)


@pytest.fixture
def api(tmp_path, monkeypatch):
    for name in ("AI_PROVIDER", "AI_TIMEOUT_SECONDS", "OPENAI_MODEL", "OPENAI_API_KEY"):
        monkeypatch.delenv(name, raising=False)

    async def offline(*args, **kwargs):
        pytest.fail("Unexpected external request")

    monkeypatch.setattr(httpx.AsyncClient, "post", offline)
    with admin_client(create_app(tmp_path / "cases.sqlite3")) as client:
        client.post("/projects", json={"name": "An’s Pet"})
        for title in ["Demo A", "Demo B"]:
            client.post("/requirements", json={"project_id": 1, "title": title})
        yield client


def test_manual_crud(api):
    response = api.post(CASES, json=DATA)
    assert response.status_code == 201
    assert response.json() == dict(DATA, id=1, source="MANUAL", review_status="DRAFT",
                                   reviewed_by_id=None, reviewed_by=None)
    assert api.get(ITEM).json() == response.json()
    assert api.delete("/requirements/1").status_code == 409
    assert api.put(ITEM, json=dict(DATA, requirement_id=99)).status_code == 404
    edited = dict(DATA, title="Edited", requirement_id=2)
    assert api.put(ITEM, json=edited).json()["title"] == "Edited"
    assert api.get(CASES + "?requirement_id=1").json() == []
    assert api.get(CASES + "?requirement_id=2").json()[0]["requirement_id"] == 2
    assert api.delete(ITEM).status_code == 204
    assert api.delete("/requirements/2").status_code == 204


def test_missing(api):
    for response in [
        api.get(ITEM), api.delete(ITEM), api.put(ITEM, json=DATA),
        api.post(ITEM + "/approve"), api.post(ITEM + "/reject"),
        api.post(CASES, json=dict(DATA, requirement_id=99)),
        api.get(CASES + "?requirement_id=99"),
        api.post("/requirements/99/generate-test-cases", json={}),
    ]:
        assert response.status_code == 404


@pytest.mark.parametrize("invalid", [
    {"review_status": "APPROVED"}, {"source": "AI"}, {"title": " "},
    {"test_steps": []}, {"test_steps": [" "]}, {"test_steps": ["a"] * 21},
    {"priority": "urgent"}, {"test_type": ""}, {"expected_result": " "},
    {"requirement_id": True}, {"preconditions": "x" * 2001},
])
def test_validation(api, invalid):
    assert api.post(CASES, json={**DATA, **invalid}).status_code == 422
    assert api.put(ITEM, json={**DATA, **invalid}).status_code == 422
    assert api.get(CASES).json() == []


def test_review(api):
    api.post(CASES, json=DATA)
    assert api.post(ITEM + "/reject").json()["review_status"] == "REJECTED"
    assert api.post(ITEM + "/approve").status_code == 409
    edited = dict(DATA, priority="LOW")
    assert api.put(ITEM, json=edited).json()["review_status"] == "DRAFT"
    assert api.post(ITEM + "/approve").json()["review_status"] == "APPROVED"
    assert api.put(ITEM, json=edited).json()["review_status"] == "APPROVED"
    assert api.post(ITEM + "/reject").status_code == 409
    assert api.put(ITEM, json=dict(edited, test_steps=["New"])).json()["review_status"] == "DRAFT"


def test_mock(api):
    response = api.post(GENERATE, json={"count": 5})
    assert response.status_code == 201
    rows = response.json()
    assert len(rows) == 5
    assert api.get(CASES).json() == rows
    assert all(r["source"] == "AI" and r["review_status"] == "DRAFT"
               and r["requirement_id"] == 1 and "Demo A" in r["title"] for r in rows)
    assert api.post(ITEM + "/approve").status_code == 200
    edited = api.put(ITEM, json=DATA).json()
    assert edited["source"] == "AI" and edited["review_status"] == "DRAFT"


def test_limits(api):
    for count in [0, 6, True, "2"]:
        assert api.post(GENERATE, json={"count": count}).status_code == 422
    api.put("/requirements/1", json={"title": "A", "project_id": 1, "description": "x"*6000})
    assert api.post(GENERATE, json={}).status_code == 422


def test_config(api, monkeypatch):
    for name, value in [("AI_PROVIDER", "unknown"), ("AI_PROVIDER", "openai"),
                        ("OPENAI_MODEL", "test"), ("AI_TIMEOUT_SECONDS", "nan")]:
        monkeypatch.setenv(name, value)
        assert api.post(GENERATE, json={}).status_code == 503
    assert api.get(CASES).json() == []


@pytest.mark.parametrize("mode,status", [
    ("valid", 201), ("malformed", 502), ("partial", 502), ("approval", 502),
    ("missing", 502), ("count", 502), ("truncated", 502), ("http", 502),
    ("network", 502), ("timeout", 504),
])
def test_openai(api, monkeypatch, mode, status):
    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")
    monkeypatch.setenv("OPENAI_API_KEY", "fake")
    if mode == "timeout":
        monkeypatch.setenv("AI_TIMEOUT_SECONDS", "0.1")

    async def post(self, url, **kwargs):
        assert kwargs["json"]["model"] == "test-model"
        assert kwargs["headers"]["Authorization"] == "Bearer fake"
        if mode == "timeout":
            await asyncio.sleep(1)
        if mode == "network":
            raise httpx.ConnectError("offline")
        cases = [CONTENT, CONTENT]
        if mode == "partial":
            cases[1] = dict(CONTENT, test_steps=[])
        if mode == "approval":
            cases[1] = dict(CONTENT, review_status="APPROVED")
        if mode == "count":
            cases.pop()
        content = "{" if mode == "malformed" else json.dumps({"cases": cases})
        choice = {"message": {"content": content},
                  "finish_reason": "length" if mode == "truncated" else "stop"}
        return httpx.Response(429 if mode == "http" else 200,
                              request=httpx.Request("POST", url),
                              json={} if mode == "missing" else {"choices": [choice]})

    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    response = api.post(GENERATE, json={"count": 2})
    assert response.status_code == status
    rows = api.get(CASES).json()
    if status == 201:
        assert len(rows) == 2
        assert all(row["review_status"] == "DRAFT" for row in rows)
    else:
        assert rows == []
        assert "fake" not in response.text


def test_database_rollback(api):
    with api.app.state.engine.begin() as conn:
        conn.execute(text("""
            CREATE TRIGGER fail_second BEFORE INSERT ON test_cases
            WHEN (SELECT count(*) FROM test_cases) = 1
            BEGIN SELECT RAISE(ABORT, 'forced failure'); END
        """))
    assert api.post(GENERATE, json={"count": 2}).status_code == 409
    assert api.get(CASES).json() == []
