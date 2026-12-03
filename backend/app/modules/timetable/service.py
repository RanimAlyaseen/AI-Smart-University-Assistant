from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.http_contract import ProblemDetailError
from app.core.student_lock import acquire_student_lock
from app.modules.records.public import get_student_records_for_calculation
from app.modules.timetable.models import TimetableSlot
from app.modules.timetable.schemas import (
    TimetableConflictOut,
    TimetableSlotCreateIn,
    TimetableViewOut,
)


def _detect_conflicts(slots: list[TimetableSlot]) -> list[TimetableConflictOut]:
    conflicts: list[TimetableConflictOut] = []
    for i in range(len(slots)):
        for j in range(i + 1, len(slots)):
            a, b = slots[i], slots[j]
            if a.day_of_week != b.day_of_week:
                continue
            if a.start_time < b.end_time and b.start_time < a.end_time:
                conflicts.append(
                    TimetableConflictOut(
                        slot_a_id=a.id,
                        slot_b_id=b.id,
                        day_of_week=a.day_of_week,
                    )
                )
    return conflicts


def get_student_timetable(
    db: Session, student_id: str, academic_period_id: str | None = None
) -> TimetableViewOut:
    stmt = select(TimetableSlot).where(TimetableSlot.student_id == student_id)
    if academic_period_id is not None:
        stmt = stmt.where(TimetableSlot.academic_period_id == academic_period_id)
    stmt = stmt.order_by(TimetableSlot.day_of_week, TimetableSlot.start_time)
    slots = list(db.scalars(stmt).all())
    return TimetableViewOut(
        student_id=student_id,
        academic_period_id=academic_period_id,
        slots=slots,
        conflicts=_detect_conflicts(slots),
    )


def create_timetable_slot(
    db: Session, student_id: str, payload: TimetableSlotCreateIn
) -> TimetableSlot:
    with acquire_student_lock(db, student_id):
        owned_records = get_student_records_for_calculation(db, student_id)
        owned_ids = {str(r.get("id") or r.get("course_record_id") or "") for r in owned_records}
        if payload.course_record_id not in owned_ids:
            raise ProblemDetailError(
                status=404,
                title="Not Found",
                detail="Course record is missing or not owned by student.",
                code="INVALID_COURSE_RECORD",
            )

        duplicate = db.scalar(
            select(TimetableSlot).where(
                TimetableSlot.student_id == student_id,
                TimetableSlot.course_record_id == payload.course_record_id,
                TimetableSlot.academic_period_id == payload.academic_period_id,
                TimetableSlot.day_of_week == payload.day_of_week,
                TimetableSlot.start_time == payload.start_time,
            )
        )
        if duplicate is not None:
            raise ProblemDetailError(
                status=409,
                title="Conflict",
                detail="Duplicate timetable slot already exists for this course and start time.",
                code="DUPLICATE_TIMETABLE_SLOT",
            )

        slot = TimetableSlot(
            student_id=student_id,
            course_record_id=payload.course_record_id,
            academic_period_id=payload.academic_period_id,
            day_of_week=payload.day_of_week,
            start_time=payload.start_time,
            end_time=payload.end_time,
        )
        db.add(slot)
        db.flush()
        return slot


def delete_timetable_slot(db: Session, student_id: str, slot_id: str) -> None:
    with acquire_student_lock(db, student_id):
        slot = db.get(TimetableSlot, slot_id)
        if slot is None:
            raise ProblemDetailError(
                status=404,
                title="Not Found",
                detail=f"Timetable slot '{slot_id}' was not found.",
                code="TIMETABLE_SLOT_NOT_FOUND",
            )
        if slot.student_id != student_id:
            raise ProblemDetailError(
                status=403,
                title="Forbidden",
                detail="You cannot delete another student's timetable slot.",
                code="OWNERSHIP_VIOLATION",
            )
        db.delete(slot)
        db.flush()
