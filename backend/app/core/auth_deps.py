from __future__ import annotations

from dataclasses import dataclass

from fastapi import Header

from app.core.http_contract import ProblemDetailError


@dataclass(frozen=True)
class AuthenticatedActor:
    user_id: str
    role: str


def get_current_actor(
    x_actor_id: str | None = Header(default=None),
    x_actor_role: str = Header(default="student"),
) -> AuthenticatedActor:
    """Placeholder actor dependency until M1 Identity & Session replaces header auth."""
    if not x_actor_id:
        raise ProblemDetailError(
            status=401,
            title="Unauthorized",
            detail="Authentication credentials are required.",
            code="UNAUTHENTICATED",
        )
    return AuthenticatedActor(user_id=x_actor_id, role=x_actor_role)


def get_student_actor(
    x_actor_id: str | None = Header(default=None),
    x_actor_role: str = Header(default="student"),
) -> AuthenticatedActor:
    """Resolve current student/user actor until M1 session/RBAC enforcement is wired."""
    return get_current_actor(x_actor_id=x_actor_id, x_actor_role=x_actor_role)


def require_admin_actor(
    x_actor_id: str | None = Header(default=None),
    x_actor_role: str = Header(default="admin"),
) -> AuthenticatedActor:
    """Placeholder admin guard until M1 session/RBAC enforcement is wired."""
    actor = get_current_actor(x_actor_id=x_actor_id, x_actor_role=x_actor_role)
    if actor.role not in {"admin", "academic_admin"}:
        raise ProblemDetailError(
            status=403,
            title="Forbidden",
            detail="Administrative privileges are required for this action.",
            code="FORBIDDEN",
        )
    return actor
