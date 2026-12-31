from uuid import uuid4
from datetime import datetime, timezone

from sqlalchemy import BigInteger, Index, JSON, CheckConstraint, ForeignKey, UniqueConstraint, event
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role IN ('ADMIN','QA_LEAD','TESTER')"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]
    role: Mapped[str]
    is_active: Mapped[bool] = mapped_column(default=True)


class Session(Base):
    __tablename__ = "sessions"

    token_hash: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    expires_at: Mapped[int] = mapped_column(BigInteger, index=True)


class Project(Base):
    __tablename__ = "projects"
    api_targets: Mapped[list | None] = mapped_column(JSON(none_as_null=True))

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    description: Mapped[str]


class Requirement(Base):
    __tablename__ = "requirements"
    revisions: Mapped[list | None] = mapped_column(JSON(none_as_null=True), deferred=True)

    @property
    def revision(self):
        return len(self.revisions or []) or 1

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    title: Mapped[str]
    description: Mapped[str]


class TestCase(Base):
    __tablename__ = "test_cases"
    regression_key: Mapped[str] = mapped_column(default=lambda: uuid4().hex)
    content_revision: Mapped[str] = mapped_column(default=lambda: uuid4().hex)
    api_config: Mapped[dict | None] = mapped_column(JSON(none_as_null=True))

    id: Mapped[int] = mapped_column(primary_key=True)
    requirement_id: Mapped[int] = mapped_column(ForeignKey("requirements.id"), index=True)
    title: Mapped[str]
    description: Mapped[str]
    preconditions: Mapped[str]
    test_steps: Mapped[list[str]] = mapped_column(JSON)
    expected_result: Mapped[str]
    priority: Mapped[str]
    test_type: Mapped[str]
    source: Mapped[str]
    review_status: Mapped[str] = mapped_column(default="DRAFT")
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    reviewer: Mapped[User | None] = relationship(lazy="joined")

    @property
    def reviewed_by(self):
        return self.reviewer.username if self.reviewer else None

    version: Mapped[int] = mapped_column()
    __mapper_args__ = {"version_id_col": version}


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


class ProjectMembership(Base):
    __tablename__ = "project_memberships"
    __table_args__ = (UniqueConstraint("project_id", "user_id"), {"sqlite_autoincrement": True})

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"))
    project: Mapped[Project] = relationship()
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[str] = mapped_column(default=utc_now)
    updated_at: Mapped[str] = mapped_column(default=utc_now, onupdate=utc_now)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_review", "project_id", "resource_type", "resource_id", "action"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    actor: Mapped[User | None] = relationship(lazy="joined")
    action: Mapped[str]
    resource_type: Mapped[str]
    resource_id: Mapped[int]
    # Historical identifiers must survive removal of their resource.
    project_id: Mapped[int | None] = mapped_column(index=True)
    timestamp: Mapped[str] = mapped_column(default=utc_now)
    changes: Mapped[dict] = mapped_column(JSON)


@event.listens_for(AuditLog, "before_update")
@event.listens_for(AuditLog, "before_delete")
def immutable_audit(*_):
    raise ValueError("Audit events are append-only")


class Execution(Base):
    __tablename__ = "executions"
    requirement_revision: Mapped[int] = mapped_column(default=1, server_default="1")
    api_result: Mapped[dict | None] = mapped_column(JSON(none_as_null=True))
    __table_args__ = (CheckConstraint("result IN ('PASS', 'FAIL', 'BLOCKED')"),
                      Index("ix_executions_api_rate", "executed_by_id", "executed_at"))

    id: Mapped[int] = mapped_column(primary_key=True)
    test_case_id: Mapped[int] = mapped_column(ForeignKey("test_cases.id"), index=True)
    result: Mapped[str]
    actual_result: Mapped[str]
    notes: Mapped[str]
    executed_at: Mapped[str] = mapped_column(default=utc_now)
    snapshot: Mapped[dict] = mapped_column(JSON)
    executed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    executor: Mapped[User | None] = relationship(lazy="joined")

    @property
    def executed_by(self):
        return self.executor.username if self.executor else None


class Bug(Base):
    __tablename__ = "bugs"
    __table_args__ = (
        CheckConstraint("status IN ('OPEN','IN_PROGRESS','RESOLVED','CLOSED','REOPENED')"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    execution_id: Mapped[int] = mapped_column(ForeignKey("executions.id"), index=True)
    title: Mapped[str]
    description: Mapped[str]
    steps_to_reproduce: Mapped[list[str]] = mapped_column(JSON)
    expected_result: Mapped[str]
    actual_result: Mapped[str]
    severity: Mapped[str]
    priority: Mapped[str]
    status: Mapped[str] = mapped_column(default="OPEN")
    created_at: Mapped[str] = mapped_column(default=utc_now)
    updated_at: Mapped[str] = mapped_column(default=utc_now, onupdate=utc_now)
    version: Mapped[int] = mapped_column()
    __mapper_args__ = {"version_id_col": version}
