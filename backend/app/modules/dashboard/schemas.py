from __future__ import annotations

from pydantic import BaseModel

from app.modules.calculation.schemas import GpaSummaryOut, GraduationAssessmentOut
from app.modules.planner.schemas import StudyPlanOut
from app.modules.profile.schemas import StudentProfileOut
from app.modules.timetable.schemas import TimetableViewOut


class DashboardSummaryOut(BaseModel):
    profile: StudentProfileOut
    gpa: GpaSummaryOut
    graduation: GraduationAssessmentOut
    timetable: TimetableViewOut
    study_plans: list[StudyPlanOut]
