from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.http_contract import ProblemDetailError
from app.core.student_lock import acquire_student_lock
from app.modules.profile.models import StudentProfile
from app.modules.profile.schemas import StudentProfileUpdateIn
from app.modules.reference.public import get_published_curricula_for_consumers


def get_or_create_profile(db: Session, student_id: str) -> StudentProfile:
    profile = db.get(StudentProfile, student_id)
    if profile is None:
        profile = StudentProfile(
            student_id=student_id,
            display_name=None,
            curriculum_version_id=None,
            weekly_study_hours_target=None,
        )
        db.add(profile)
        db.flush()
    return profile


def update_profile(
    db: Session,
    student_id: str,
    payload: StudentProfileUpdateIn,
    if_match_version: int | None = None,
) -> StudentProfile:
    with acquire_student_lock(db, student_id):
        profile = get_or_create_profile(db, student_id)
        required_version = (
            if_match_version if if_match_version is not None else payload.expected_row_version
        )
        if required_version is not None and required_version != profile.row_version:
            raise ProblemDetailError(
                status=409,
                title="Conflict",
                detail=(
                    f"Profile version conflict: expected {required_version}, "
                    f"current is {profile.row_version}."
                ),
                code="OPTIMISTIC_LOCK_CONFLICT",
            )

        if payload.curriculum_version_id is not None:
            published_ids = {
                v.id for v in get_published_curricula_for_consumers(db)
            }
            if payload.curriculum_version_id not in published_ids:
                raise ProblemDetailError(
                    status=422,
                    title="Unprocessable Entity",
                    detail=(
                        f"Curriculum version '{payload.curriculum_version_id}' is not "
                        "a published curriculum version."
                    ),
                    code="CURRICULUM_NOT_PUBLISHED",
                )
            profile.curriculum_version_id = payload.curriculum_version_id

        if payload.display_name is not None:
            profile.display_name = payload.display_name
        if payload.weekly_study_hours_target is not None:
            profile.weekly_study_hours_target = payload.weekly_study_hours_target

        profile.row_version += 1
        db.flush()
        return profile
