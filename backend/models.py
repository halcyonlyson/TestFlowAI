from datetime import datetime, timezone

from sqlalchemy import JSON, CheckConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    description: Mapped[str]


class Requirement(Base):
    __tablename__ = "requirements"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    title: Mapped[str]
    description: Mapped[str]


class TestCase(Base):
    __tablename__ = "test_cases"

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
    version: Mapped[int] = mapped_column()
    __mapper_args__ = {"version_id_col": version}


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


class Execution(Base):
    __tablename__ = "executions"
    __table_args__ = (CheckConstraint("result IN ('PASS', 'FAIL', 'BLOCKED')"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    test_case_id: Mapped[int] = mapped_column(ForeignKey("test_cases.id"), index=True)
    result: Mapped[str]
    actual_result: Mapped[str]
    notes: Mapped[str]
    executed_at: Mapped[str] = mapped_column(default=utc_now)
    snapshot: Mapped[dict] = mapped_column(JSON)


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
