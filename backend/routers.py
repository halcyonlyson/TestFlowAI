from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import case_service, execution_service, services
from .access import scoped
from .models import Bug, Execution
from .schemas import BugInput, BugOutput, ExecutionInput, ExecutionOutput, StatusChange
from .models import TestCase
from .schemas import CaseInput, CaseOutput, GenerateRequest
from .database import get_session
from .models import Project, Requirement
from .schemas import ProjectInput, ProjectOutput, RequirementInput, RequirementOutput

router = APIRouter()
DB = Annotated[Session, Depends(get_session)]
Key = Annotated[int, Path(gt=0, le=2**63 - 1)]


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
