"""M1 persistence: `user_account` and `auth_session` (schema.sql M1). SQL only, no rules."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

_USER_COLUMNS = (
    "id::text AS id, email, password_hash, role, status, is_synthetic, failed_login_count, "
    "locked_until, last_login_at, updated_at"
)


def get_user_by_email(
    db: Session, email: str, *, for_update: bool = False
) -> dict[str, Any] | None:
    sql = f"SELECT {_USER_COLUMNS} FROM user_account WHERE lower(email) = lower(:email)"
    if for_update:
        sql += " FOR UPDATE"
    row = db.execute(text(sql), {"email": email}).mappings().first()
    return dict(row) if row else None


def get_user(db: Session, user_id: str, *, for_update: bool = False) -> dict[str, Any] | None:
    sql = f"SELECT {_USER_COLUMNS} FROM user_account WHERE id = :id"
    if for_update:
        sql += " FOR UPDATE"
    row = db.execute(text(sql), {"id": user_id}).mappings().first()
    return dict(row) if row else None


def insert_user(
    db: Session, *, email: str, password_hash: str, role: str, is_synthetic: bool
) -> str:
    return str(
        db.execute(
            text(
                "INSERT INTO user_account (email, password_hash, role, is_synthetic) "
                "VALUES (:email, :ph, :role, :syn) RETURNING id::text"
            ),
            {"email": email, "ph": password_hash, "role": role, "syn": is_synthetic},
        ).scalar_one()
    )


def record_failure(db: Session, user_id: str, count: int, locked_until: datetime | None) -> None:
    db.execute(
        text(
            "UPDATE user_account SET failed_login_count = :c, "
            "locked_until = COALESCE(:locked, locked_until) WHERE id = :id"
        ),
        {"c": min(count, 32767), "locked": locked_until, "id": user_id},
    )


def record_success(db: Session, user_id: str, now: datetime, new_hash: str | None) -> None:
    db.execute(
        text(
            "UPDATE user_account SET failed_login_count = 0, locked_until = NULL, "
            "last_login_at = :now, password_hash = COALESCE(:ph, password_hash) WHERE id = :id"
        ),
        {"now": now, "ph": new_hash, "id": user_id},
    )


def set_password(db: Session, user_id: str, password_hash: str) -> None:
    db.execute(
        text(
            "UPDATE user_account SET password_hash = :ph, failed_login_count = 0, "
            "locked_until = NULL WHERE id = :id"
        ),
        {"ph": password_hash, "id": user_id},
    )


def set_status(db: Session, user_id: str, status: str) -> None:
    db.execute(
        text("UPDATE user_account SET status = :s WHERE id = :id"), {"s": status, "id": user_id}
    )


def insert_session(
    db: Session,
    *,
    user_id: str,
    token_hash: bytes,
    csrf_hash: bytes,
    now: datetime,
    idle_expires_at: datetime,
    absolute_expires_at: datetime,
) -> str:
    return str(
        db.execute(
            text(
                "INSERT INTO auth_session (token_hash, csrf_token_hash, user_id, created_at, "
                "last_seen_at, idle_expires_at, absolute_expires_at) "
                "VALUES (:th, :ch, :uid, :now, :now, :idle, :abs) RETURNING id::text"
            ),
            {
                "th": token_hash,
                "ch": csrf_hash,
                "uid": user_id,
                "now": now,
                "idle": idle_expires_at,
                "abs": absolute_expires_at,
            },
        ).scalar_one()
    )


def get_session_by_token_hash(db: Session, token_hash: bytes) -> dict[str, Any] | None:
    row = (
        db.execute(
            text(
                "SELECT s.id::text AS session_id, s.user_id::text AS user_id, s.csrf_token_hash, "
                "s.last_seen_at, s.idle_expires_at, s.absolute_expires_at, s.revoked_at, "
                "u.email, u.role, u.status, u.is_synthetic "
                "FROM auth_session s JOIN user_account u ON u.id = s.user_id "
                "WHERE s.token_hash = :th"
            ),
            {"th": token_hash},
        )
        .mappings()
        .first()
    )
    return dict(row) if row else None


def touch_session(db: Session, session_id: str, now: datetime, idle_expires_at: datetime) -> None:
    db.execute(
        text(
            "UPDATE auth_session SET last_seen_at = :now, idle_expires_at = :idle "
            "WHERE id = :id AND revoked_at IS NULL"
        ),
        {"now": now, "idle": idle_expires_at, "id": session_id},
    )


def set_csrf_hash(db: Session, session_id: str, csrf_hash: bytes) -> None:
    db.execute(
        text("UPDATE auth_session SET csrf_token_hash = :ch WHERE id = :id"),
        {"ch": csrf_hash, "id": session_id},
    )


def revoke_session(db: Session, session_id: str, now: datetime) -> None:
    db.execute(
        text("UPDATE auth_session SET revoked_at = :now WHERE id = :id AND revoked_at IS NULL"),
        {"now": now, "id": session_id},
    )


def revoke_all_sessions(db: Session, user_id: str, now: datetime) -> int:
    result = db.execute(
        text(
            "UPDATE auth_session SET revoked_at = :now WHERE user_id = :uid AND revoked_at IS NULL"
        ),
        {"now": now, "uid": user_id},
    )
    return int(result.rowcount or 0)


def db_now(db: Session) -> datetime:
    return db.execute(text("SELECT now()")).scalar_one()
