from pathlib import Path

from fastapi import Request
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, event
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


def get_session(request: Request):
    with Session(request.app.state.engine) as session:
        yield session
