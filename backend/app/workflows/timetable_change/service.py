from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.student_lock import acquire_student_lock
from app.modules.planner.public import get_study_plans_for_dashboard
from app.modules.planner.schemas import StudySessionOut
from app.modules.timetable.public import get_timetable_snapshot
from app.modules.timetable.schemas import TimetableConflictOut, TimetableSlotCreateIn, TimetableSlotOut
from app.modules.timetable.service import create_timetable_slot


def apply_timetable_slot_change(
    db: Session,
    student_id: str,
    payload: TimetableSlotCreateIn,
) -> dict[str, object]:
    """Coordinate a timetable slot addition and report affected study sessions."""
    with acquire_student_lock(db, student_id):
        created_slot = create_timetable_slot(db, student_id, payload)
        timetable = get_timetable_snapshot(
            db, student_id, academic_period_id=payload.academic_period_id
        )
        plans = get_study_plans_for_dashboard(db, student_id)

        overlapping_sessions: list[StudySessionOut] = []
        for plan in plans:
            if plan.get("academic_period_id") != payload.academic_period_id:
                continue
            for session in plan.get("sessions") or []:  # type: ignore[attr-defined]
                iso_day = getattr(session, "session_date").isoweekday()
                if iso_day != payload.day_of_week:
                    continue
                s_start = getattr(session, "start_time")
                s_end = getattr(session, "end_time")
                if s_start < payload.end_time and payload.start_time < s_end:
                    overlapping_sessions.append(StudySessionOut.model_validate(session))

        conflicts: list[TimetableConflictOut] = list(timetable.conflicts)
        return {
            "slot": TimetableSlotOut.model_validate(created_slot),
            "timetable_conflicts": conflicts,
            "affected_study_sessions": overlapping_sessions,
        }
