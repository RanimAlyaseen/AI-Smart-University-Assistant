from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class DashboardProfileSummary(BaseModel):
    student_id: str
    display_name: str | None = None
    curriculum_version_id: str | None = None
    weekly_study_hours_target: int | None = None
    row_version: int = 1


class DashboardSummaryOut(BaseModel):
    profile: DashboardProfileSummary
    gpa: Any
    graduation: Any
    timetable: Any
    study_plans: list[Any]
