"""M3 public interface for M4, M6, M10 and M11 (read only)."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.modules.records import service as _service


def list_course_records(
    db: Session, student_id: str, period_id: str | None = None
) -> list[dict[str, Any]]:
    """CourseRecord views (openapi shape) of the student."""
    return _service.list_records(db, student_id, period_id)


def get_owned_course_record(db: Session, student_id: str, record_id: str) -> dict[str, Any] | None:
    """`id`, `course_code`, `course_title` of a record the student owns, else None."""
    return _service.owned_record(db, student_id, record_id)


def list_attempts_for_calculation(db: Session, student_id: str) -> list[dict[str, Any]]:
    """Every attempt with course_code, ects, grade_state, letter_grade, start_year and
    term_order (chronological order key)."""
    return _service.attempts_for_calculation(db, student_id)


def list_completion_records(db: Session, student_id: str) -> list[dict[str, Any]]:
    return _service.list_completions(db, student_id)
