from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from .database import initialize, make_engine
from . import auth, workspace, api_tests, duplicates, regression
from .routers import health, router
from .reports import router as reports_router


def create_app(path=None):
    @asynccontextmanager
    async def lifespan(app):
        engine = make_engine(path)
        app.state.engine = engine
        try:
            initialize(engine)
            yield
        finally:
            engine.dispose()

    app = FastAPI(title="TestFlow AI", lifespan=lifespan)
    auth.configure(app)

    @app.middleware("http")
    async def private_responses(request, call_next):
        if "/api-" in request.url.path and request.method in ("POST", "PUT"):
            size = request.headers.get("content-length", "")
            if not size.isdecimal() or len(size) > 6 or int(size) > 32768 or "transfer-encoding" in request.headers:
                return JSONResponse({"detail": "Send a fixed JSON payload up to 32 KiB."}, status_code=413)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        if "/api-" in request.url.path:
            return JSONResponse({"detail": "Invalid API test input. Check endpoint, fields and assertions."}, status_code=422)
        error = exc.errors()[0]
        field = ".".join(map(str, error["loc"]))
        return JSONResponse({"detail": f"{field}: {error['msg']}"}, status_code=422)

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request, exc):
        return JSONResponse({"detail": "Database error"}, status_code=500)

    app.get("/health")(health)
    app.include_router(auth.router)
    app.include_router(auth.accounts, dependencies=[Depends(auth.require_admin)])
    for protected in (router, reports_router, workspace.router, api_tests.router, duplicates.router, regression.router):
        app.include_router(protected, dependencies=[Depends(auth.workspace_access)])
    return app


app = create_app()
