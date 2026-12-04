"""M11 Dashboard (FR-16, PA-01): read-only composition through M3, M4, M6 and M10 public
interfaces. Rewritten from the PR #3 version, which returned a non-contract shape."""

from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.modules.calculation.public import get_cumulative_gpa, get_graduation_assessment
from app.modules.planner.public import next_sessions
from app.modules.records.public import list_course_records
from app.modules.timetable.public import conflict_count, current_period

ADVISORY = {
    "is_advisory": True,
    "notice": "Advisory estimate. Not an official university record or decision.",
}
_PERIOD_FIELDS = (
    "id",
    "academic_year",
    "term",
    "start_date",
    "end_date",
    "dates_are_synthetic",
    "row_version",
)


def _current_courses(db: Session, student_id: str, period_id: str) -> list[dict[str, Any]]:
    out = []
    for record in list_course_records(db, student_id, period_id):
        attempt = next(
            (a for a in record["attempts"] if str(a["academic_period_id"]) == period_id), None
        )
        if attempt is None:
            continue
        out.append(
            {
                "course_record_id": record["id"],
                "course_code": record["course_code"],
                "course_title": record["course_title"],
                "grade_state": attempt["grade_state"],
                "letter_grade": attempt["letter_grade"],
            }
        )
    return sorted(out, key=lambda c: c["course_code"])


def dashboard(db: Session, student_id: str, today: date) -> dict[str, Any]:
    period = current_period(db, today)
    period_id = str(period["id"]) if period else None
    graduation = get_graduation_assessment(db, student_id)
    progress = graduation["credit_progress"]
    return {
        "current_period": {k: period[k] for k in _PERIOD_FIELDS} if period else None,
        "current_courses": _current_courses(db, student_id, period_id) if period_id else [],
        "cumulative_gpa": get_cumulative_gpa(db, student_id),
        "timetable_conflict_count": conflict_count(db, student_id, period_id)
        if period_id
        else None,
        "graduation": {
            "status": graduation["status"],
            "credit_percent": progress["percent"] if progress else None,
            "outstanding_count": graduation["outstanding_count"],
            "unresolved_count": graduation["unresolved_count"],
        },
        "next_study_sessions": next_sessions(db, student_id, today, 5),
        "advisory": ADVISORY,
    }
