"""M1 rules that need no database: password hashing, tokens, expiry, Origin check (Blueprint 9)."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

ROLES = frozenset({"student", "admin"})
MIN_PASSWORD_LENGTH = 10
TOUCH_INTERVAL = timedelta(minutes=1)  # idle expiry is written at most once per minute

_hasher = PasswordHasher()  # Argon2id with the library's current defaults
_dummy_hash: str | None = None


def is_valid_role(role: str) -> bool:
    return role in ROLES


def check_new_password(password: str) -> None:
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"password must have at least {MIN_PASSWORD_LENGTH} characters")
    if len(password) > 128:
        raise ValueError("password must have at most 128 characters")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    try:
        return _hasher.check_needs_rehash(password_hash)
    except InvalidHashError:
        return True


def dummy_verify(password: str) -> None:
    """Spend the same Argon2id work for an unknown e-mail, so timing does not reveal accounts."""
    global _dummy_hash
    if _dummy_hash is None:
        _dummy_hash = _hasher.hash(secrets.token_urlsafe(16))
    verify_password(_dummy_hash, password)


def new_token() -> str:
    """256-bit random token, URL-safe. Only its SHA-256 is stored."""
    return secrets.token_urlsafe(32)


def token_hash(token: str) -> bytes:
    return hashlib.sha256(token.encode("utf-8")).digest()


def token_matches(token: str | None, expected_hash: bytes) -> bool:
    if not token:
        return False
    return hmac.compare_digest(token_hash(token), bytes(expected_hash))


@dataclass(frozen=True)
class SessionWindow:
    idle_expires_at: datetime
    absolute_expires_at: datetime


def new_session_window(now: datetime, idle: timedelta, absolute: timedelta) -> SessionWindow:
    absolute_at = now + absolute
    return SessionWindow(min(now + idle, absolute_at), absolute_at)


def slide_idle_expiry(now: datetime, idle: timedelta, absolute_at: datetime) -> datetime:
    return min(now + idle, absolute_at)


def session_state(
    now: datetime,
    revoked_at: datetime | None,
    idle_expires_at: datetime,
    absolute_expires_at: datetime,
) -> str:
    """`active`, `revoked` or `expired`. The single place where expiry is decided."""
    if revoked_at is not None:
        return "revoked"
    if now >= idle_expires_at or now >= absolute_expires_at:
        return "expired"
    return "active"


def origin_allowed(
    origin: str | None, sec_fetch_site: str | None, content_type: str | None, app_origin: str
) -> bool:
    """Login CSRF defence (Blueprint 9): Origin = APP_ORIGIN, or same-origin fetch metadata when
    Origin is absent, and a JSON body (a cross-site HTML form cannot send application/json)."""
    media_type = (content_type or "").split(";", 1)[0].strip().lower()
    if media_type != "application/json":
        return False
    if origin is not None:
        return origin.rstrip("/") == app_origin.rstrip("/")
    return (sec_fetch_site or "").strip().lower() == "same-origin"


def lockout_count(
    previous_count: int, last_failure_at: datetime | None, now: datetime, window: timedelta
) -> int:
    """Consecutive failures within the window; an older streak starts again at 1."""
    if last_failure_at is None or previous_count == 0 or now - last_failure_at > window:
        return 1
    return previous_count + 1
