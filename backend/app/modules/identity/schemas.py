"""M1 API schemas (openapi.yaml 0.2.2) and the principal passed to other modules."""

from __future__ import annotations

from dataclasses import dataclass

from app.contract.models import LoginRequest, SessionInfo, UserSummary

__all__ = ["LoginRequest", "Principal", "SessionInfo", "UserSummary"]


@dataclass(frozen=True)
class Principal:
    """The authenticated caller. `user_id` is also the student_id for students."""

    user_id: str
    role: str
    email: str
    is_synthetic: bool
    session_id: str
    csrf_token_hash: bytes
    idle_expires_at: object
    absolute_expires_at: object

    @property
    def student_id(self) -> str:
        return self.user_id
