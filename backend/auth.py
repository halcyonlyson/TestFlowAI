import hmac
import os
import secrets
import time
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import delete, select
from sqlalchemy.orm import Session as Database

from . import auth_service as service
from .access import begin_access
from .auth_schemas import CsrfView, Login, NewUser, SessionView, UserChange, UserView
from .models import Session, User
from .routers import DB, Key

router = APIRouter(prefix="/auth", tags=["Authentication"])
accounts = APIRouter(prefix="/users", tags=["Accounts"])


def configure(app: FastAPI):
    mode = os.getenv("APP_ENV", "local")
    if mode not in {"local", "production"}:
        raise ValueError("APP_ENV must be local or production")
    secure = mode == "production"
    default = "" if secure else "http://localhost:5173,http://127.0.0.1:5173"
    origins = [s.strip() for s in os.getenv("FRONTEND_ORIGINS", default).split(",")]
    for origin in origins:
        url = urlsplit(origin)
        if (not url.hostname or url.username is not None or "*" in origin
                or origin != f"{url.scheme}://{url.netloc}"
                or url.scheme not in ({"https"} if secure else {"http", "https"})
                or (not secure and url.hostname not in {"localhost", "127.0.0.1", "::1"})):
            raise ValueError("Invalid FRONTEND_ORIGINS for APP_ENV")
    ttl = int(os.getenv("SESSION_TTL_SECONDS", "28800"))
    if not 1 <= ttl <= 86400:
        raise ValueError("Invalid SESSION_TTL_SECONDS")
    app.state.ttl = ttl
    app.state.secure = secure
    app.state.cookie = ("__Host-" if secure else "") + "testflow_session"
    app.state.origins = origins
    app.state.limiter = service.LoginLimiter()
    app.add_middleware(
        CORSMiddleware, allow_origins=origins, allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type", "X-CSRF-Token"],
    )


def set_cookie(request, response, name, raw, ttl):
    response.set_cookie(name, raw, max_age=ttl, path="/", httponly=True,
                        samesite="strict", secure=request.app.state.secure)


def check_origin(request):
    origins = request.headers.getlist("origin")
    if len(origins) != 1 or origins[0] not in request.app.state.origins:
        raise HTTPException(403, "Origin not allowed")


def check_csrf(request, expected):
    check_origin(request)
    values = request.headers.getlist("x-csrf-token")
    if (not expected or len(values) != 1 or not values[0].isascii()
            or not expected.isascii() or not hmac.compare_digest(values[0], expected)):
        raise HTTPException(403, "Invalid CSRF token")


def current_user(request: Request) -> UserView:
    state = request.app.state
    raw = request.cookies.get(state.cookie)
    if not raw:
        raise HTTPException(401, "Authentication required")
    # Release the auth connection before business services start their own transactions.
    with Database(state.engine) as db:
        session = db.get(Session, service.fingerprint(raw))
        if session is None or session.expires_at <= time.time():
            raise HTTPException(401, "Session expired or revoked")
        user = db.get(User, session.user_id)
        if not user or not user.is_active:
            raise HTTPException(401, "Session expired or revoked")
        request.state.expires_at = session.expires_at
        request.state.token_hash = session.token_hash
        request.state.csrf = service.csrf(raw)
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            check_csrf(request, request.state.csrf)
        return UserView.model_validate(user)


def require_admin(user: UserView = Depends(current_user)):
    if user.role != "ADMIN":
        raise HTTPException(403, "Administrator access required")
    return user


def workspace_access(request: Request, db: DB, user: UserView = Depends(current_user)):
    db.info.update(actor=user, token_hash=request.state.token_hash)
    begin_access(db, write=request.method not in {"GET", "HEAD"})


@router.get("/csrf")
def login_challenge(request: Request, response: Response) -> CsrfView:
    if "origin" in request.headers:
        check_origin(request)
    nonce = secrets.token_urlsafe(32)
    set_cookie(request, response, request.app.state.cookie + "_login", nonce, 600)
    return CsrfView(csrf_token=service.csrf(nonce))


@router.post("/login")
def sign_in(data: Login, request: Request, response: Response, db: DB) -> SessionView:
    state = request.app.state
    challenge = state.cookie + "_login"
    nonce = request.cookies.get(challenge)
    check_csrf(request, service.csrf(nonce) if nonce else None)
    address = request.client.host if request.client else "unknown"
    state.limiter.reserve(address)
    user, raw, expires = service.login(db, data, request.cookies.get(state.cookie, ""), state.ttl)
    state.limiter.success(address)
    set_cookie(request, response, challenge, "", 0)
    set_cookie(request, response, state.cookie, raw, state.ttl)
    return SessionView(user=UserView.model_validate(user), csrf_token=service.csrf(raw),
                       expires_at=expires)


@router.get("/me")
def me(request: Request, user: UserView = Depends(current_user)) -> SessionView:
    return SessionView(user=user, csrf_token=request.state.csrf,
                       expires_at=request.state.expires_at)


@router.post("/logout", status_code=204)
def sign_out(request: Request, response: Response, db: DB, user: UserView = Depends(current_user)):
    db.execute(delete(Session).where(Session.token_hash == request.state.token_hash))
    db.commit()
    set_cookie(request, response, request.app.state.cookie, "", 0)


@accounts.get("")
def users(db: DB) -> list[UserView]:
    return db.scalars(select(User).order_by(User.id)).all()


@accounts.post("", status_code=201)
def add_user(data: NewUser, db: DB, actor: UserView = Depends(require_admin)) -> UserView:
    return service.create_user(db, data, actor_id=actor.id)


@accounts.patch("/{key}")
def change_user(key: Key, data: UserChange, db: DB, actor: UserView = Depends(require_admin)) -> UserView:
    return service.update_user(db, key, data, actor.id)
