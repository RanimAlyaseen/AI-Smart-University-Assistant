from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.timetable.models import TimetableSlot
from app.modules.timetable.schemas import TimetableSlotCreateIn, TimetableViewOut
from app.modules.timetable.service import create_timetable_slot, get_student_timetable


def get_timetable_snapshot(
    db: Session, student_id: str, academic_period_id: str | None = None
) -> TimetableViewOut:
    return get_student_timetable(db, student_id, academic_period_id=academic_period_id)


def create_slot_for_workflow(
    db: Session, student_id: str, payload: TimetableSlotCreateIn
) -> TimetableSlot:
    return create_timetable_slot(db, student_id, payload)
