import os
import sqlite3
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select, func, text
from sqlalchemy.exc import IntegrityError

from sqlalchemy.orm import Session as Database

from backend.database import make_engine
from backend.migrate import migrate
from backend.reports import dashboard, traceability
from backend.models import Base, Session, User
from tests.test_workspace import group


def test_postgres_transfer(pg, group, tmp_path):
    admin, *_ = group
    source = Path(admin.app.state.engine.url.database)
    original = source.read_bytes()

    def check_empty():
        with pg.connect() as conn:
            for table in Base.metadata.sorted_tables:
                assert not conn.scalar(select(func.count()).select_from(table))
            assert conn.exec_driver_sql("SELECT last_value, is_called FROM users_id_seq").one() == (1, False)

    counts = migrate(source, tmp_path / "dry.sqlite3", pg)
    check_empty()
    with pg.begin() as conn:
        conn.exec_driver_sql("ALTER TABLE bugs ADD CONSTRAINT reject CHECK (false)")
    with pytest.raises(IntegrityError):
        migrate(source, tmp_path / "failure.sqlite3", pg, apply=True)
    check_empty()
    with pg.begin() as conn:
        conn.exec_driver_sql("ALTER TABLE bugs DROP CONSTRAINT reject")
    restored = tmp_path / "dry.sqlite3"
    assert migrate(restored, tmp_path / "saved.sqlite3", pg, apply=True) == counts

    def reports(engine):
        with Database(engine) as db:
            db.info["actor"] = db.get(User, 1)
            return [(dashboard(key, db), traceability(key, db)) for key in (1, 2)]

    local = make_engine(restored)
    try:
        assert reports(admin.app.state.engine) == reports(local) == reports(pg)
    finally:
        local.dispose()
    assert source.read_bytes() == original
    with pg.connect() as conn:
        assert not conn.scalar(select(func.count()).select_from(Session))
        for name, count in counts.items():
            if name in {"bug_evidence", "test_suites", "test_suite_cases", "test_runs", "test_run_cases", "bug_comments", "environments"}:
                assert count >= 0
            else:
                assert count > 0
            assert conn.scalar(text(f"SELECT count(*) FROM {name}")) == count
            if count:
                assert conn.scalar(text(f"SELECT nextval('{name}_id_seq') > max(id) FROM {name}"))
    with pytest.raises(IntegrityError), pg.begin() as conn:
        conn.execute(text("INSERT INTO sessions VALUES ('invalid', -1, 0)"))
    with pytest.raises(ValueError, match="empty"):
        migrate(source, tmp_path / "retry.sqlite3", pg, apply=True)


def test_postgres_legacy(pg, tmp_path):
    if os.getenv("TF_LEGACY_COPY"):
        source = Path(os.environ["TF_LEGACY_COPY"])
    else:
        source = tmp_path / "pre_auth.sqlite3"
        with sqlite3.connect(source) as db:
            db.executescript("""
                CREATE TABLE projects(id INTEGER PRIMARY KEY, name, description);
                CREATE TABLE requirements(id INTEGER PRIMARY KEY, project_id REFERENCES projects(id),
                    title, description);
                CREATE TABLE test_cases(id INTEGER PRIMARY KEY, requirement_id REFERENCES requirements(id),
                    title, description, preconditions, test_steps, expected_result, priority, test_type,
                    source, review_status, version);
                CREATE TABLE executions(id INTEGER PRIMARY KEY, test_case_id REFERENCES test_cases(id),
                    result, actual_result, notes, executed_at, snapshot);
                CREATE TABLE bugs(id INTEGER PRIMARY KEY, execution_id REFERENCES executions(id),
                    title, description, steps_to_reproduce, expected_result, actual_result,
                    severity, priority, status, created_at, updated_at, version);
                INSERT INTO projects VALUES(9, 'Example', '');
                INSERT INTO requirements VALUES(17, 9, 'Legacy', '');
                INSERT INTO test_cases VALUES(31, 17, 'Legacy case', '', '', '["Check"]',
                    'Visible', 'HIGH', 'UI', 'MANUAL', 'APPROVED', 1);
            """)
        db.close()
    counts = migrate(source, tmp_path / "legacy.sqlite3", pg, apply=True)
    with pg.connect() as conn:
        for name, count in counts.items():
            assert conn.scalar(text(f"SELECT count(*) FROM {name}")) == count
    print("Legacy counts", counts)


def test_postgres_schema(pg):
    cfg = Config("alembic.ini")
    with pg.begin() as conn:
        cfg.attributes["connection"] = conn
        command.check(cfg)
        command.downgrade(cfg, "base")
        command.upgrade(cfg, "head")
