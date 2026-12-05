"""M5 public read interface for M2, M3, M4, M6, M7 and M10 (Blueprint 4, PA-09).

Only published (or, for a pinned curriculum, archived = superseded) reference data is exposed.
Callers receive plain dicts in the shapes of openapi.yaml schemas where one exists.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.modules.reference import repository as _repo
from app.modules.reference import service as _service


def list_academic_periods(db: Session) -> list[dict[str, Any]]:
    """Periods in chronological order, with `start_year` and `term_order`."""
    return _repo.list_periods(db)


def get_academic_period(db: Session, period_id: str) -> dict[str, Any] | None:
    """AcademicPeriod fields plus `start_year` and `term_order` for chronological ordering."""
    return _service.get_period(db, period_id)


def current_academic_period(db: Session, today: date) -> dict[str, Any] | None:
    return _service.current_period(db, today)


def get_curriculum(db: Session, version_id: str) -> dict[str, Any] | None:
    """CurriculumSummary plus `status` and verification statuses, or None if absent/draft."""
    row = _repo.curriculum_summary(db, version_id)
    if row is None or row["status"] not in ("published", "archived"):
        return None
    view = _service.curriculum_summary_view(row)
    view["status"] = row["status"]
    view["total_ects_status"] = row["total_ects_status"]
    view["min_gpa_status"] = row["min_gpa_status"]
    return view


def is_published_curriculum(db: Session, version_id: str) -> bool:
    row = _repo.curriculum_summary(db, version_id)
    return row is not None and row["status"] == "published"


def get_curriculum_content(db: Session, version_id: str) -> dict[str, Any] | None:
    """The full CurriculumContent document of a published or archived version."""
    if get_curriculum(db, version_id) is None:
        return None
    return _repo.read_content(db, version_id, "curriculum")


def curriculum_course_codes(db: Session, version_id: str) -> set[str]:
    return {r["course_code"] for r in _repo.curriculum_courses(db, version_id, None)}


def find_requirement(db: Session, version_id: str, requirement_code: str) -> dict[str, Any] | None:
    content = get_curriculum_content(db, version_id)
    if content is None:
        return None
    for req in content["requirements"]:
        if req["requirement_code"] == requirement_code:
            return req
    return None


def current_grading_scheme(db: Session) -> dict[str, Any] | None:
    """GradingSchemeView of the published grading scheme, or None."""
    return _service.current_grading_scheme(db)


def list_applicable_regulation_versions(
    db: Session, as_of: date, language: str
) -> list[dict[str, Any]]:
    """Published regulation versions in force on `as_of` in `language` (M7, Blueprint 7.1)."""
    return _repo.applicable_regulations(db, as_of, language)
