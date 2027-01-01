import ipaddress
from urllib.parse import urlsplit

from fastapi import HTTPException
from sqlalchemy import select

from . import api_runner
from .access import project_of, require, scoped
from .audit import log_event
from .models import Environment, Project
from .schemas import EnvironmentActiveChange, EnvironmentInput
from .services import commit, find


def validate_url(value: str) -> str:
    parsed = urlsplit(value)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise HTTPException(422, "Environment URL must be public HTTPS without credentials")
    if parsed.query or parsed.fragment or parsed.port not in (None, 443):
        raise HTTPException(422, "Environment URL must not include query, fragment or a non-standard port")
    try:
        address = ipaddress.ip_address(parsed.hostname)
        if not address.is_global:
            raise HTTPException(422, "Environment URL must use a public hostname")
    except ValueError:
        host = parsed.hostname.lower()
        if host.endswith((".local", ".internal", ".localhost", ".home.arpa")):
            raise HTTPException(422, "Environment URL must use a public hostname")
    return value.rstrip("/")


def output(row):
    return row


def list_environments(db, project_id=None):
    query = scoped(db, Environment).order_by(Environment.id)
    if project_id is not None:
        find(db, Project, project_id)
        query = query.where(Environment.project_id == project_id)
    return db.scalars(query).all()


def create(db, data: EnvironmentInput):
    require(db, "ADMIN", "QA_LEAD")
    find(db, Project, data.project_id)
    validate_url(data.base_url)
    if db.scalar(select(Environment.id).where(Environment.project_id == data.project_id,
                                              Environment.name == data.name)):
        raise HTTPException(409, "Environment name already exists in this project")
    row = Environment(**data.model_dump(), created_by_id=db.info["actor"].id)
    db.add(row)
    commit(db)
    return row


def update(db, key, data: EnvironmentInput):
    require(db, "ADMIN", "QA_LEAD")
    row = find(db, Environment, key)
    if row.project_id != data.project_id:
        raise HTTPException(409, "Cannot move an environment between projects")
    validate_url(data.base_url)
    duplicate = db.scalar(select(Environment.id).where(
        Environment.project_id == row.project_id, Environment.name == data.name,
        Environment.id != row.id))
    if duplicate:
        raise HTTPException(409, "Environment name already exists in this project")
    for field, value in data.model_dump().items():
        setattr(row, field, value)
    db.add(row)
    commit(db)
    return row


def remove(db, key):
    require(db, "ADMIN", "QA_LEAD")
    row = find(db, Environment, key)
    db.delete(row)
    commit(db)


async def health(db, key):
    row = find(db, Environment, key)
    if not row.active:
        raise HTTPException(409, "Inactive environment cannot be checked")
    parsed = urlsplit(row.base_url)
    target = parsed.hostname + (parsed.path if parsed.path else "/")
    config = api_runner.Config(target=target, method="GET",
                               assertions=[api_runner.Assertion(kind="status", expected=200)])
    result = await api_runner.run(config)
    safe = {"environment_id": row.id, "ok": not result["error"] and all(
        item["passed"] for item in result["assertions"]),
        "status": result["status"], "error": result["error"],
        "duration_ms": result["duration_ms"]}
    log_event(db, db.info["actor"].id, "health_check", "environment", row.id,
              project_of(db, row), {"ok": safe["ok"], "status": safe["status"], "error": bool(safe["error"])})
    db.commit()
    return safe
