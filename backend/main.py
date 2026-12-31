import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from .database import Base, make_engine
from . import auth, workspace
from .routers import health, router
from .reports import router as reports_router


def create_app(path=None):
    @asynccontextmanager
    async def lifespan(app):
        engine = make_engine(path or os.getenv("DATABASE_PATH", "testflow.sqlite3"))
        app.state.engine = engine
        try:
            Base.metadata.create_all(engine)
            yield
        finally:
            engine.dispose()

    app = FastAPI(title="TestFlow AI", lifespan=lifespan)
    auth.configure(app)

    @app.middleware("http")
    async def private_responses(request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        error = exc.errors()[0]
        field = ".".join(map(str, error["loc"]))
        return JSONResponse({"detail": f"{field}: {error['msg']}"}, status_code=422)

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request, exc):
        return JSONResponse({"detail": "Database error"}, status_code=500)

    app.get("/health")(health)
    app.include_router(auth.router)
    app.include_router(auth.accounts, dependencies=[Depends(auth.require_admin)])
    for protected in (router, reports_router, workspace.router):
        app.include_router(protected, dependencies=[Depends(auth.workspace_access)])
    return app


app = create_app()
