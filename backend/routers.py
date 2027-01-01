from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Path, Query, UploadFile
from fastapi.responses import FileResponse
from hashlib import sha256
import mimetypes
import os
from pathlib import Path as FilePath
import re
import secrets
import shutil
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import bug_service, case_service, environment_service, execution_service, services
from .access import project_of, scoped
from .models import Bug, BugEvidence, Environment, Execution
from .schemas import (BugAssignmentInput, BugCommentInput, BugCommentOutput, BugInput, BugOutput, EnvironmentActiveChange, EnvironmentInput, EnvironmentOutput, EvidenceOutput, ExecutionInput, ExecutionOutput,
                      AssignmentInput, RunInput, RunOutput, RunResultInput, RunStatusChange, StatusChange,
                      SuiteCaseInput, SuiteInput, SuiteOutput)
from . import suite_service
from .models import TestCase
from .schemas import CaseInput, CaseOutput, GenerateRequest
from .database import get_session
from .models import Project, Requirement
from .schemas import ProjectInput, ProjectOutput, RequirementInput, RequirementOutput

router = APIRouter()
DB = Annotated[Session, Depends(get_session)]
Key = Annotated[int, Path(gt=0, le=2**63 - 1)]

MAX_EVIDENCE_BYTES = 20 * 1024 * 1024
EVIDENCE_TYPES = {
    "image/jpeg": (b"\\xff\\xd8\\xff",),
    "image/png": (b"\\x89PNG\\r\\n\\x1a\\n",),
    "image/gif": (b"GIF87a", b"GIF89a"),
    "image/webp": (b"RIFF",),
    "video/mp4": (b"",),
    "video/webm": (b"\\x1aE\\xdf\\xa3",),
}
SAFE_FILENAME = re.compile(r"[^A-Za-z0-9._ -]")


def evidence_root() -> FilePath:
    root = FilePath(os.getenv("EVIDENCE_STORAGE_DIR", str(FilePath(__file__).parent / ".evidence")))
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    return root


def safe_filename(name: str | None) -> str:
    candidate = (name or "evidence").replace("\\", "_").replace("/", "_")
    candidate = SAFE_FILENAME.sub("_", candidate).strip(" .")[:160]
    return candidate or "evidence"


def detect_media(data: bytes, declared: str | None) -> str:
    media = declared if declared in EVIDENCE_TYPES else mimetypes.guess_type("evidence" + (".bin"))[0]
    if media not in EVIDENCE_TYPES:
        raise HTTPException(415, "Only supported image or video files are allowed")
    signatures = EVIDENCE_TYPES[media]
    if signatures != (b"",) and not any(data.startswith(signature) for signature in signatures):
        raise HTTPException(415, "File content does not match its media type")
    if media == "image/webp" and data[8:12] != b"WEBP":
        raise HTTPException(415, "File content does not match its media type")
    if media == "video/mp4" and (len(data) < 12 or data[4:8] != b"ftyp"):
        raise HTTPException(415, "File content does not match its media type")
    return media


def health(db: DB):
    db.scalar(select(1))
    return {"status": "ok"}


@router.get("/projects")
def projects(db: DB) -> list[ProjectOutput]:
    return db.scalars(scoped(db, Project).order_by(Project.id)).all()


@router.get("/requirements")
def requirements(db: DB, project_id: int | None = Query(None, gt=0, le=2**63 - 1)) -> list[RequirementOutput]:
    return services.list_requirements(db, project_id)


@router.post("/projects", status_code=201)
def create_project(data: ProjectInput, db: DB) -> ProjectOutput:
    return services.save(db, Project, data)


@router.get("/projects/{key}")
def get_project(key: Key, db: DB) -> ProjectOutput:
    return services.find(db, Project, key)


@router.put("/projects/{key}")
def update_project(key: Key, data: ProjectInput, db: DB) -> ProjectOutput:
    return services.save(db, Project, data, key)


@router.delete("/projects/{key}", status_code=204)
def delete_project(key: Key, db: DB):
    services.remove(db, Project, key)


@router.post("/requirements", status_code=201)
def create_requirement(data: RequirementInput, db: DB) -> RequirementOutput:
    return services.save(db, Requirement, data)


@router.get("/requirements/{key}")
def get_requirement(key: Key, db: DB) -> RequirementOutput:
    return services.find(db, Requirement, key)


@router.put("/requirements/{key}")
def update_requirement(key: Key, data: RequirementInput, db: DB) -> RequirementOutput:
    return services.save(db, Requirement, data, key)


@router.delete("/requirements/{key}", status_code=204)
def delete_requirement(key: Key, db: DB):
    services.remove(db, Requirement, key)


@router.get("/test-cases")
def test_cases(db: DB, requirement_id: int | None = Query(None, gt=0, le=2**63 - 1)) -> list[CaseOutput]:
    return case_service.list_cases(db, requirement_id)


@router.post("/test-cases", status_code=201)
def create_case(data: CaseInput, db: DB) -> CaseOutput:
    return case_service.create(db, data)


@router.get("/test-cases/{key}")
def get_case(key: Key, db: DB) -> CaseOutput:
    return services.find(db, TestCase, key)


@router.put("/test-cases/{key}")
def update_case(key: Key, data: CaseInput, db: DB) -> CaseOutput:
    return case_service.update(db, key, data)


@router.delete("/test-cases/{key}", status_code=204)
def delete_case(key: Key, db: DB):
    services.remove(db, TestCase, key)


@router.post("/test-cases/{key}/approve")
def approve_case(key: Key, db: DB) -> CaseOutput:
    return case_service.review(db, key, "APPROVED")


@router.post("/test-cases/{key}/reject")
def reject_case(key: Key, db: DB) -> CaseOutput:
    return case_service.review(db, key, "REJECTED")


@router.post("/requirements/{key}/generate-test-cases", status_code=201)
def generate_test_cases(key: Key, data: GenerateRequest, db: DB) -> list[CaseOutput]:
    return case_service.generate(db, key, data.count)


@router.post("/executions", status_code=201)
def record_execution(data: ExecutionInput, db: DB) -> ExecutionOutput:
    return execution_service.record(db, data)


@router.get("/executions")
def executions(db: DB, test_case_id: int | None = Query(None, gt=0, le=2**63 - 1)) -> list[ExecutionOutput]:
    return execution_service.history(db, test_case_id)


@router.get("/executions/{key}")
def get_execution(key: Key, db: DB) -> ExecutionOutput:
    return services.find(db, Execution, key)


@router.post("/bugs", status_code=201)
def create_bug(data: BugInput, db: DB) -> BugOutput:
    return execution_service.save_bug(db, data)


@router.get("/bugs")
def bugs(db: DB, execution_id: int | None = Query(None, gt=0, le=2**63 - 1)) -> list[BugOutput]:
    return execution_service.list_bugs(db, execution_id)


@router.get("/bugs/{key}")
def get_bug(key: Key, db: DB) -> BugOutput:
    return services.find(db, Bug, key)


@router.put("/bugs/{key}")
def update_bug(key: Key, data: BugInput, db: DB) -> BugOutput:
    return execution_service.save_bug(db, data, key)


@router.patch("/bugs/{key}/status")
def update_bug_status(key: Key, data: StatusChange, db: DB) -> BugOutput:
    return execution_service.change_status(db, key, data.status)


@router.delete("/bugs/{key}", status_code=204)
def delete_bug(key: Key, db: DB):
    services.remove(db, Bug, key)


@router.get("/bugs/{key}/comments", response_model=list[BugCommentOutput])
def bug_comments(key: Key, db: DB):
    return bug_service.comments(db, key)


@router.post("/bugs/{key}/comments", status_code=201, response_model=BugCommentOutput)
def add_bug_comment(key: Key, data: BugCommentInput, db: DB):
    return bug_service.add_comment(db, key, data)


@router.patch("/bugs/{key}/assignment", response_model=BugOutput)
def assign_bug(key: Key, data: BugAssignmentInput, db: DB):
    return bug_service.assign(db, key, data)


@router.get("/environments", response_model=list[EnvironmentOutput])
def environments(db: DB, project_id: int | None = Query(None, gt=0, le=2**63 - 1)):
    return environment_service.list_environments(db, project_id)


@router.post("/environments", status_code=201, response_model=EnvironmentOutput)
def create_environment(data: EnvironmentInput, db: DB):
    return environment_service.create(db, data)


@router.put("/environments/{key}", response_model=EnvironmentOutput)
def update_environment(key: Key, data: EnvironmentInput, db: DB):
    return environment_service.update(db, key, data)


@router.delete("/environments/{key}", status_code=204)
def delete_environment(key: Key, db: DB):
    environment_service.remove(db, key)


@router.post("/environments/{key}/health")
async def check_environment(key: Key, db: DB):
    return await environment_service.health(db, key)


@router.get("/environments/{key}", response_model=EnvironmentOutput)
def get_environment(key: Key, db: DB):
    return services.find(db, Environment, key)


@router.get("/bugs/{key}/evidence", response_model=list[EvidenceOutput])
def list_evidence(key: Key, db: DB) -> list[BugEvidence]:
    services.find(db, Bug, key)
    return db.scalars(select(BugEvidence).where(BugEvidence.bug_id == key).order_by(BugEvidence.id)).all()


@router.post("/bugs/{key}/evidence", status_code=201, response_model=EvidenceOutput)
async def upload_evidence(key: Key, db: DB, file: UploadFile = File(...)) -> BugEvidence:
    bug = services.find(db, Bug, key)
    if not file.filename or len(file.filename) > 255:
        raise HTTPException(400, "Invalid filename")
    data = await file.read(MAX_EVIDENCE_BYTES + 1)
    if len(data) > MAX_EVIDENCE_BYTES:
        raise HTTPException(413, "Evidence file is too large")
    media = detect_media(data, file.content_type)
    key_name = secrets.token_hex(16) + FilePath(safe_filename(file.filename)).suffix.lower()
    root = evidence_root()
    target = root / key_name
    if target.parent != root:
        raise HTTPException(400, "Invalid storage path")
    try:
        with target.open("xb") as handle:
            handle.write(data)
        row = BugEvidence(bug_id=bug.id, original_filename=safe_filename(file.filename),
                          media_type=media, size_bytes=len(data), sha256=sha256(data).hexdigest(),
                          storage_key=key_name, uploaded_by_id=db.info["actor"].id)
        db.add(row)
        db.flush()
        from .audit import log_event
        log_event(db, db.info["actor"].id, "upload", "bug_evidence", row.id,
                  project_of(db, bug),
                  {"bug_id": bug.id, "size_bytes": row.size_bytes, "media_type": media})
        db.commit()
        db.refresh(row)
        return row
    except Exception:
        db.rollback()
        target.unlink(missing_ok=True)
        raise


@router.get("/bugs/{key}/evidence/{evidence_key}")
def download_evidence(key: Key, evidence_key: Key, db: DB):
    bug = services.find(db, Bug, key)
    row = db.scalar(select(BugEvidence).where(BugEvidence.id == evidence_key,
                                               BugEvidence.bug_id == key))
    if row is None:
        raise HTTPException(404, "Evidence not found")
    target = evidence_root() / row.storage_key
    if not target.is_file() or target.parent != evidence_root():
        raise HTTPException(404, "Evidence not found")
    return FileResponse(target, media_type=row.media_type, filename=row.original_filename,
                        headers={"X-Content-Type-Options": "nosniff"})


@router.delete("/bugs/{key}/evidence/{evidence_key}", status_code=204)
def delete_evidence(key: Key, evidence_key: Key, db: DB):
    from .access import require
    require(db, "ADMIN", "QA_LEAD")
    bug = services.find(db, Bug, key)
    row = db.scalar(select(BugEvidence).where(BugEvidence.id == evidence_key,
                                               BugEvidence.bug_id == key))
    if row is None:
        raise HTTPException(404, "Evidence not found")
    target = evidence_root() / row.storage_key
    db.delete(row)
    from .audit import log_event
    log_event(db, db.info["actor"].id, "delete", "bug_evidence", row.id,
              project_of(db, bug), {"bug_id": key})
    db.commit()
    target.unlink(missing_ok=True)


@router.get("/test-suites", response_model=list[SuiteOutput])
def test_suites(db: DB, project_id: int | None = Query(None, gt=0, le=2**63 - 1)):
    return suite_service.list_suites(db, project_id)


@router.post("/test-suites", status_code=201, response_model=SuiteOutput)
def create_test_suite(data: SuiteInput, db: DB):
    return suite_service.create_suite(db, data)


@router.get("/test-suites/{key}", response_model=SuiteOutput)
def get_test_suite(key: Key, db: DB):
    return suite_service.get_suite(db, key)


@router.post("/test-suites/{key}/cases", response_model=SuiteOutput)
def add_suite_case(key: Key, data: SuiteCaseInput, db: DB):
    return suite_service.add_case(db, key, data)


@router.delete("/test-suites/{key}/cases/{case_key}", response_model=SuiteOutput)
def remove_suite_case(key: Key, case_key: Key, db: DB):
    return suite_service.remove_case(db, key, case_key)


@router.get("/test-runs", response_model=list[RunOutput])
def test_runs(db: DB, project_id: int | None = Query(None, gt=0, le=2**63 - 1)):
    return suite_service.list_runs(db, project_id)


@router.post("/test-runs", status_code=201, response_model=RunOutput)
def create_test_run(data: RunInput, db: DB):
    return suite_service.create_run(db, data)


@router.get("/test-runs/assigned", response_model=list[RunOutput])
def assigned_test_runs(db: DB):
    return suite_service.assigned_runs(db)


@router.get("/test-runs/{key}", response_model=RunOutput)
def get_test_run(key: Key, db: DB):
    return suite_service.get_run(db, key)


@router.patch("/test-runs/{key}/status", response_model=RunOutput)
def update_test_run_status(key: Key, data: RunStatusChange, db: DB):
    return suite_service.change_status(db, key, data)


@router.patch("/test-runs/{key}/cases/{case_key}", response_model=RunOutput)
def record_test_run_result(key: Key, case_key: Key, data: RunResultInput, db: DB):
    return suite_service.record_result(db, key, case_key, data)


@router.patch("/test-runs/{key}/cases/{case_key}/assignment", response_model=RunOutput)
def assign_test_run_case(key: Key, case_key: Key, data: AssignmentInput, db: DB):
    return suite_service.assign_case(db, key, case_key, data)
