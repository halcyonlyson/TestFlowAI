import pytest
from tests.support import admin_client
from sqlalchemy.exc import IntegrityError

from backend.main import create_app
from backend.models import Requirement


@pytest.fixture
def client(tmp_path):
    with admin_client(create_app(tmp_path / "test.sqlite3")) as api:
        yield api


def test_health_and_cors(client):
    assert client.get("/health").json() == {"status": "ok"}
    for origin, status in [("http://localhost:5173", 200), ("https://example.org", 400)]:
        response = client.options("/projects", headers={
            "Origin": origin, "Access-Control-Request-Method": "POST"
        })
        assert response.status_code == status


def test_crud(client):
    assert client.get("/projects").json() == []
    response = client.post("/projects", json={"name": " An’s Pet "})
    assert response.status_code == 201
    assert response.json()["name"] == "An’s Pet"
    project = {"name": "An’s Pet", "description": "Demo"}
    assert client.put("/projects/1", json=project).json() == dict(project, id=1)
    assert client.get("/projects/1").json() == client.get("/projects").json()[0]
    client.post("/projects", json={"name": "Other"})
    data = {"project_id": 1, "title": "Sample", "description": "Demo"}
    assert client.post("/requirements", json=data).status_code == 201
    assert client.delete("/projects/1").status_code == 409
    assert client.get("/requirements?project_id=2").json() == []
    assert client.get("/requirements?project_id=1").json() == [dict(data, id=1)]
    data.update(title="Updated", project_id=2)
    assert client.put("/requirements/1", json=data).json() == dict(data, id=1)
    assert client.get("/requirements/1").json() == dict(data, id=1)
    assert client.delete("/requirements/1").status_code == 204
    assert client.get("/requirements").json() == []
    assert client.delete("/projects/2").status_code == 204
    assert client.get("/projects/2").status_code == 404


@pytest.mark.parametrize("path,data", [
    ("projects", {}), ("projects", {"name": "  "}),
    ("projects", {"name": "x" * 201}), ("projects", {"name": "x", "id": 1}),
    ("requirements", {"title": "x"}), ("requirements", {"project_id": 1, "title": " "}),
    ("requirements", {"project_id": 0, "title": "x"}),
    ("requirements", {"project_id": True, "title": "x"}),
])
def test_invalid(client, path, data):
    for url in [f"/{path}/0", f"/{path}/abc"]:
        assert client.get(url).status_code == 422
    for response in [client.post(f"/{path}", json=data), client.put(f"/{path}/1", json=data)]:
        assert response.status_code == 422
        assert isinstance(response.json()["detail"], str)


@pytest.mark.parametrize("path,data", [
    ("projects", {"name": "x"}),
    ("requirements", {"title": "x", "project_id": 1}),
])
def test_missing(client, path, data):
    url = f"/{path}/99"
    for response in [client.get(url), client.put(url, json=data), client.delete(url)]:
        assert response.status_code == 404
        assert response.json()["detail"]


def test_integrity(client):
    invalid = {"project_id": 99, "title": "x"}
    assert client.post("/requirements", json=invalid).status_code == 404
    assert client.get("/requirements?project_id=99").status_code == 404
    client.post("/projects", json={"name": "x"})
    client.post("/requirements", json={"project_id": 1, "title": "x"})
    assert client.put("/requirements/1", json=invalid).status_code == 404
    assert client.get("/requirements/1").json()["project_id"] == 1
    with pytest.raises(IntegrityError), client.app.state.engine.begin() as conn:
        conn.execute(Requirement.__table__.insert().values(**invalid, description=""))


def test_restart(tmp_path):
    path = tmp_path / "persist.sqlite3"
    import secrets
    password = secrets.token_urlsafe(24)
    with admin_client(create_app(path), password) as api:
        api.post("/projects", json={"name": "An’s Pet"})
        api.post("/requirements", json={"project_id": 1, "title": "Demo"})
    with admin_client(create_app(path), password) as api:
        assert api.get("/projects/1").json()["name"] == "An’s Pet"
        assert api.get("/requirements/1").json()["title"] == "Demo"
