"""Classify PostgreSQL integrity errors by SQLSTATE so each maps to exactly one API error."""

from __future__ import annotations

from sqlalchemy.exc import IntegrityError

UNIQUE_VIOLATION = "23505"
FOREIGN_KEY_VIOLATION = "23503"
EXCLUSION_VIOLATION = "23P01"


def sqlstate(exc: IntegrityError) -> str | None:
    return getattr(exc.orig, "sqlstate", None)


def is_unique(exc: IntegrityError) -> bool:
    return sqlstate(exc) == UNIQUE_VIOLATION


def is_exclusion(exc: IntegrityError) -> bool:
    return sqlstate(exc) == EXCLUSION_VIOLATION


def is_foreign_key(exc: IntegrityError) -> bool:
    return sqlstate(exc) == FOREIGN_KEY_VIOLATION


def unique_or_conflict(db, action, detail: str, code: str = "CONFLICT"):
    """Run `action` in a savepoint; a concurrent duplicate (unique violation) becomes 409."""
    from app.core.http_contract import conflict

    try:
        with db.begin_nested():
            return action()
    except IntegrityError as exc:
        if is_unique(exc):
            raise conflict(detail, code) from exc
        raise
