from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.profile.models import StudentProfile
from app.modules.profile.service import get_or_create_profile


def get_student_profile_snapshot(db: Session, student_id: str) -> StudentProfile:
    return get_or_create_profile(db, student_id)
