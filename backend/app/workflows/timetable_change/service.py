from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.core.student_lock import acquire_student_lock
from app.modules.planner.public import get_study_plans_for_dashboard
from app.modules.timetable.public import create_slot_for_workflow, get_timetable_snapshot


def apply_timetable_slot_change(
    db: Session,
    student_id: str,
    payload: Any,
) -> dict[str, Any]:
    """Coordinate a timetable slot addition and report affected study sessions."""
    with acquire_student_lock(db, student_id):
        created_slot = create_slot_for_workflow(db, student_id, payload)
        timetable = get_timetable_snapshot(
            db, student_id, academic_period_id=payload.academic_period_id
        )
        plans = get_study_plans_for_dashboard(db, student_id)

        overlapping_sessions: list[Any] = []
        for plan in plans:
            if plan.get("academic_period_id") != payload.academic_period_id:
                continue
            for session in plan.get("sessions") or []:
                iso_day = session.session_date.isoweekday()
                if iso_day != payload.day_of_week:
                    continue
                if session.start_time < payload.end_time and payload.start_time < session.end_time:
                    overlapping_sessions.append(session)

        return {
            "slot": created_slot,
            "timetable_conflicts": list(timetable.conflicts),
            "affected_study_sessions": overlapping_sessions,
        }
