from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.planner.schemas import StudySessionOut
from app.modules.planner.service import list_study_plans


def get_study_plans_for_dashboard(db: Session, student_id: str) -> list[dict[str, object]]:
    raw_plans = list_study_plans(db, student_id)
    serialized_plans: list[dict[str, object]] = []
    for plan in raw_plans:
        plan_copy = dict(plan)
        sessions = plan_copy.get("sessions") or []
        plan_copy["sessions"] = [
            StudySessionOut.model_validate(session)
            for session in sessions  # type: ignore[attr-defined]
        ]
        serialized_plans.append(plan_copy)
    return serialized_plans
