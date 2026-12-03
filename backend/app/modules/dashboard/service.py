from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.calculation.public import (
    get_gpa_summary_for_dashboard,
    get_graduation_assessment_for_dashboard,
)
from app.modules.dashboard.schemas import DashboardProfileSummary, DashboardSummaryOut
from app.modules.planner.public import get_study_plans_for_dashboard
from app.modules.timetable.public import get_timetable_snapshot


def compose_student_dashboard(db: Session, student_id: str) -> DashboardSummaryOut:
    gpa = get_gpa_summary_for_dashboard(db, student_id)
    graduation = get_graduation_assessment_for_dashboard(db, student_id)
    timetable = get_timetable_snapshot(db, student_id)
    study_plans = get_study_plans_for_dashboard(db, student_id)
    return DashboardSummaryOut(
        profile=DashboardProfileSummary(student_id=student_id),
        gpa=gpa,
        graduation=graduation,
        timetable=timetable,
        study_plans=study_plans,  # type: ignore[arg-type]
    )
