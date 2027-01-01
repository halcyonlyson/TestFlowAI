import os
from pathlib import Path

from fastapi import Request
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, event, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, Session

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")


class Base(DeclarativeBase):
    pass


def postgres_engine(url):
    parsed = make_url(url)
    if parsed.drivername not in ("postgresql", "postgresql+psycopg") or not parsed.database:
        raise ValueError("Expected PostgreSQL URL with explicit database")
    return create_engine(parsed.set(drivername="postgresql+psycopg"), hide_parameters=True)


def begin_transaction(db, write=True):
    if db.get_bind().dialect.name == "sqlite":
        db.execute(text("BEGIN IMMEDIATE" if write else "BEGIN"))
    else:
        # Hold through authorization and mutation. Reads share the same lock.
        lock = "pg_advisory_xact_lock" if write else "pg_advisory_xact_lock_shared"
        db.execute(text(f"SELECT {lock}(134013)"))


def make_engine(path=None):
    if isinstance(path, URL):
        return postgres_engine(path)
    if path is None and os.getenv("DATABASE_URL"):
        return postgres_engine(os.environ["DATABASE_URL"])
    path = path or os.getenv("DATABASE_PATH", "testflow.sqlite3")
    engine = create_engine(URL.create("sqlite", database=str(ROOT / path)),
                           connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def enable_constraints(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    return engine


def initialize(engine):
    if engine.dialect.name == "postgresql":
        with engine.connect() as conn:
            if conn.scalar(text("SELECT version_num FROM alembic_version")) != "v21":
                raise RuntimeError("Run Alembic upgrade head")
        return
    # SQLite create_all does not add columns to existing tables.
    with engine.begin() as conn:
        conn.exec_driver_sql("BEGIN IMMEDIATE")
        Base.metadata.create_all(conn)
        if "content_revision" not in {c["name"] for c in inspect(conn).get_columns("test_cases")}:
            conn.exec_driver_sql("ALTER TABLE test_cases ADD COLUMN content_revision VARCHAR")
            conn.exec_driver_sql("UPDATE test_cases SET content_revision = lower(hex(randomblob(16)))")
        conn.exec_driver_sql("CREATE INDEX IF NOT EXISTS ix_audit_review ON audit_logs "
                             "(project_id, resource_type, resource_id, action)")
        if "regression_key" not in {c["name"] for c in inspect(conn).get_columns("test_cases")}:
            conn.exec_driver_sql("ALTER TABLE test_cases ADD COLUMN regression_key VARCHAR")
            conn.exec_driver_sql("UPDATE test_cases SET regression_key = lower(hex(randomblob(16)))")
        if "requirement_revision" not in {c["name"] for c in inspect(conn).get_columns("executions")}:
            conn.exec_driver_sql("ALTER TABLE executions ADD COLUMN requirement_revision INTEGER NOT NULL DEFAULT 1")
        for table, column in (("requirements", "revisions"), ("projects", "api_targets"), ("test_cases", "api_config"),
                              ("executions", "api_result")):
            if column not in {c["name"] for c in inspect(conn).get_columns(table)}:
                conn.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {column} JSON")
        for table, column in (("test_cases", "reviewed_by_id"), ("executions", "executed_by_id")):
            if column not in {c["name"] for c in inspect(conn).get_columns(table)}:
                conn.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {column} INTEGER REFERENCES users(id)")
        for column in ("assigned_to_id", "assigned_by_id"):
            if column not in {c["name"] for c in inspect(conn).get_columns("bugs")}:
                conn.exec_driver_sql(f"ALTER TABLE bugs ADD COLUMN {column} INTEGER REFERENCES users(id)")
        if "assigned_at" not in {c["name"] for c in inspect(conn).get_columns("bugs")}:
            conn.exec_driver_sql("ALTER TABLE bugs ADD COLUMN assigned_at VARCHAR")
        if "environment_id" not in {c["name"] for c in inspect(conn).get_columns("test_runs")}:
            conn.exec_driver_sql("ALTER TABLE test_runs ADD COLUMN environment_id INTEGER REFERENCES environments(id)")
        if "environment_snapshot" not in {c["name"] for c in inspect(conn).get_columns("test_runs")}:
            conn.exec_driver_sql("ALTER TABLE test_runs ADD COLUMN environment_snapshot JSON")


def get_session(request: Request):
    with Session(request.app.state.engine) as session:
        yield session
