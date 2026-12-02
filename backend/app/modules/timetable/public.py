from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.timetable.schemas import TimetableViewOut
from app.modules.timetable.service import get_student_timetable


def get_timetable_snapshot(
    db: Session, student_id: str, academic_period_id: str | None = None
) -> TimetableViewOut:
    return get_student_timetable(db, student_id, academic_period_id=academic_period_id)
