import asyncio
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import httpx
import pytest
from pydantic import ValidationError

from backend import api_runner as runner, api_tests
from backend.api_runner import Config, Targets
from tests.test_workspace import group

TARGET = "api.example.org/items"
RULES = [{"kind": "status", "expected": 200}, {"kind": "response_ms", "expected": 5000},
         {"kind": "valid_json"}, {"kind": "field_equals", "field": "items.0.ok", "expected": True},
         {"kind": "contains", "expected": "items"}]
DATA = dict(target=TARGET, method="GET", assertions=RULES)
PATH = "/test-cases/1/api-"
ALLOW = "/projects/1/api-targets"


@pytest.fixture
def resolved(monkeypatch):
    async def resolve(host):
        assert host == "api.example.org"
        return "93.184.216.34"
    monkeypatch.setattr(runner, "resolve", resolve)


def invoke(handler, **kwargs):
    config = Config.model_validate(DATA | kwargs)
    return asyncio.run(runner.run(config, httpx.MockTransport(handler)))


@pytest.mark.parametrize("method", ["GET", "POST", "PATCH", "PUT", "DELETE"])
def test_pinned_request(resolved, method):
    def check(req):
        assert req.url.host == "93.184.216.34" and req.url.scheme == "https"
        assert req.headers["host"] == req.extensions["sni_hostname"] == "api.example.org"
        assert req.url.params["page"] == "1" and req.headers["x-test-id"] == "demo"
        assert req.method == method and req.content == (b"" if method == "GET" else b'{"n":3}')
        return httpx.Response(200, json={"items": [{"ok": True}]})
    result = invoke(check, method=method, query={"page": "1"}, headers={"X-Test-Id": "demo"},
                    body=None if method == "GET" else {"n": 3})
    assert all(a["passed"] for a in result["assertions"])


@pytest.mark.parametrize("host", ["localhost/x", "127.0.0.1/", "https://api.example.org/",
    "api.example.org:8000/x", "a@api.example.org/x", "api.example.org//evil.org",
    "api.example.org/../x", "api.example.org/%2f", "api.example.org/a?next=x", "[::1]/"])
def test_reject_target(host):
    with pytest.raises(ValidationError):
        Targets(targets=[host])


@pytest.mark.parametrize("ip", ["127.0.0.1", "10.0.0.1", "169.254.169.254", "100.64.0.1",
                                "::1", "fc00::1", "::ffff:127.0.0.1", "224.0.0.1"])
def test_mixed_dns_rejected(ip):
    with pytest.raises(ValueError):
        runner.public_ip([(0, 0, 0, "", (host, 443)) for host in ("93.184.216.34", ip)])


@pytest.mark.parametrize("override", [
    {"headers": {"Authorization": "hidden"}}, {"headers": {"Cookie": "x"}},
    {"headers": {"Host": "example.org"}}, {"query": {"api_key": "x"}},
    {"method": "POST", "body": {"nested": [{"password": "x"}]}},
    {"headers": {"Accept": "ok\nother"}}, {"query": {"x": "a " * 9000}},
    {"assertions": []}, {"assertions": [{"kind": "status", "expected": True}]},
    {"assertions": [{"kind": "field_equals", "field": "a"}]}, {"target": "http://localhost"},
])
def test_bad_config(override):
    with pytest.raises(ValidationError):
        Config.model_validate(DATA | override)


def test_redirect_size_and_errors(resolved):
    calls = []
    def redirect(request):
        calls.append(1)
        return httpx.Response(302, headers={"Location": "http://127.0.0.1/"})
    assert invoke(redirect)["error"] == "Redirect refused" and len(calls) == 1
    assert invoke(lambda _: httpx.Response(200, content=b"x" * 65537))["error"] == "Response too large"
    for exc, message in [(httpx.ReadTimeout, "Timeout"), (httpx.ConnectError, "Connection")]:
        def fail(_):
            raise exc("private detail")
        assert invoke(fail)["error"].startswith(message)
    result = invoke(lambda _: httpx.Response(500, text="invalid"))
    assert [a["passed"] for a in result["assertions"]] == [False, True, False, False, False]
    failed = runner.evaluate(Config(**DATA).assertions, 200, 5001, b'{"items":[{"ok":1}]}')
    assert not failed[1]["passed"] and not failed[3]["passed"]


def test_local_http(resolved):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"items":[{"ok":true}]}')
        def log_message(self, *_):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        class LocalOnly(httpx.AsyncHTTPTransport):
            async def handle_async_request(self, request):
                # Map just the configured fixture endpoint in this test transport.
                assert request.headers["host"] + request.url.path == TARGET
                assert request.url.host == "93.184.216.34" and request.method == "GET"
                request.url = httpx.URL(f"http://127.0.0.1:{server.server_port}/items")
                return await super().handle_async_request(request)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            result = asyncio.run(runner.run(Config(**DATA), LocalOnly(trust_env=False)))
            assert result["error"] is None and all(a["passed"] for a in result["assertions"])
        finally:
            server.shutdown()
            thread.join()


def test_execution_flow(group, monkeypatch, resolved):
    admin, lead, tester = group
    targets = {"targets": [TARGET]}
    assert tester.put(PATH+"config", json={"body": "x"*33000}).status_code == 413
    assert lead.put(ALLOW, json=targets).status_code == 403
    assert tester.put(PATH+"config", json=DATA).status_code == 403
    assert admin.put(ALLOW, json=targets).status_code == 200
    assert tester.get("/test-cases/2/api-config").status_code == 404
    assert tester.put("/test-cases/2/api-config", json=DATA).status_code == 404
    assert tester.post("/test-cases/2/api-run", json={"revision": "0"*32}).status_code == 404
    bad = tester.put(PATH+"config", json=dict(DATA, headers={"Cookie": "private_marker"}))
    assert bad.status_code == 422 and "private_marker" not in bad.text
    change = tester.put(PATH+"config", json=dict(DATA, method="PATCH", body={"name":"sample"}))
    assert change.status_code == 200
    run = {"revision": change.json()["revision"]}
    assert tester.post(PATH+"run", json=run).status_code == 409
    assert lead.post("/test-cases/1/approve").status_code == 200
    assert tester.post(PATH+"run", json=run).status_code == 409
    run["confirm_write"] = True
    assert admin.put(ALLOW, json={"targets":[]}).status_code == 200
    assert tester.post(PATH+"run", json=run).status_code == 403
    admin.put(ALLOW, json=targets)
    responses = iter([200, 500, None])
    def handler(req):
        status = next(responses)
        if not status:
            raise httpx.ConnectError("private_marker")
        return httpx.Response(status, json={"items":[{"ok":True}], "private_marker":1},
                              headers={"Set-Cookie":"private_marker"})
    monkeypatch.setattr(runner.httpx, "AsyncHTTPTransport", lambda **kw: httpx.MockTransport(handler))
    monkeypatch.setattr(api_tests, "RUN_LIMIT", 3)
    for expected in ("PASS", "FAIL", "BLOCKED"):
        response = tester.post(PATH+"run", json=run)
        assert response.status_code == 201
        row = response.json()
        assert row["result"] == expected and row["snapshot"]["review_status"] == "APPROVED"
        assert len(row["api_result"]["assertions"]) == 5
        assert "private_marker" not in response.text
        dash = tester.get("/projects/1/dashboard").json()
        assert dash["results"][expected] == 1
    assert tester.post(PATH+"run", json=run).status_code == 429
    history = tester.get("/executions?test_case_id=1").json()
    assert len(history) == 4 and history[-1]["api_result"] is None
    logs = admin.get("/audit-logs").text
    assert "automated" in logs and "private_marker" not in logs and TARGET not in logs
    assert "private_marker" not in tester.get("/projects/1/results.csv").text
    assert tester.put(PATH+"config", json=DATA).status_code == 200
    assert tester.get("/test-cases/1").json()["reviewed_by_id"] is None
    assert lead.post("/test-cases/1/approve").status_code == 200
    assert tester.post(PATH+"run", json=run).status_code == 409
    assert tester.get("/executions?test_case_id=1").json() == history
