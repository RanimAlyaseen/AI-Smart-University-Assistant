"""M2 public interface (Blueprint 4): `get_profile`, `get_pinned_curriculum_version_id`."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.profile.service import get_profile, pinned_curriculum_version_id


def get_pinned_curriculum_version_id(db: Session, student_id: str) -> str | None:
    return pinned_curriculum_version_id(db, student_id)


__all__ = ["get_pinned_curriculum_version_id", "get_profile"]
