import asyncio

from fastapi import HTTPException
from sqlalchemy import select

from .models import Requirement, TestCase
from .providers import generate_cases
from .services import commit, find


def list_cases(db, requirement_id):
    query = select(TestCase).order_by(TestCase.id)
    if requirement_id is not None:
        find(db, Requirement, requirement_id)
        query = query.where(TestCase.requirement_id == requirement_id)
    return db.scalars(query).all()


def create(db, data):
    find(db, Requirement, data.requirement_id)
    row = TestCase(**data.model_dump(), source="MANUAL")
    db.add(row)
    commit(db)
    return row


def update(db, key, data):
    row = find(db, TestCase, key)
    find(db, Requirement, data.requirement_id)
    fields = data.model_dump()
    if any(getattr(row, name) != value for name, value in fields.items()):
        for name, value in fields.items():
            setattr(row, name, value)
        row.review_status = "DRAFT"
        commit(db)
    return row


def review(db, key, decision):
    row = find(db, TestCase, key)
    if row.review_status != "DRAFT":
        raise HTTPException(409, "Only draft test cases can be reviewed")
    row.review_status = decision
    commit(db)
    return row


def generate(db, key, count):
    requirement = find(db, Requirement, key)
    snapshot = (requirement.title, requirement.description, requirement.project_id)
    # Release the connection while waiting for the provider.
    db.rollback()
    cases = asyncio.run(generate_cases(snapshot[0], snapshot[1], count))
    current = find(db, Requirement, key)
    if snapshot != (current.title, current.description, current.project_id):
        raise HTTPException(409, "Requirement changed during generation")
    rows = [
        TestCase(**case.model_dump(), requirement_id=key, source="AI", review_status="DRAFT")
        for case in cases
    ]
    db.add_all(rows)
    commit(db)
    return rows
