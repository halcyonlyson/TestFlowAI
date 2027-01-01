from fastapi import HTTPException
from sqlalchemy import select

from .access import project_of, require, scoped
from .models import Environment, Requirement, TestCase, TestRun, TestRunCase, TestSuite, TestSuiteCase, Execution, User, utc_now
from .schemas import (AssignmentInput, CaseOutput, RunInput, RunResultInput, RunStatusChange,
                      SuiteCaseInput, SuiteInput)
from .services import commit, find

RUN_TRANSITIONS = {
    "PLANNED": {"RUNNING", "CANCELLED"},
    "RUNNING": {"COMPLETED", "CANCELLED"},
    "COMPLETED": set(),
    "CANCELLED": set(),
}


def suite_view(db, suite):
    suite.case_ids = db.scalars(select(TestSuiteCase.test_case_id).where(
        TestSuiteCase.suite_id == suite.id).order_by(TestSuiteCase.id)).all()
    return suite


def list_suites(db, project_id=None):
    query = scoped(db, TestSuite).order_by(TestSuite.id)
    if project_id is not None:
        find(db, __import__("backend.models", fromlist=["Project"]).Project, project_id)
        query = query.where(TestSuite.project_id == project_id)
    return [suite_view(db, row) for row in db.scalars(query).all()]


def create_suite(db, data: SuiteInput):
    require(db, "ADMIN", "QA_LEAD")
    from .models import Project
    find(db, Project, data.project_id)
    row = TestSuite(**data.model_dump(), created_by_id=db.info["actor"].id)
    db.add(row)
    commit(db)
    return suite_view(db, row)


def get_suite(db, key):
    return suite_view(db, find(db, TestSuite, key))


def add_case(db, suite_key, data: SuiteCaseInput):
    require(db, "ADMIN", "QA_LEAD")
    suite = find(db, TestSuite, suite_key)
    case = find(db, TestCase, data.test_case_id)
    if project_of(db, suite) != project_of(db, case):
        raise HTTPException(409, "Test case belongs to another project")
    if db.scalar(select(TestSuiteCase.id).where(TestSuiteCase.suite_id == suite.id,
                                                TestSuiteCase.test_case_id == case.id)):
        raise HTTPException(409, "Test case is already in this suite")
    row = TestSuiteCase(suite_id=suite.id, test_case_id=case.id,
                        added_by_id=db.info["actor"].id)
    db.add(row)
    commit(db)
    return suite_view(db, suite)


def remove_case(db, suite_key, case_key):
    require(db, "ADMIN", "QA_LEAD")
    suite = find(db, TestSuite, suite_key)
    row = db.scalar(select(TestSuiteCase).where(TestSuiteCase.suite_id == suite.id,
                                                TestSuiteCase.test_case_id == case_key))
    if row is None:
        raise HTTPException(404, "Test case is not in this suite")
    db.delete(row)
    commit(db)
    return suite_view(db, suite)


def run_view(db, run):
    run.cases = db.scalars(select(TestRunCase).where(TestRunCase.run_id == run.id).order_by(TestRunCase.id)).all()
    for item in run.cases:
        user = db.get(User, item.assigned_to_id) if item.assigned_to_id else None
        item.assigned_to = user.username if user else None
    return run


def list_runs(db, project_id=None):
    query = scoped(db, TestRun).order_by(TestRun.id.desc())
    if project_id is not None:
        from .models import Project
        find(db, Project, project_id)
        query = query.where(TestRun.project_id == project_id)
    return [run_view(db, row) for row in db.scalars(query).all()]


def create_run(db, data: RunInput):
    from .models import Project
    find(db, Project, data.project_id)
    selected = list(dict.fromkeys(data.test_case_ids))
    if len(selected) != len(data.test_case_ids):
        raise HTTPException(409, "A test case may appear only once in a run")
    if data.suite_id is not None:
        suite = find(db, TestSuite, data.suite_id)
        if project_of(db, suite) != data.project_id:
            raise HTTPException(409, "Suite belongs to another project")
        suite_ids = db.scalars(select(TestSuiteCase.test_case_id).where(
            TestSuiteCase.suite_id == suite.id)).all()
        if data.test_case_ids and set(selected) != set(suite_ids):
            raise HTTPException(409, "Run case list must match the suite")
        selected = suite_ids
    environment = None
    if data.environment_id is not None:
        environment = find(db, Environment, data.environment_id)
        if environment.project_id != data.project_id:
            raise HTTPException(409, "Environment belongs to another project")
        if not environment.active:
            raise HTTPException(409, "Inactive environment cannot be selected")
    if not selected:
        raise HTTPException(422, "A run needs at least one test case")
    cases = [find(db, TestCase, case_id) for case_id in selected]
    if any(project_of(db, case) != data.project_id for case in cases):
        raise HTTPException(409, "Test case belongs to another project")
    if any(case.review_status != "APPROVED" for case in cases):
        raise HTTPException(409, "Only approved test cases can be added to a run")
    environment_snapshot = None if environment is None else {
        "id": environment.id, "name": environment.name, "kind": environment.kind,
        "base_url": environment.base_url, "version": environment.version,
        "active": environment.active, "description": environment.description,
    }
    row = TestRun(project_id=data.project_id, suite_id=data.suite_id,
                  environment_id=data.environment_id, environment_snapshot=environment_snapshot,
                  name=data.name, created_by_id=db.info["actor"].id)
    db.add(row)
    db.flush()
    for case in cases:
        db.add(TestRunCase(run_id=row.id, test_case_id=case.id,
                           snapshot=CaseOutput.model_validate(case).model_dump(mode="json"),
                           result="NOT_RUN"))
    commit(db)
    return run_view(db, row)


def get_run(db, key):
    return run_view(db, find(db, TestRun, key))


def change_status(db, key, data: RunStatusChange):
    row = find(db, TestRun, key)
    if data.status not in RUN_TRANSITIONS[row.status]:
        raise HTTPException(409, f"Invalid transition from {row.status} to {data.status}")
    row.status = data.status
    commit(db)
    return run_view(db, row)


def record_result(db, run_key, case_key, data: RunResultInput):
    run = find(db, TestRun, run_key)
    row = db.scalar(select(TestRunCase).where(TestRunCase.run_id == run.id,
                                               TestRunCase.id == case_key))
    if row is None:
        raise HTTPException(404, "Run case not found")
    if row.result != "NOT_RUN":
        raise HTTPException(409, "Run case already has a result")
    actor = db.info["actor"]
    if actor.role == "TESTER" and row.assigned_to_id != actor.id:
        raise HTTPException(403, "This run case is not assigned to you")
    execution = Execution(test_case_id=row.test_case_id, result=data.result,
                          actual_result=data.actual_result, notes=data.notes,
                          snapshot=row.snapshot, requirement_revision=1,
                          executed_by_id=db.info["actor"].id)
    db.add(execution)
    db.flush()
    row.result = data.result
    row.execution_id = execution.id
    row.recorded_by_id = db.info["actor"].id
    row.recorded_at = utc_now()
    commit(db)
    return run_view(db, run)


def assigned_runs(db):
    query = scoped(db, TestRun).join(TestRunCase, TestRunCase.run_id == TestRun.id).where(
        TestRunCase.assigned_to_id == db.info["actor"].id).distinct().order_by(TestRun.id.desc())
    return [run_view(db, row) for row in db.scalars(query).all()]


def assign_case(db, run_key, case_key, data: AssignmentInput):
    require(db, "ADMIN", "QA_LEAD")
    run = find(db, TestRun, run_key)
    row = db.scalar(select(TestRunCase).where(TestRunCase.run_id == run.id,
                                               TestRunCase.id == case_key))
    if row is None:
        raise HTTPException(404, "Run case not found")
    if row.result != "NOT_RUN":
        raise HTTPException(409, "Cannot change assignment after a result")
    old = row.assigned_to_id
    if data.user_id is None:
        if old is None:
            raise HTTPException(409, "Run case is not assigned")
        action = "unassign"
        row.assigned_to_id = None
        row.assigned_at = None
        row.assigned_by_id = db.info["actor"].id
    else:
        user = db.get(User, data.user_id)
        if not user or not user.is_active or user.role != "TESTER":
            raise HTTPException(409, "Assignment requires an active project Tester")
        from .models import ProjectMembership
        if not db.scalar(select(ProjectMembership.id).where(
                ProjectMembership.project_id == run.project_id,
                ProjectMembership.user_id == user.id)):
            raise HTTPException(409, "Tester is not a member of this project")
        action = "assign" if old is None else "reassign"
        row.assigned_to_id = user.id
        row.assigned_at = utc_now()
        row.assigned_by_id = db.info["actor"].id
    from .audit import log_event
    log_event(db, db.info["actor"].id, action, "test_run_case", row.id,
              run.project_id, {"run_id": run.id, "test_case_id": row.test_case_id,
                               "from_user_id": old, "to_user_id": row.assigned_to_id})
    db.commit()
    return run_view(db, run)
