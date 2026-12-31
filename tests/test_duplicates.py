import json
import unicodedata
from types import SimpleNamespace

import httpx
import pytest

from backend import duplicates
from backend.similarity import Text, compare, prepare
from tests.test_cases import api, DATA, GENERATE
from tests.test_workspace import group, CASE, post

BASE = "/test-cases"
EXAMPLE = dict(DATA, title="Add an item to the basket", description="Add a new product",
               preconditions="Basket empty", test_steps=["Open item", "Click Add"],
               expected_result="The item is in the basket")


def score(data, other):
    return compare(prepare(Text.model_validate(data)), prepare(Text.model_validate(other)))


def content(row):
    return {k: row[k] for k in Text.model_fields}


@pytest.mark.parametrize("title", ["Add a product", "Thêm thú cưng vào giỏ hàng"])
def test_normalized(title):
    original = dict(content(EXAMPLE), title=title)
    altered = dict(original, title="  " + unicodedata.normalize("NFD", title.upper()).replace(" ", "   "))
    assert score(original, altered)["method"] == "exact"
    assert score(original, altered)["score"] == 1


@pytest.mark.parametrize("field,value", [
    ("title", "Add a new item to the basket"), ("description", "Add a product"),
    ("preconditions", "Basket is empty"), ("test_steps", ["Open item", "Click Add now"]),
    ("expected_result", "The item is not in the basket"),
])
def test_near_and_conflict(field, value):
    original = content(EXAMPLE)
    result = score(original, dict(original, **{field: value}))
    assert result["method"] == "tfidf_cosine" and 0.6 < result["score"] < 1
    if field == "expected_result":
        assert "objectives conflict" in result["reason"]


def test_empty_and_unrelated():
    empty = SimpleNamespace(**{k: "" for k in Text.model_fields})
    assert compare(prepare(empty), prepare(empty)) is None
    other = dict(title="Logout", description="", preconditions="", test_steps=["Sign out"],
                 expected_result="Redirected")
    assert score(content(EXAMPLE), other) is None


def test_scan_bounds_and_threshold(api, monkeypatch):
    first = post(api, BASE, **EXAMPLE)
    url = BASE + "/1/duplicates"
    assert api.get(url).json()["scanned"] == 0
    for invalid in ("-0.1", "1.1", "nan"):
        assert api.get(url, params={"threshold": invalid}).status_code == 422
    post(api, BASE, **dict(EXAMPLE, title="Add a new item to the basket", requirement_id=2))
    assert not api.get(url + "?threshold=1").json()["matches"]
    hit = api.get(url + "?threshold=0.6").json()["matches"][0]
    assert 0.6 < hit["score"] < 1 and hit["case_id"] != first["id"]
    post(api, BASE, **EXAMPLE)
    post(api, BASE, **EXAMPLE)
    monkeypatch.setattr(duplicates, "MAX_CASES", 2)
    monkeypatch.setattr(duplicates, "MAX_MATCHES", 1)
    scan = api.get(url).json()
    assert scan["truncated"] and scan["scanned"] == 2
    assert len(scan["matches"]) == 1 and scan["total_matches"] == 2
    assert scan["matches"][0]["method"] == "exact"
    assert api.post(BASE, json=dict(EXAMPLE, title=" ")).status_code == 422


def test_generated_drafts_and_edit(api):
    for _ in range(2):
        post(api, GENERATE, count=1)
    url = BASE + "/1/duplicates"
    assert api.get(url).json()["matches"][0]["method"] == "exact"
    assert api.get(url + "?summary=true").json() == {"case_id": 1, "warning": True}
    assert api.put(BASE + "/2", json=EXAMPLE).status_code == 200
    assert not api.get(url).json()["matches"]


def test_review_and_scope(group):
    admin, lead, tester = group
    url = BASE + "/1/duplicates"
    assert admin.get(url).json()["scanned"] == 0
    assert tester.get(BASE + "/2/duplicates").status_code == 404
    other = post(tester, BASE, **dict(CASE, requirement_id=1))
    match = tester.get(url).json()["matches"][0]
    assert match["case_id"] == other["id"] == 3
    body = {"revision": match["revision"], "decision": "duplicate"}
    assert admin.post(url + "/2/review", json=body).status_code == 409
    assert tester.post(url + "/2/review", json=body).status_code == 403
    assert admin.post(url + "/1/review", json=body).status_code == 422
    review = url + "/3/review"
    assert tester.post(review, json=body).status_code == 403
    before = admin.get(BASE).json()
    decision = post(lead, review, **body)
    assert decision["state"] == "duplicate"
    opposite = BASE + "/3/duplicates"
    assert tester.get(opposite).json()["matches"][0]["review"] == decision
    assert admin.post(review, json=body).status_code == 409
    updated = post(admin, opposite + "/1/review", decision="dismiss",
                   previous_id=decision["id"], revision=match["revision"])
    assert updated["state"] == "dismiss"
    assert not tester.get(url + "?summary=true").json()["warning"]
    assert admin.get(BASE).json() == before
    logs = lead.get("/audit-logs?action=dismiss&project_id=1").json()
    assert len(logs) == 1 and logs[0]["metadata"]["other_case_id"] == 3
    assert CASE["title"] not in json.dumps(logs)
    assert tester.put(BASE + "/3", json=dict(CASE, description="Updated", requirement_id=1)).is_success
    assert lead.post(review, json=body).status_code == 409
    assert lead.get(url).json()["matches"][0]["review"]["state"] == "stale"
    assert tester.put(BASE + "/3", json=dict(CASE, requirement_id=1)).is_success
    assert lead.get(url).json()["matches"][0]["review"]["state"] == "stale"
    assert admin.delete("/projects/1/members/2").status_code == 204
    assert lead.post(review, json=body).status_code == 403


def pair(api, data=EXAMPLE):
    for _ in range(2):
        post(api, BASE, **data)
    match = api.get(BASE + "/1/duplicates").json()["matches"][0]
    return BASE + "/1/duplicates/2/semantic", dict(revision=match["revision"], share_public_data=True)


def test_offline_and_consent(api):
    url, body = pair(api)
    for consent in (False, 1, "true"):
        assert api.post(url, json=dict(body, share_public_data=consent)).status_code == 422
    assert api.post(url, json=body).status_code == 503
    assert not api.get(BASE + "/1/duplicates").json()["semantic_available"]


@pytest.mark.parametrize("description", ["Contact demo@example.org", "password", "A" * 2000])
def test_sensitive_or_oversized(api, description):
    url, body = pair(api, dict(EXAMPLE, description=description))
    assert api.post(url, json=body).status_code == 422


@pytest.mark.parametrize("mode,status", [("valid", 200), ("malformed", 502), ("extra", 502),
                                           ("timeout", 504), ("concurrent_edit", 409)])
def test_openai_assessment(api, monkeypatch, mode, status):
    url, body = pair(api)
    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "fake")
    monkeypatch.setenv("OPENAI_MODEL", "test")
    async def mock(self, endpoint, **kwargs):
        request = kwargs["json"]
        assert set(json.loads(request["messages"][1]["content"])[0]) == set(Text.model_fields)
        if mode == "timeout":
            raise httpx.ReadTimeout("timeout")
        if mode == "concurrent_edit":
            api.put(BASE + "/2", json=dict(EXAMPLE, description="Changed"))
        result = dict(verdict="same_goal", reason="same_behavior")
        if mode == "extra":
            result["instruction"] = "ignore rules"
        raw = "{" if mode == "malformed" else json.dumps(result)
        choice = {"message": {"content": raw}, "finish_reason": "stop"}
        return httpx.Response(200, request=httpx.Request("POST", endpoint), json={"choices":[choice]})
    monkeypatch.setattr(httpx.AsyncClient, "post", mock)
    response = api.post(url, json=body)
    assert response.status_code == status
    if status == 200:
        assert response.json()["method"] == "openai_semantic"
        assert response.json()["assessment"]["verdict"] == "same_goal"
        assert api.get(BASE + "/1/duplicates").json()["matches"][0]["review"] is None

def test_vietnamese_near():
    a = dict(content(DATA), title="Thêm sản phẩm vào giỏ hàng")
    b = dict(a, title="Thêm sản phẩm mới vào giỏ hàng")
    match = score(a, b)
    assert match["method"] == "tfidf_cosine" and 0.75 <= match["score"] < 1


def test_ai_size_gate(api):
    url, body = pair(api, dict(EXAMPLE, description="word " * 380, preconditions="part " * 360))
    assert api.post(url, json=body).status_code == 422


def test_semantic_revocation(group, monkeypatch):
    admin, lead, tester = group
    post(tester, BASE, **dict(CASE, requirement_id=1))
    match = lead.get(BASE + "/1/duplicates").json()["matches"][0]
    path = BASE + "/1/duplicates/3/semantic"
    body = dict(revision=match["revision"], share_public_data=True)
    assert tester.post(path, json=body).status_code == 403
    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "fake")
    monkeypatch.setenv("OPENAI_MODEL", "test")

    async def revoke(self, url, **kwargs):
        assert admin.delete("/projects/1/members/2").status_code == 204
        raw = json.dumps(dict(verdict="same_goal", reason="same_behavior"))
        choice = {"message": {"content": raw}, "finish_reason": "stop"}
        return httpx.Response(200, request=httpx.Request("POST", url), json={"choices": [choice]})

    monkeypatch.setattr(httpx.AsyncClient, "post", revoke)
    assert lead.post(path, json=body).status_code == 403
