import secrets
import time

import pytest
from argon2 import PasswordHasher
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import inspect, select, update
from sqlalchemy.orm import Session as Database

from backend import bootstrap
from backend.auth_schemas import NewUser
from backend.auth_service import create_user, fingerprint
from backend.database import Base, make_engine
from backend.main import create_app
from backend.models import Project, Requirement, Session, User
from tests.support import ORIGIN, admin_client, login


@pytest.fixture
def password():
    return secrets.token_urlsafe(24)


@pytest.fixture
def admin(tmp_path, password, request):
    target = request.getfixturevalue("pg").url if getattr(request, "param", None) else tmp_path / "auth.sqlite3"
    with admin_client(create_app(target), password) as client:
        yield client


def test_bootstrap(monkeypatch, tmp_path, password, capsys):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "init.sqlite3"))
    monkeypatch.setattr(bootstrap.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr("builtins.input", lambda prompt: "Owner")
    monkeypatch.setattr(bootstrap, "getpass", lambda prompt: password)
    bootstrap.main()
    with pytest.raises(SystemExit, match="empty user table"):
        bootstrap.main()
    assert password not in capsys.readouterr().out
    with TestClient(create_app()) as client:
        assert login(client, "owner", password).json()["user"]["role"] == "ADMIN"


def test_upgrade_existing_sqlite(tmp_path):
    path = tmp_path / "legacy.sqlite3"
    engine = make_engine(path)
    tables = {"projects", "requirements", "test_cases", "executions", "bugs"}
    Base.metadata.create_all(engine, tables=[Base.metadata.tables[t] for t in tables])
    with Database(engine) as db:
        db.add(Project(id=7, name="Existing", description="Before upgrade"))
        db.flush()
        db.add(Requirement(id=11, project_id=7, title="Original", description="Keep"))
        db.commit()
    engine.dispose()
    with admin_client(create_app(path)) as client:
        assert set(inspect(client.app.state.engine).get_table_names()) == tables | {
            "users", "sessions", "project_memberships", "audit_logs", "bug_evidence",
            "test_suites", "test_suite_cases", "test_runs", "test_run_cases", "bug_comments",
            "environments"}
        assert client.get("/projects/7").json()["name"] == "Existing"
        assert client.get("/requirements/11").json() == {
            "id": 11, "project_id": 7, "title": "Original", "description": "Keep"
        }


def test_session_survives_server_restart(tmp_path, password):
    path = tmp_path / "restart.sqlite3"
    with admin_client(create_app(path), password) as api:
        name = api.app.state.cookie
        raw = api.cookies[name]
    with TestClient(create_app(path)) as api:
        api.cookies.set(name, raw)
        assert api.get("/auth/me").json()["user"]["username"] == "admin"


def test_hashes_and_rotation(admin, password):
    name = admin.app.state.cookie
    raw = admin.cookies[name]
    with Database(admin.app.state.engine) as db:
        user = db.get(User, 1)
        assert user.password_hash.startswith("$argon2id$")
        assert PasswordHasher().verify(user.password_hash, password)
        assert user.password_hash != password
        assert db.scalar(select(Session.token_hash)) == fingerprint(raw)
        with pytest.raises(HTTPException):
            create_user(db, NewUser(username="root", password=password, role="ADMIN"), bootstrap=True)
    first = admin.get("/auth/me")
    assert first.headers["cache-control"] == "no-store"
    assert first.json()["expires_at"] > time.time()
    assert set(first.json()["user"]) == {"id", "username", "role", "is_active"}
    second = login(admin, "ADMIN", password)
    assert second.status_code == 200 and admin.cookies[name] != raw
    for response in (first, second, admin.get("/users")):
        assert password not in response.text and "password_hash" not in response.text
        assert raw not in response.text and admin.cookies[name] not in response.text
    with Database(admin.app.state.engine) as db:
        assert db.get(Session, fingerprint(raw)) is None


def test_logout_and_replay(admin):
    name = admin.app.state.cookie
    raw = admin.cookies[name]
    assert admin.post("/auth/logout").status_code == 204
    assert name not in admin.cookies
    admin.cookies.set(name, raw)
    assert admin.get("/auth/me").status_code == 401
    assert admin.get("/projects").status_code == 401


def test_expiration(admin):
    with Database(admin.app.state.engine) as db:
        db.execute(update(Session).values(expires_at=int(time.time()) - 1))
        db.commit()
    assert admin.get("/auth/me").status_code == 401
    assert admin.post("/projects", json={"name": "A"}).status_code == 401


def test_throttle_and_uniform_errors(admin, password, monkeypatch):
    wrong = secrets.token_urlsafe(18)
    errors = [login(admin, username, wrong) for username in ["admin", "missing"] * 2 + ["admin"]]
    assert all(r.status_code == 401 and r.json() == errors[0].json() for r in errors)
    denied = login(admin, "admin", password)
    assert denied.status_code == 429 and denied.headers["retry-after"] == "60"
    from backend import auth_service
    clock = time.monotonic()
    monkeypatch.setattr(auth_service, "time", type("Clock", (), {
        "monotonic": staticmethod(lambda: clock + 61), "time": staticmethod(time.time)
    }))
    assert login(admin, "admin", password).status_code == 200


@pytest.mark.parametrize("secure", [False, True])
def test_cookie_and_cors(tmp_path, monkeypatch, password, secure):
    origin = "https://qa.example.org" if secure else ORIGIN
    monkeypatch.setenv("FRONTEND_ORIGINS", origin)
    monkeypatch.setenv("APP_ENV", "production" if secure else "local")
    with TestClient(create_app(tmp_path / "cookies.sqlite3"),
                    base_url="https://qa.example.org" if secure else "http://testserver") as client:
        with Database(client.app.state.engine) as db:
            create_user(db, NewUser(username="admin", password=password, role="ADMIN"), bootstrap=True)
        headers = {"Origin": origin, "Access-Control-Request-Method": "POST",
                   "Access-Control-Request-Headers": "content-type, x-csrf-token"}
        preflight = client.options("/auth/login", headers=headers)
        assert preflight.status_code == 200
        assert preflight.headers["access-control-allow-origin"] == origin
        assert preflight.headers["access-control-allow-credentials"] == "true"
        headers["Origin"] = "https://untrusted.example.org"
        assert client.options("/auth/login", headers=headers).status_code == 400
        assert client.get("/auth/csrf", headers=headers).status_code == 403
        nonce = client.get("/auth/csrf").json()["csrf_token"]
        result = client.post("/auth/login", json={"username": "admin", "password": password},
                             headers={"Origin": origin, "X-CSRF-Token": nonce})
        assert result.status_code == 200
        name = client.app.state.cookie
        cookie = next(c for c in result.headers.get_list("set-cookie") if c.startswith(name+"="))
        assert "HttpOnly" in cookie and "SameSite=strict" in cookie and "Path=/" in cookie
        assert "Domain=" not in cookie and "Max-Age=28800" in cookie
        assert ("Secure" in cookie) == secure
        assert name.startswith("__Host-") == secure
        assert client.get("/auth/me").status_code == 200


@pytest.mark.parametrize("origin", ["*", "http://localhost:5173", "https://bad.example/path", ""])
def test_production_fails_closed(monkeypatch, origin):
    monkeypatch.setenv("FRONTEND_ORIGINS", origin)
    monkeypatch.setenv("APP_ENV", "production")
    with pytest.raises(ValueError):
        create_app()


def test_csrf_and_origin(admin, password):
    csrf = admin.headers["X-CSRF-Token"]
    challenge = admin.get("/auth/csrf").json()["csrf_token"]
    admin.headers.clear()
    for headers in [{}, {"Origin": ORIGIN}, {"X-CSRF-Token": challenge},
                    {"Origin": "null", "X-CSRF-Token": challenge},
                    {"Origin": ORIGIN, "X-CSRF-Token": csrf}]:
        assert admin.post("/auth/login", headers=headers,
                          json={"username": "admin", "password": password}).status_code == 403
    for headers in [{}, {"Origin": ORIGIN}, {"X-CSRF-Token": csrf},
                    {"Origin": ORIGIN, "X-CSRF-Token": challenge},
                    {"Origin": "https://untrusted.example.org", "X-CSRF-Token": csrf}]:
        for method, path in [("POST", "/projects"), ("PUT", "/projects/1"),
                             ("DELETE", "/projects/1"), ("PATCH", "/users/1"),
                             ("POST", "/auth/logout")]:
            assert admin.request(method, path, headers=headers, json={}).status_code == 403
    assert admin.get("/auth/me").status_code == 200


def assert_access_denied(client, expected):
    # Exercise each business operation directly, including exports and generation.
    paths = client.app.openapi()["paths"]
    assert "/projects/{key}/dashboard" in paths and "/users" in paths
    for path, methods in paths.items():
        if path.startswith("/auth/") or path == "/health":
            continue
        for method in methods:
            response = client.request(method.upper(), path.replace("{key}", "1"))
            assert response.status_code == expected, (path, method, response.status_code)


def test_anonymous(tmp_path):
    with TestClient(create_app(tmp_path / "public.sqlite3")) as api:
        assert api.get("/health").status_code == 200
        assert api.get("/auth/me").status_code == 401
        assert api.post("/auth/logout").status_code == 401
        assert_access_denied(api, 401)


@pytest.mark.parametrize("role", ["QA_LEAD", "TESTER"])
def test_no_membership(admin, role):
    password = secrets.token_urlsafe(18)
    assert admin.post("/projects", json={"name": "Restricted"}).is_success
    assert admin.post("/users", json={"username": "staff", "role": role,
                                     "password": password}).status_code == 201
    assert login(admin, "staff", password).status_code == 200
    assert admin.get("/auth/me").json()["user"]["role"] == role
    assert_access_denied(admin, 403)
    assert admin.post("/auth/logout").status_code == 204


def test_account_validation(admin, password):
    for data in [{"role": "TESTER"}, {"is_active": False}]:
        assert admin.patch("/users/1", json=data).status_code == 409
    for data in [{}, {"password": "x"}, {"role": "OWNER"}, {"role": None},
                 {"is_active": 0}, {"password_hash": "x"}]:
        assert admin.patch("/users/1", json=data).status_code == 422
    assert admin.patch("/users/99", json={"role": "ADMIN"}).status_code == 404
    data = {"username": "ADMIN", "password": password, "role": "ADMIN"}
    assert admin.post("/users", json=data).status_code == 409
    assert admin.post("/users", json=dict(data, username="bad name")).status_code == 422


def test_revoke_all_and_disable(admin):
    password = secrets.token_urlsafe(18)
    account = admin.post("/users", json={"username": "staff", "role": "ADMIN",
                                         "password": password}).json()
    path = "/users/" + str(account["id"])
    # Share the running application's lifespan without starting it twice.
    first, second = TestClient(admin.app), TestClient(admin.app)
    for client in [first, second]:
        assert login(client, "staff", password).status_code == 200
    assert admin.patch(path, json={"role": "QA_LEAD"}).status_code == 200
    for client in [first, second]:
        assert client.get("/auth/me").status_code == 401
    assert login(first, "staff", password).status_code == 200
    assert admin.patch(path, json={"is_active": False}).status_code == 200
    assert first.get("/auth/me").status_code == 401
    denied = login(first, "staff", password)
    assert denied.status_code == 401 and denied.json() == login(first, "unknown", password).json()
    assert admin.patch(path, json={"is_active": True}).status_code == 200
    assert first.get("/auth/me").status_code == 401
    assert login(first, "staff", password).status_code == 200
    new = secrets.token_urlsafe(20)
    assert admin.patch(path, json={"password": new}).status_code == 200
    assert first.get("/auth/me").status_code == 401
    assert login(first, "staff", password).status_code == 401
    assert login(first, "staff", new).status_code == 200
