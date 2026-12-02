from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.planner.service import list_study_plans


def get_study_plans_for_dashboard(db: Session, student_id: str) -> list[dict[str, object]]:
    return list_study_plans(db, student_id)
