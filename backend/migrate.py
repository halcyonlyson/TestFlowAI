"""Offline transfer to an empty Alembic-managed PostgreSQL database."""
import argparse
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import func, inspect, select, text

from .database import initialize, make_engine, postgres_engine
from .models import Base, AuditLog


def backup(source, dest):
    source = source.resolve(strict=True)
    if any(Path(str(source) + suffix).exists() for suffix in ("-wal", "-journal")):
        raise ValueError("Stop SQLite and checkpoint before copying")
    with dest.open("xb"):
        pass
    with closing(sqlite3.connect(source.as_uri() + "?immutable=1", uri=True)) as src, \
            closing(sqlite3.connect(dest)) as out:
        names = {row[0] for row in src.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"projects", "requirements", "test_cases", "executions", "bugs"} <= names:
            raise ValueError("Expected TestFlow SQLite")
        src.backup(out)
        if out.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("Invalid SQLite backup")


def transfer(src, dst):
    tables = Base.metadata.sorted_tables
    if src.exec_driver_sql("PRAGMA foreign_key_check").first():
        raise ValueError("Invalid source references")
    if set(inspect(src).get_table_names()) != set(Base.metadata.tables):
        raise ValueError("Unexpected source tables")
    dst.exec_driver_sql("LOCK TABLE " + ", ".join(t.name for t in tables)
                        + " IN ACCESS EXCLUSIVE MODE NOWAIT")
    if compare_metadata(MigrationContext.configure(dst), Base.metadata):
        raise ValueError("Unexpected target schema")
    counts = {}
    for t in tables:
        if dst.scalar(select(func.count()).select_from(t)):
            raise ValueError("Target must be empty")
        if set(t.columns.keys()) != {c["name"] for c in inspect(src).get_columns(t.name)}:
            raise ValueError("Unexpected source columns")
    schema = dst.scalar(text("SELECT current_schema()"))
    for t in tables:
        if t.name == "sessions":
            continue
        query = select(t).order_by(t.c.id)
        rows = src.execute(query).mappings().all()
        if rows:
            dst.execute(t.insert(), [dict(row) for row in rows])
        counts[t.name] = len(rows)
        if dst.execute(query).mappings().all() != rows:
            raise ValueError("Data mismatch in " + t.name)
        high = max([0] + [row["id"] for row in rows])
        if t.name == "projects":
            high = max(high, src.scalar(select(func.max(AuditLog.project_id))) or 0)
        if t.name == "project_memberships":
            high = max(high, src.exec_driver_sql(
                "SELECT seq FROM sqlite_sequence WHERE name='project_memberships'").scalar() or 0)
        # Unlike setval, ALTER SEQUENCE RESTART rolls back with the inserts.
        seq = dst.scalar(text("SELECT pg_get_serial_sequence(:name, 'id')"), {"name": t.name})
        if seq != f"{schema}.{t.name}_id_seq":
            raise ValueError("Unexpected sequence")
        dst.exec_driver_sql(f"ALTER SEQUENCE {seq} RESTART WITH {high + 1}")
        if dst.exec_driver_sql(f"SELECT last_value, is_called FROM {seq}").one() != (high + 1, False):
            raise ValueError("Sequence mismatch")
    dst.exec_driver_sql("SET CONSTRAINTS ALL IMMEDIATE")
    return counts


def migrate(source, backup_path, engine, *, apply=False):
    backup(source, backup_path)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "source.sqlite3"
        backup(backup_path, work)
        local = make_engine(work)
        try:
            # Upgrade pre-auth snapshots only on the disposable working copy.
            initialize(local)
            initialize(engine)
            with local.connect() as src, engine.connect() as dst:
                with dst.begin() as tx:
                    counts = transfer(src, dst)
                    if not apply:
                        tx.rollback()
                return counts
        finally:
            local.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("backup", type=Path)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    try:
        target = postgres_engine(os.environ["TEST_DATABASE_URL" if args.test else "DATABASE_URL"])
        if args.test and (target.url.database != "testflow_v13_test"
                          or target.url.host not in ("localhost", "127.0.0.1") or target.url.query):
            raise ValueError("Unexpected test target")
        print("Committed" if args.apply else "Rolled back",
              migrate(args.source, args.backup, target, apply=args.apply))
    except Exception as error:
        raise SystemExit("Transfer failed: " + type(error).__name__) from None
