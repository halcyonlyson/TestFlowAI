from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from sqlalchemy.orm.exc import StaleDataError

from .impact import revise
from .access import project_of, require, same_project, scoped
from .audit import changes_for, log_event
from .models import (AuditLog, Bug, BugEvidence, Execution, Project, ProjectMembership,
                     BugComment, Environment, Requirement, TestCase, TestRun, TestRunCase, TestSuite, TestSuiteCase)

TYPES = {Project: "project", Requirement: "requirement", TestCase: "test_case",
         Execution: "execution", Bug: "bug", BugEvidence: "bug_evidence",
         TestSuite: "test_suite", TestSuiteCase: "test_suite_case", TestRun: "test_run",
         TestRunCase: "test_run_case", ProjectMembership: "membership"}
TYPES[BugComment] = "bug_comment"
TYPES[Environment] = "environment"


def find(db, model, key):
    row = db.scalar(scoped(db, model).where(model.id == key))
    if row is None:
        raise HTTPException(404, f"{model.__name__} not found")
    return row


def list_requirements(db, project_id):
    query = scoped(db, Requirement).order_by(Requirement.id)
    if project_id is not None:
        find(db, Project, project_id)
        query = query.where(Requirement.project_id == project_id)
    return db.scalars(query).all()


def commit(db):
    try:
        # Capture changes before flush resets SQLAlchemy attribute histories.
        pending = []
        with db.no_autoflush:
            for row in [*db.new, *db.dirty, *db.deleted]:
                resource = TYPES[type(row)]
                if row in db.deleted:
                    action = "delete"
                elif row in db.new:
                    action = "create"
                elif db.is_modified(row):
                    action = "update"
                else:
                    continue
                if isinstance(row, TestCase):
                    if action == "create" and row.source == "AI":
                        action = "generate"
                    elif action == "update" and row.review_status in ("APPROVED", "REJECTED"):
                        action = "approve" if row.review_status == "APPROVED" else "reject"
                changes = {} if action == "delete" else changes_for(row)
                if isinstance(row, ProjectMembership):
                    changes = {"user_id": row.user_id}
                    project = row.project_id
                else:
                    project = project_of(db, row) if action == "delete" else None
                pending.append((row, resource, action, project, changes))
        db.flush()
        for row, resource, action, project, changes in pending:
            log_event(db, db.info["actor"].id, action, resource, row.id,
                      project if project is not None else project_of(db, row), changes)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Data integrity conflict") from exc
    except StaleDataError as exc:
        db.rollback()
        raise HTTPException(409, "Record changed, reload before retrying") from exc


def save(db, model, data, key=None):
    if model is Project and key is None:
        require(db, "ADMIN")
    else:
        require(db, "ADMIN", "QA_LEAD")
    row = model() if key is None else find(db, model, key)
    if model is Project and key is None and db.get_bind().dialect.name == "sqlite":
        # SQLite can reuse the last deleted ID. Never expose a prior project's audit trail.
        previous = db.scalar(select(func.max(AuditLog.project_id))) or 0
        row.id = max(previous, db.scalar(select(func.max(Project.id))) or 0) + 1
    if model is Requirement:
        parent = find(db, Project, data.project_id)
        # Preserve MVP admin reassignment only when it cannot move downstream history.
        if key is not None and (db.info["actor"].role != "ADMIN" or db.scalar(
                select(TestCase.id).where(TestCase.requirement_id == key).limit(1))):
            same_project(db, row, parent)
        revise(db, row, data)
    for field, value in data.model_dump().items():
        setattr(row, field, value)
    db.add(row)
    commit(db)
    db.refresh(row)
    return row


def remove(db, model, key):
    if model is Project:
        require(db, "ADMIN")
    else:
        require(db, "ADMIN", "QA_LEAD")
    row = find(db, model, key)
    if model is TestCase and db.scalar(
        select(Execution.id).where(Execution.test_case_id == key).limit(1)
    ):
        raise HTTPException(409, "Cannot delete a test case with execution history")
    if model is Requirement and any(r["plan"] for r in row.revisions or []):
        raise HTTPException(409, "Cannot delete a requirement with regression history")
    if model is Requirement and db.scalar(
        select(TestCase.id).where(TestCase.requirement_id == key).limit(1)
    ):
        raise HTTPException(409, "Remove test cases before deleting this requirement")
    if model is Project and db.scalar(
        select(Requirement.id).where(Requirement.project_id == key).limit(1)
    ):
        raise HTTPException(409, "Remove requirements before deleting this project")
    if model is Project:
        for member in db.scalars(select(ProjectMembership).where(ProjectMembership.project_id == key)):
            db.delete(member)
    db.delete(row)
    commit(db)
