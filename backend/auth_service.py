import hashlib
import hmac
import secrets
import time
from threading import Lock

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import HTTPException
from sqlalchemy import delete, select, text
from sqlalchemy.exc import IntegrityError

from .models import Session, User
from .audit import changes_for, log_event

hasher = PasswordHasher(type=Type.ID, memory_cost=65536, time_cost=3, parallelism=2)
# Unknown users still incur one full verification.
_dummy = hasher.hash(secrets.token_urlsafe(32))


class LoginLimiter:
    """Reserve attempts before hashing, including concurrent requests."""

    def __init__(self):
        self.lock = Lock()
        self.attempts = {}

    def reserve(self, address):
        with self.lock:
            now = time.monotonic()
            self.attempts = {k: [t for t in v if t > now - 60]
                             for k, v in self.attempts.items() if v[-1] > now - 60}
            recent = self.attempts.setdefault(address, [])
            if len(recent) >= 5:
                raise HTTPException(429, "Too many attempts. Try again later.",
                                    headers={"Retry-After": "60"})
            recent.append(now)

    def success(self, address):
        with self.lock:
            self.attempts.pop(address, None)


def fingerprint(raw):
    return hashlib.sha256(raw.encode()).hexdigest()


def csrf(raw):
    return hmac.digest(raw.encode(), b"testflow-csrf-v1", "sha256").hex()


def create_user(db, data, *, bootstrap=False, actor_id=None):
    digest = hasher.hash(data.password.get_secret_value())
    db.execute(text("BEGIN IMMEDIATE"))
    if bootstrap and (data.role != "ADMIN" or db.scalar(select(User.id).limit(1)) is not None):
        raise HTTPException(409, "Bootstrap requires an empty user table")
    if not bootstrap:
        actor = db.get(User, actor_id) if actor_id else None
        if not actor or not actor.is_active or actor.role != "ADMIN":
            raise HTTPException(403, "Administrator access required")
    user = User(username=data.username.lower(), password_hash=digest, role=data.role)
    db.add(user)
    try:
        db.flush()
        log_event(db, actor_id, "bootstrap" if bootstrap else "create", "user",
                  user.id, None, {"role": user.role, "is_active": user.is_active})
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Username already in use") from None
    return user


def update_user(db, key, data, actor_id):
    digest = hasher.hash(data.password.get_secret_value()) if data.password else None
    db.execute(text("BEGIN IMMEDIATE"))
    # Serialize concurrent admin changes so two admins cannot disable each other.
    actor = db.get(User, actor_id)
    if not actor or not actor.is_active or actor.role != "ADMIN":
        raise HTTPException(403, "Administrator access required")
    user = db.get(User, key)
    if not user:
        raise HTTPException(404, "Account not found")
    if key == actor_id and (data.is_active is False or data.role not in (None, "ADMIN")):
        raise HTTPException(409, "You cannot disable or demote your own account")
    changed = False
    for field in ("role", "is_active"):
        value = getattr(data, field)
        if value is not None and value != getattr(user, field):
            setattr(user, field, value)
            changed = True
    if digest:
        user.password_hash = digest
        changed = True
    if changed:
        log_event(db, actor_id, "update", "user", key, None, changes_for(user))
        db.execute(delete(Session).where(Session.user_id == key))
    db.commit()
    return user


def login(db, data, previous, ttl):
    user = db.scalar(select(User).where(User.username == data.username.lower()))
    digest = user.password_hash if user else _dummy
    denied = HTTPException(401, "Invalid username or password")
    try:
        hasher.verify(digest, data.password.get_secret_value())
    except (VerificationError, InvalidHashError):
        raise denied from None
    if user is None or not user.is_active:
        raise denied
    # Recheck after the expensive hash, under the SQLite writer lock.
    key = user.id
    db.rollback()
    db.execute(text("BEGIN IMMEDIATE"))
    user = db.get(User, key)
    if user is None or not user.is_active or user.password_hash != digest:
        raise denied
    now = int(time.time())
    db.execute(delete(Session).where(
        (Session.expires_at <= now) | (Session.token_hash == fingerprint(previous))
    ))
    raw = secrets.token_urlsafe(32)
    db.add(Session(token_hash=fingerprint(raw), user_id=key, expires_at=now + ttl))
    db.commit()
    return user, raw, now + ttl
