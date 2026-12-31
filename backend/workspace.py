from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select

from .access import require, visible_projects
from .audit import BUSINESS
from .auth import require_admin
from .models import AuditLog, Project, ProjectMembership, User
from .routers import DB, Key
from .schemas import ParentId
from .services import commit, find

router = APIRouter(tags=["Project access and audit"])
members = APIRouter(prefix="/projects/{key}/members", dependencies=[Depends(require_admin)])
FilterId = Annotated[int | None, Query(gt=0, le=2**63 - 1)]


class MemberInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    user_id: ParentId


class MemberView(BaseModel):
    id: int
    project_id: int
    user_id: int
    username: str
    role: str
    is_active: bool
    created_at: str
    updated_at: str


def member_view(row, user):
    return MemberView(id=row.id, user_id=row.user_id, project_id=row.project_id,
                      username=user.username, role=user.role, is_active=user.is_active,
                      created_at=row.created_at, updated_at=row.updated_at)


@members.get("")
def list_members(key: Key, db: DB) -> list[MemberView]:
    find(db, Project, key)
    query = select(ProjectMembership, User).join(User).where(
        ProjectMembership.project_id == key).order_by(User.username)
    return [member_view(row, user) for row, user in db.execute(query)]


@members.post("", status_code=201)
def add_member(key: Key, data: MemberInput, db: DB) -> MemberView:
    find(db, Project, key)
    user = db.get(User, data.user_id)
    if not user:
        raise HTTPException(404, "Account not found")
    if not user.is_active:
        raise HTTPException(409, "Account is disabled")
    if user.role == "ADMIN":
        raise HTTPException(409, "Administrators already have global access")
    row = ProjectMembership(project_id=key, user_id=user.id)
    db.add(row)
    commit(db)
    return member_view(row, user)


@members.delete("/{user_id}", status_code=204)
def remove_member(key: Key, user_id: Annotated[int, Path(gt=0, le=2**63 - 1)], db: DB):
    find(db, Project, key)
    row = db.scalar(select(ProjectMembership).where(
        ProjectMembership.project_id == key, ProjectMembership.user_id == user_id))
    if not row:
        raise HTTPException(404, "Membership not found")
    db.delete(row)
    commit(db)


router.include_router(members)


@router.get("/audit-logs")
def audit_logs(db: DB, project_id: FilterId = None, actor_id: FilterId = None,
               resource_id: FilterId = None, resource_type: str | None = Query(None, max_length=40),
               action: str | None = Query(None, max_length=40)):
    require(db, "ADMIN", "QA_LEAD")
    query = select(AuditLog)
    if db.info["actor"].role == "QA_LEAD":
        if project_id is not None:
            find(db, Project, project_id)
        query = query.where(AuditLog.project_id.in_(visible_projects(db)),
                            AuditLog.resource_type.in_(BUSINESS))
    for field, value in ((AuditLog.project_id, project_id), (AuditLog.actor_id, actor_id),
                         (AuditLog.resource_id, resource_id), (AuditLog.resource_type, resource_type),
                         (AuditLog.action, action)):
        if value is not None:
            query = query.where(field == value)
    return [dict(id=event.id, actor_id=event.actor_id,
                 actor=event.actor.username if event.actor else None,
                 action=event.action, resource_type=event.resource_type,
                 resource_id=event.resource_id, project_id=event.project_id,
                 timestamp=event.timestamp, metadata=event.changes)
            for event in db.scalars(query.order_by(AuditLog.id.desc()))]
