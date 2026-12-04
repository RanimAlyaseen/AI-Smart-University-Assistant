"""M2 persistence: `student_profile` (schema.sql M2)."""

from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

_COLS = (
    "student_id::text AS student_id, display_name, curriculum_version_id::text AS "
    "curriculum_version_id, weekly_study_hours_target, updated_at, row_version"
)


def ensure_profile(db: Session, student_id: str) -> None:
    db.execute(
        text(
            "INSERT INTO student_profile (student_id) VALUES (:sid) "
            "ON CONFLICT (student_id) DO NOTHING"
        ),
        {"sid": student_id},
    )


def get_profile(db: Session, student_id: str) -> dict[str, Any] | None:
    row = (
        db.execute(
            text(f"SELECT {_COLS} FROM student_profile WHERE student_id = :sid"),
            {"sid": student_id},
        )
        .mappings()
        .first()
    )
    return dict(row) if row else None


def update_profile(db: Session, student_id: str, expected: int, values: dict[str, Any]) -> None:
    db.execute(
        text(
            "UPDATE student_profile SET display_name = :display_name, "
            "curriculum_version_id = CAST(:curriculum_version_id AS uuid), "
            "weekly_study_hours_target = :weekly_study_hours_target "
            "WHERE student_id = :sid AND row_version = :v"
        ),
        {**values, "sid": student_id, "v": expected},
    )
