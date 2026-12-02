from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.calculation.public import (
    get_gpa_summary_for_dashboard,
    get_graduation_assessment_for_dashboard,
)
from app.modules.dashboard.schemas import DashboardSummaryOut
from app.modules.planner.public import get_study_plans_for_dashboard
from app.modules.profile.public import get_student_profile_snapshot
from app.modules.timetable.public import get_timetable_snapshot


def compose_student_dashboard(db: Session, student_id: str) -> DashboardSummaryOut:
    profile = get_student_profile_snapshot(db, student_id)
    gpa = get_gpa_summary_for_dashboard(db, student_id)
    graduation = get_graduation_assessment_for_dashboard(
        db, student_id, curriculum_version_id=profile.curriculum_version_id
    )
    timetable = get_timetable_snapshot(db, student_id)
    study_plans = get_study_plans_for_dashboard(db, student_id)
    return DashboardSummaryOut(
        profile=profile,  # type: ignore[arg-type]
        gpa=gpa,
        graduation=graduation,
        timetable=timetable,
        study_plans=study_plans,  # type: ignore[arg-type]
    )
