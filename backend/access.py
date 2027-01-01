"""Resolve project access from persisted ancestry on every request."""

import time

from fastapi import HTTPException
from sqlalchemy import select

from .database import begin_transaction
from .models import (Bug, BugEvidence, Execution, Project, ProjectMembership, Requirement,
                     BugComment, Environment, Session, TestCase, TestRun, TestRunCase, TestSuite, TestSuiteCase, User)

PARENTS = {
    BugEvidence: (Bug, BugEvidence.bug_id),
    BugComment: (Bug, BugComment.bug_id),
    TestSuiteCase: (TestSuite, TestSuiteCase.suite_id),
    TestRunCase: (TestRun, TestRunCase.run_id),
    TestSuite: (Project, TestSuite.project_id),
    TestRun: (Project, TestRun.project_id),
    Environment: (Project, Environment.project_id),
    Bug: (Execution, Bug.execution_id),
    Execution: (TestCase, Execution.test_case_id),
    TestCase: (Requirement, TestCase.requirement_id),
    Requirement: (Project, Requirement.project_id),
}


def begin_access(db, write):
    # Serialize authorization and mutation with concurrent membership revocation.
    begin_transaction(db, write)
    actor = db.info["actor"]
    valid = db.scalar(select(User.id).join(Session, Session.user_id == User.id).where(
        User.id == actor.id, User.is_active.is_(True), User.role == actor.role,
        Session.token_hash == db.info["token_hash"], Session.expires_at > time.time()))
    if valid is None:
        raise HTTPException(401, "Session expired or revoked")
    if actor.role != "ADMIN" and not db.scalar(select(ProjectMembership.id).where(
            ProjectMembership.user_id == actor.id).limit(1)):
        raise HTTPException(403, "No assigned projects. Contact your administrator.")


def require(db, *roles):
    if db.info["actor"].role not in roles:
        raise HTTPException(403, "Insufficient permissions")


def visible_projects(db):
    return select(ProjectMembership.project_id).where(
        ProjectMembership.user_id == db.info["actor"].id)


def ancestry(query, model):
    while model is not Project:
        model, column = PARENTS[model]
        query = query.join(model, model.id == column)
    return query


def scoped(db, model):
    query = select(model)
    if db.info["actor"].role == "ADMIN":
        return query
    return ancestry(query, model).where(Project.id.in_(visible_projects(db)))


def project_of(db, row):
    if isinstance(row, Project):
        return row.id
    if isinstance(row, Requirement):
        return row.project_id
    model = type(row)
    query = ancestry(select(Project.id).select_from(model), model)
    return db.execute(query.where(model.id == row.id)).scalar_one()


def same_project(db, original, parent):
    if project_of(db, original) != project_of(db, parent):
        raise HTTPException(409, "Cannot move records between projects")
