from pathlib import Path

from fastapi import Request
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, event, inspect
from sqlalchemy.orm import DeclarativeBase, Session

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")


class Base(DeclarativeBase):
    pass


def make_engine(path):
    engine = create_engine(URL.create("sqlite", database=str(ROOT / path)),
                           connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def enable_constraints(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    return engine


def initialize(engine):
    # SQLite create_all does not add columns to existing tables.
    with engine.begin() as conn:
        conn.exec_driver_sql("BEGIN IMMEDIATE")
        Base.metadata.create_all(conn)
        for table, column in (("test_cases", "reviewed_by_id"), ("executions", "executed_by_id")):
            if column not in {c["name"] for c in inspect(conn).get_columns(table)}:
                conn.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {column} INTEGER REFERENCES users(id)")


def get_session(request: Request):
    with Session(request.app.state.engine) as session:
        yield session
