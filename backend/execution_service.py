from fastapi import HTTPException
from .access import require, same_project, scoped

from .models import Bug, Execution, TestCase, Requirement
from .schemas import CaseOutput
from .services import commit, find


TRANSITIONS = {
    "OPEN": {"IN_PROGRESS"},
    "IN_PROGRESS": {"RESOLVED"},
    "RESOLVED": {"CLOSED", "REOPENED"},
    "CLOSED": {"REOPENED"},
    "REOPENED": {"IN_PROGRESS"},
}


def record(db, data, *, api_result=None):
    case = find(db, TestCase, data.test_case_id)
    if case.review_status != "APPROVED":
        raise HTTPException(409, "Only approved test cases can be executed")
    snapshot = CaseOutput.model_validate(case).model_dump(mode="json")
    revision = db.get(Requirement, case.requirement_id).revision
    row = Execution(**data.model_dump(), snapshot=snapshot, api_result=api_result,
                    requirement_revision=revision, executed_by_id=db.info["actor"].id)
    db.add(row)
    commit(db)
    return row


def history(db, test_case_id):
    query = scoped(db, Execution).order_by(Execution.id.desc())
    if test_case_id is not None:
        find(db, TestCase, test_case_id)
        query = query.where(Execution.test_case_id == test_case_id)
    return db.scalars(query).all()


def list_bugs(db, execution_id):
    query = scoped(db, Bug).order_by(Bug.id)
    if execution_id is not None:
        find(db, Execution, execution_id)
        query = query.where(Bug.execution_id == execution_id)
    return db.scalars(query).all()


def save_bug(db, data, key=None):
    bug = Bug() if key is None else find(db, Bug, key)
    execution = find(db, Execution, data.execution_id)
    if key is not None:
        same_project(db, bug, execution)
    if execution.result != "FAIL":
        raise HTTPException(409, "Bugs require a failed execution")
    for name, value in data.model_dump().items():
        setattr(bug, name, value)
    db.add(bug)
    commit(db)
    return bug


def change_status(db, key, status):
    if status == "CLOSED":
        require(db, "ADMIN", "QA_LEAD")
    bug = find(db, Bug, key)
    if status not in TRANSITIONS[bug.status]:
        raise HTTPException(409, f"Invalid transition from {bug.status} to {status}")
    bug.status = status
    commit(db)
    return bug
