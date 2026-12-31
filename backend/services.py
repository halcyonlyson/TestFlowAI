from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from sqlalchemy.orm.exc import StaleDataError

from .models import Execution, Project, Requirement, TestCase


def find(db, model, key):
    row = db.get(model, key)
    if row is None:
        raise HTTPException(404, f"{model.__name__} not found")
    return row


def list_requirements(db, project_id):
    query = select(Requirement).order_by(Requirement.id)
    if project_id is not None:
        find(db, Project, project_id)
        query = query.where(Requirement.project_id == project_id)
    return db.scalars(query).all()


def commit(db):
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Data integrity conflict") from exc
    except StaleDataError as exc:
        db.rollback()
        raise HTTPException(409, "Record changed, reload before retrying") from exc


def save(db, model, data, key=None):
    row = model() if key is None else find(db, model, key)
    if model is Requirement:
        find(db, Project, data.project_id)
    for field, value in data.model_dump().items():
        setattr(row, field, value)
    db.add(row)
    commit(db)
    db.refresh(row)
    return row


def remove(db, model, key):
    row = find(db, model, key)
    if model is TestCase and db.scalar(
        select(Execution.id).where(Execution.test_case_id == key).limit(1)
    ):
        raise HTTPException(409, "Cannot delete a test case with execution history")
    if model is Requirement and db.scalar(
        select(TestCase.id).where(TestCase.requirement_id == key).limit(1)
    ):
        raise HTTPException(409, "Remove test cases before deleting this requirement")
    if model is Project and db.scalar(
        select(Requirement.id).where(Requirement.project_id == key).limit(1)
    ):
        raise HTTPException(409, "Remove requirements before deleting this project")
    db.delete(row)
    commit(db)
