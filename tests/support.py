import secrets
from contextlib import contextmanager

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.auth_schemas import NewUser
from backend.auth_service import create_user
from backend.models import User


ORIGIN = "http://localhost:5173"


def login(client, username, password):
    client.headers["Origin"] = ORIGIN
    client.headers["X-CSRF-Token"] = client.get("/auth/csrf").json()["csrf_token"]
    result = client.post("/auth/login", json={"username": username, "password": password})
    if result.is_success:
        client.headers["X-CSRF-Token"] = result.json()["csrf_token"]
    return result


@contextmanager
def admin_client(app, password=None):
    password = password or secrets.token_urlsafe(24)
    with TestClient(app) as api:
        with Session(app.state.engine) as db:
            if db.scalar(select(User.id)) is None:
                db.rollback()
                create_user(db, NewUser(username="admin", role="ADMIN", password=password),
                            bootstrap=True)
        assert login(api, "admin", password).status_code == 200
        yield api
