import hashlib

from tests.support import admin_client
from backend.main import create_app


PNG = b"\\x89PNG\\r\\n\\x1a\\n" + b"safe-demo-image"


def setup_bug(api):
    api.post("/projects", json={"name": "Evidence project"})
    api.post("/requirements", json={"project_id": 1, "title": "Checkout"})
    api.post("/test-cases", json={"requirement_id": 1, "title": "Submit", "description": "demo",
                                  "preconditions": "ready", "test_steps": ["submit"],
                                  "expected_result": "saved", "priority": "HIGH", "test_type": "UI"})
    api.post("/test-cases/1/approve")
    api.post("/executions", json={"test_case_id": 1, "result": "FAIL", "actual_result": "error"})
    return api.post("/bugs", json={"execution_id": 1, "title": "Checkout failed", "description": "demo",
                                    "steps_to_reproduce": ["submit"], "expected_result": "saved",
                                    "actual_result": "error", "severity": "HIGH", "priority": "HIGH"}).json()


def test_evidence_upload_metadata_preview_download_and_delete(tmp_path, monkeypatch):
    storage = tmp_path / "private-evidence"
    monkeypatch.setenv("EVIDENCE_STORAGE_DIR", str(storage))
    with admin_client(create_app(tmp_path / "evidence.sqlite3")) as api:
        bug = setup_bug(api)
        response = api.post(f"/bugs/{bug['id']}/evidence", files={"file": ("../proof.png", PNG, "image/png")})
        assert response.status_code == 201, response.text
        row = response.json()
        assert row["original_filename"] == "_proof.png"
        assert row["size_bytes"] == len(PNG)
        assert row["sha256"] == hashlib.sha256(PNG).hexdigest()
        assert row["uploaded_by"] == "admin"
        assert storage not in (tmp_path / "evidence.sqlite3").parents
        assert len(api.get(f"/bugs/{bug['id']}/evidence").json()) == 1
        downloaded = api.get(f"/bugs/{bug['id']}/evidence/{row['id']}")
        assert downloaded.status_code == 200 and downloaded.content == PNG
        assert downloaded.headers["x-content-type-options"] == "nosniff"
        assert api.delete(f"/bugs/{bug['id']}/evidence/{row['id']}").status_code == 204
        assert api.get(f"/bugs/{bug['id']}/evidence/{row['id']}").status_code == 404
        assert api.get("/audit-logs?resource_type=bug_evidence").json()[0]["action"] == "delete"


def test_evidence_rejects_bad_type_and_too_large(tmp_path, monkeypatch):
    monkeypatch.setenv("EVIDENCE_STORAGE_DIR", str(tmp_path / "evidence"))
    with admin_client(create_app(tmp_path / "invalid.sqlite3")) as api:
        bug = setup_bug(api)
        assert api.post(f"/bugs/{bug['id']}/evidence", files={"file": ("x.png", b"not png", "image/png")}).status_code == 415
        huge = b"\\x89PNG\\r\\n\\x1a\\n" + b"x" * (20 * 1024 * 1024)
        assert api.post(f"/bugs/{bug['id']}/evidence", files={"file": ("x.png", huge, "image/png")}).status_code == 413


def test_evidence_is_project_scoped(tmp_path, monkeypatch):
    monkeypatch.setenv("EVIDENCE_STORAGE_DIR", str(tmp_path / "evidence"))
    with admin_client(create_app(tmp_path / "scope.sqlite3")) as api:
        bug = setup_bug(api)
        api.post("/projects", json={"name": "Other"})
        row = api.post(f"/bugs/{bug['id']}/evidence", files={"file": ("x.png", PNG, "image/png")}).json()
        assert api.get("/bugs/2/evidence").status_code == 404
        assert api.get(f"/bugs/2/evidence/{row['id']}").status_code == 404
        assert api.delete(f"/bugs/2/evidence/{row['id']}").status_code == 404
