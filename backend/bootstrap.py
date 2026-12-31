"""Create the first administrator from an interactive terminal."""

import os
import sys
import warnings
from getpass import GetPassWarning, getpass

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth_schemas import NewUser
from .auth_service import create_user
from .database import initialize, make_engine
from .models import User


def main():
    if not sys.stdin.isatty():
        raise SystemExit("Use an interactive terminal for bootstrap.")
    engine = make_engine(os.getenv("DATABASE_PATH", "testflow.sqlite3"))
    try:
        initialize(engine)
        with Session(engine) as db:
            if db.scalar(select(User.id).limit(1)) is not None:
                raise SystemExit("Bootstrap requires an empty user table.")
            db.rollback()
            username = input("Admin username: ").strip()
            with warnings.catch_warnings():
                warnings.simplefilter("error", GetPassWarning)
                password = getpass("Password (12-128 characters): ")
                if password != getpass("Confirm password: "):
                    raise SystemExit("Passwords do not match.")
            create_user(db, NewUser(username=username, password=password, role="ADMIN"),
                        bootstrap=True)
            print("Administrator created.")
    except (ValidationError, HTTPException, GetPassWarning):
        raise SystemExit("Bootstrap failed. Check username, password and account state.") from None
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
