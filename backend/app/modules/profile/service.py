"""M2 Student Profile service (Blueprint 4, BR-05: the profile pins one curriculum version)."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.core.concurrency import lock_for_write
from app.core.http_contract import problem
from app.core.student_lock import acquire_student_lock
from app.modules.profile import repository as repo
from app.modules.profile.domain import normalise_display_name
from app.modules.reference.public import get_curriculum, is_published_curriculum


def _view(db: Session, row: dict[str, Any]) -> dict[str, Any]:
    curriculum = None
    superseded = False
    if row["curriculum_version_id"]:
        summary = get_curriculum(db, row["curriculum_version_id"])
        if summary is not None:
            superseded = summary["status"] != "published"
            curriculum = {
                k: summary[k]
                for k in (
                    "reference",
                    "program_code",
                    "program_name",
                    "language",
                    "cohort_label",
                    "required_total_ects",
                    "min_graduation_gpa",
                )
            }
    return {
        "student_id": row["student_id"],
        "display_name": row["display_name"],
        "curriculum": curriculum,
        "curriculum_is_superseded": superseded,
        "weekly_study_hours_target": row["weekly_study_hours_target"],
        "updated_at": row["updated_at"],
        "row_version": row["row_version"],
    }


def get_profile(db: Session, student_id: str) -> dict[str, Any]:
    repo.ensure_profile(db, student_id)
    row = repo.get_profile(db, student_id)
    assert row is not None
    return _view(db, row)


def update_profile(
    db: Session, student_id: str, expected: int, changes: dict[str, Any]
) -> dict[str, Any]:
    """Serialised with M3 writes by the per-student lock, so a completion record and a
    curriculum re-pin cannot interleave (review BE-05)."""
    with acquire_student_lock(db, student_id):
        return _update_profile(db, student_id, expected, changes)


def _update_profile(
    db: Session, student_id: str, expected: int, changes: dict[str, Any]
) -> dict[str, Any]:
    repo.ensure_profile(db, student_id)
    row = lock_for_write(db, "student_profile", student_id, expected, id_column="student_id")
    values = {
        "display_name": row["display_name"],
        "curriculum_version_id": (
            str(row["curriculum_version_id"]) if row["curriculum_version_id"] else None
        ),
        "weekly_study_hours_target": row["weekly_study_hours_target"],
    }
    if "display_name" in changes:
        values["display_name"] = normalise_display_name(changes["display_name"])
    if "weekly_study_hours_target" in changes:
        values["weekly_study_hours_target"] = changes["weekly_study_hours_target"]
    if "curriculum_version_id" in changes:
        new = changes["curriculum_version_id"]
        new = str(new) if new is not None else None
        if new is not None and new != values["curriculum_version_id"]:
            if not is_published_curriculum(db, new):
                raise problem(
                    422,
                    "VALIDATION_FAILED",
                    "Choose a published curriculum version.",
                    errors=[
                        {
                            "field": "body.curriculum_version_id",
                            "code": "not_published",
                            "message": "Not a published curriculum version.",
                        }
                    ],
                )
        values["curriculum_version_id"] = new
    repo.update_profile(db, student_id, expected, values)
    updated = repo.get_profile(db, student_id)
    assert updated is not None
    return _view(db, updated)


def pinned_curriculum_version_id(db: Session, student_id: str) -> str | None:
    row = repo.get_profile(db, student_id)
    return row["curriculum_version_id"] if row else None
