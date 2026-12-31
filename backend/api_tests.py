import json

from anyio import from_thread
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from pydantic import Field
from sqlalchemy import func, select

from . import api_runner
from .access import project_of, require
from .api_runner import Config, Strict, Targets
from .execution_service import record
from .models import Project, TestCase, Execution
from .routers import DB, Key
from .schemas import ExecutionInput, ExecutionOutput
from .services import commit, find

router = APIRouter(tags=["API tests"])
RUN_LIMIT = 10


class Run(Strict):
    revision: str = Field(pattern="^[a-f0-9]{32}$")
    confirm_write: bool = False


@router.get("/projects/{key}/api-targets")
def targets(key: Key, db: DB):
    return {"targets": find(db, Project, key).api_targets or []}


@router.put("/projects/{key}/api-targets")
def set_targets(key: Key, data: Targets, db: DB):
    require(db, "ADMIN")
    project = find(db, Project, key)
    project.api_targets = data.targets
    commit(db)
    return data


def context(db, key):
    case = find(db, TestCase, key)
    project = find(db, Project, project_of(db, case))
    return case, project


def allowed(project, config):
    if config.target not in (project.api_targets or []):
        raise HTTPException(403, "Endpoint is not allowed for this project")


@router.get("/test-cases/{key}/api-config")
def configuration(key: Key, db: DB):
    case, project = context(db, key)
    return {"project_id": project.id, "targets": project.api_targets or [],
            "config": case.api_config}


@router.put("/test-cases/{key}/api-config")
def configure(key: Key, data: Config, db: DB):
    case, project = context(db, key)
    allowed(project, data)
    previous = case.api_config and case.api_config["request"]
    if json.dumps(previous, sort_keys=True) != json.dumps(data.model_dump(), sort_keys=True):
        case.api_config = {"revision": uuid4().hex, "request": data.model_dump()}
        case.review_status = "DRAFT"
        case.reviewed_by_id = None
        commit(db)
    return case.api_config


@router.post("/test-cases/{key}/api-run", status_code=201)
def execute(key: Key, data: Run, db: DB) -> ExecutionOutput:
    case, project = context(db, key)
    saved = case.api_config
    if not saved or case.review_status != "APPROVED" or data.revision != saved["revision"]:
        raise HTTPException(409, "Refresh and approve the current API configuration")
    config = Config.model_validate(saved["request"])
    allowed(project, config)
    if config.method != "GET" and not data.confirm_write:
        raise HTTPException(409, "Confirm this request before changing target data")
    since = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(timespec="microseconds")
    recent = db.scalar(select(func.count()).select_from(Execution).where(
        Execution.executed_by_id == db.info["actor"].id, Execution.executed_at >= since,
        Execution.api_result.is_not(None)))
    if recent >= RUN_LIMIT:
        raise HTTPException(429, "API run limit reached. Wait one minute.")
    # Keep the existing write lock until persisted to prevent concurrent revocation,
    # configuration changes or duplicate rate-limit admissions during the bounded call.
    details = from_thread.run(api_runner.run, config)
    details["revision"] = data.revision
    checks = details["assertions"]
    passed = sum(item["passed"] is True for item in checks)
    result = "BLOCKED" if details["error"] else "PASS" if passed == len(checks) else "FAIL"
    summary = details["error"] or f"HTTP {details['status']} - {passed}/{len(checks)} assertions passed"
    return record(db, ExecutionInput(test_case_id=case.id, result=result, actual_result=summary),
                  api_result=details)
