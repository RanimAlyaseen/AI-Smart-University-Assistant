"""M1 public interface: the principal, role guards and the admin CLI functions.

Every other module authenticates through `require_student` / `require_admin` (or
`current_principal`). There is no header-based identity: the only credential is the
server-side session behind the `sua_session` cookie (Blueprint 9, ADR-005).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Request

from app.core.config import get_settings
from app.core.db import DbSession
from app.core.http_contract import problem
from app.modules.audit.public import record_event_autonomous
from app.modules.identity.schemas import Principal
from app.modules.identity.service import (
    create_user,
    csrf_valid,
    disable_user,
    reset_password,
    resolve_session,
)

SESSION_COOKIE = "sua_session"
CSRF_COOKIE = "sua_csrf"
CSRF_HEADER = "X-CSRF-Token"
UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})

__all__ = [
    "CSRF_COOKIE",
    "SESSION_COOKIE",
    "Principal",
    "create_user",
    "current_principal",
    "disable_user",
    "require_admin",
    "require_role",
    "require_student",
    "reset_password",
]


def current_principal(request: Request, db: DbSession) -> Principal:
    """401 when there is no live session; 403 CSRF_FAILED for an unsafe method without the
    session's CSRF token. Expiry is decided only here (via the service)."""
    resolution = resolve_session(db, request.cookies.get(SESSION_COOKIE), get_settings())
    if resolution.state == "expired":
        record_event_autonomous("session_expired", "rejected", detail_code="idle_or_absolute")
        raise problem(401, "SESSION_EXPIRED", "Your session has expired. Sign in again.")
    if resolution.state != "active" or resolution.principal is None:
        raise problem(401, "UNAUTHENTICATED", "Sign in to continue.")
    principal = resolution.principal
    if request.method in UNSAFE_METHODS and not csrf_valid(
        principal, request.headers.get(CSRF_HEADER)
    ):
        record_event_autonomous(
            "access_denied",
            "rejected",
            actor_user_id=principal.user_id,
            target_type="resource",
            detail_code="csrf_failed",
        )
        raise problem(403, "CSRF_FAILED", "The CSRF token is missing or does not match.")
    return principal


def require_role(*roles: str) -> Callable[..., Principal]:
    allowed = frozenset(roles)

    def dependency(principal: Annotated[Principal, Depends(current_principal)]) -> Principal:
        if principal.role not in allowed:
            record_event_autonomous(
                "access_denied",
                "rejected",
                actor_user_id=principal.user_id,
                target_type="resource",
                detail_code="role_not_allowed",
            )
            raise problem(403, "FORBIDDEN", "Your role is not allowed to use this operation.")
        return principal

    return dependency


require_student = require_role("student")
require_admin = require_role("admin")
require_any_user = require_role("student", "admin")
