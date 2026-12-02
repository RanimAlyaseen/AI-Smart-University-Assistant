from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel


class GpaSummaryOut(BaseModel):
    student_id: str
    gpa: Decimal | None
    included_ects: Decimal
    earned_ects: Decimal
    pending_attempts_count: int
    unresolved_grades_count: int
    completeness_status: str


class GraduationAssessmentOut(BaseModel):
    student_id: str
    curriculum_version_id: str | None
    earned_ects: Decimal
    required_total_ects: Decimal | None
    gpa: Decimal | None
    graduation_status: str
    reasons: list[str]
