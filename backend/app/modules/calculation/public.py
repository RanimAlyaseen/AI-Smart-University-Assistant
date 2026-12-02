from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.calculation.schemas import GpaSummaryOut, GraduationAssessmentOut
from app.modules.calculation.service import calculate_student_gpa, evaluate_student_graduation


def get_gpa_summary_for_dashboard(db: Session, student_id: str) -> GpaSummaryOut:
    return calculate_student_gpa(db, student_id)


def get_graduation_assessment_for_dashboard(
    db: Session,
    student_id: str,
    curriculum_version_id: str | None = None,
) -> GraduationAssessmentOut:
    return evaluate_student_graduation(db, student_id, curriculum_version_id=curriculum_version_id)
