"""M1 service: authenticate, sessions, CSRF and account administration (Blueprint 8, 9).

Login failures are written in their own transaction (`autonomous_session`) because the
request that caused them is answered with 401 and its own transaction is rolled back.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.db import autonomous_session
from app.core.http_contract import problem
from app.modules.audit.public import record_event, record_event_autonomous
from app.modules.identity import repository as repo
from app.modules.identity.domain import (
    TOUCH_INTERVAL,
    check_new_password,
    dummy_verify,
    hash_password,
    is_valid_role,
    lockout_count,
    needs_rehash,
    new_session_window,
    new_token,
    session_state,
    slide_idle_expiry,
    token_hash,
    token_matches,
    verify_password,
)
from app.modules.identity.schemas import Principal

logger = logging.getLogger("app.identity")


def utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True)
class IssuedSession:
    principal: Principal
    session_token: str
    csrf_token: str


def _invalid_credentials() -> Exception:
    return problem(401, "INVALID_CREDENTIALS", "The e-mail or password is not correct.")


def login(db: Session, email: str, password: str, settings: Settings) -> IssuedSession:
    """Same 401 for unknown e-mail, wrong password, disabled and locked accounts (PR-05)."""
    now = utc_now()
    user = repo.get_user_by_email(db, email)
    if user is None:
        dummy_verify(password)
        record_event_autonomous("login_failure", "rejected", detail_code="unknown_account")
        raise _invalid_credentials()

    password_ok = verify_password(user["password_hash"], password)
    locked = user["locked_until"] is not None and user["locked_until"] > now
    if user["status"] != "active" or locked:
        reason = "account_disabled" if user["status"] != "active" else "account_locked"
        record_event_autonomous(
            "login_failure",
            "rejected",
            actor_user_id=user["id"],
            target_type="user_account",
            target_id=user["id"],
            detail_code=reason,
        )
        raise _invalid_credentials()

    if not password_ok:
        _record_failed_password(user, now, settings)
        raise _invalid_credentials()

    # Re-check under a row lock: a concurrent request may have locked the account meanwhile.
    current = repo.get_user(db, user["id"], for_update=True)
    if (
        current is None
        or current["status"] != "active"
        or (current["locked_until"] is not None and current["locked_until"] > now)
    ):
        raise _invalid_credentials()
    new_hash = hash_password(password) if needs_rehash(user["password_hash"]) else None
    repo.record_success(db, user["id"], now, new_hash)
    issued = _issue_session(db, user, now, settings)
    record_event(
        db,
        "login_success",
        "success",
        actor_user_id=user["id"],
        target_type="user_account",
        target_id=user["id"],
    )
    return issued


def _record_failed_password(user: dict, now: datetime, settings: Settings) -> None:
    """Count the failure from the CURRENT row under a row lock, so concurrent wrong passwords
    cannot all read the same old count (lockout bypass)."""
    lock_until = None
    try:
        with autonomous_session() as adb:
            current = repo.get_user(adb, user["id"], for_update=True) or user
            count = lockout_count(
                current["failed_login_count"], current["updated_at"], now, settings.lockout_window
            )
            if count >= settings.lockout_threshold:
                lock_until = now + settings.lockout_duration
            repo.record_failure(adb, user["id"], 0 if lock_until else count, lock_until)
    except Exception as exc:  # noqa: BLE001 - the caller still gets 401
        logger.error("failed-login counter update failed error_type=%s", type(exc).__name__)
    record_event_autonomous(
        "login_failure",
        "rejected",
        actor_user_id=user["id"],
        target_type="user_account",
        target_id=user["id"],
        detail_code="wrong_password",
    )
    if lock_until is not None:
        record_event_autonomous(
            "account_locked",
            "rejected",
            actor_user_id=user["id"],
            target_type="user_account",
            target_id=user["id"],
            detail_code="consecutive_failures",
        )


def _issue_session(db: Session, user: dict, now: datetime, settings: Settings) -> IssuedSession:
    token, csrf = new_token(), new_token()
    window = new_session_window(now, settings.session_idle, settings.session_absolute)
    session_id = repo.insert_session(
        db,
        user_id=user["id"],
        token_hash=token_hash(token),
        csrf_hash=token_hash(csrf),
        now=now,
        idle_expires_at=window.idle_expires_at,
        absolute_expires_at=window.absolute_expires_at,
    )
    principal = Principal(
        user_id=user["id"],
        role=user["role"],
        email=user["email"],
        is_synthetic=bool(user["is_synthetic"]),
        session_id=session_id,
        csrf_token_hash=token_hash(csrf),
        idle_expires_at=window.idle_expires_at,
        absolute_expires_at=window.absolute_expires_at,
    )
    return IssuedSession(principal, token, csrf)


@dataclass(frozen=True)
class Resolution:
    state: str  # active | expired | revoked | absent
    principal: Principal | None = None


def resolve_session(db: Session, session_token: str | None, settings: Settings) -> Resolution:
    """Find the caller's session, apply expiry and slide the idle window (at most once a minute)."""
    if not session_token:
        return Resolution("absent")
    row = repo.get_session_by_token_hash(db, token_hash(session_token))
    if row is None:
        return Resolution("absent")
    now = utc_now()
    state = session_state(
        now, row["revoked_at"], row["idle_expires_at"], row["absolute_expires_at"]
    )
    if state == "active" and row["status"] != "active":
        state = "revoked"
    if state != "active":
        return Resolution(state)
    idle_at = row["idle_expires_at"]
    if now - row["last_seen_at"] >= TOUCH_INTERVAL:
        idle_at = slide_idle_expiry(now, settings.session_idle, row["absolute_expires_at"])
        repo.touch_session(db, row["session_id"], now, idle_at)
    return Resolution(
        "active",
        Principal(
            user_id=row["user_id"],
            role=row["role"],
            email=row["email"],
            is_synthetic=bool(row["is_synthetic"]),
            session_id=row["session_id"],
            csrf_token_hash=bytes(row["csrf_token_hash"]),
            idle_expires_at=idle_at,
            absolute_expires_at=row["absolute_expires_at"],
        ),
    )


def csrf_valid(principal: Principal, csrf_token: str | None) -> bool:
    return token_matches(csrf_token, principal.csrf_token_hash)


def rotate_csrf(db: Session, principal: Principal) -> str:
    """Issue a fresh CSRF token for a session whose readable cookie was lost."""
    csrf = new_token()
    repo.set_csrf_hash(db, principal.session_id, token_hash(csrf))
    return csrf


def logout(db: Session, principal: Principal) -> None:
    repo.revoke_session(db, principal.session_id, utc_now())
    record_event(
        db,
        "logout",
        "success",
        actor_user_id=principal.user_id,
        target_type="user_account",
        target_id=principal.user_id,
    )


def revoke_session_token(db: Session, session_token: str | None) -> None:
    """Revoke a previous session presented at login (a new token is issued at every login)."""
    if session_token:
        row = repo.get_session_by_token_hash(db, token_hash(session_token))
        if row is not None:
            repo.revoke_session(db, row["session_id"], utc_now())


# --- admin CLI (no self-service password change in the prototype, PA-07) -----------------


def create_user(
    db: Session, email: str, password: str, role: str, *, is_synthetic: bool = True
) -> str:
    if not is_valid_role(role):
        raise ValueError("role must be student or admin")
    check_new_password(password)
    if repo.get_user_by_email(db, email) is not None:
        raise ValueError("an account with this e-mail already exists")
    return repo.insert_user(
        db,
        email=email,
        password_hash=hash_password(password),
        role=role,
        is_synthetic=is_synthetic,
    )


def reset_password(db: Session, email: str, password: str) -> int:
    """Set a new password, unlock the account and revoke all its sessions."""
    check_new_password(password)
    user = repo.get_user_by_email(db, email, for_update=True)
    if user is None:
        raise ValueError("no account with this e-mail")
    repo.set_password(db, user["id"], hash_password(password))
    return repo.revoke_all_sessions(db, user["id"], utc_now())


def disable_user(db: Session, email: str) -> int:
    user = repo.get_user_by_email(db, email, for_update=True)
    if user is None:
        raise ValueError("no account with this e-mail")
    repo.set_status(db, user["id"], "disabled")
    return repo.revoke_all_sessions(db, user["id"], utc_now())
