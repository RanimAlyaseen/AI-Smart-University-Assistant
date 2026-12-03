from __future__ import annotations

from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.http_contract import ProblemDetailError
from app.modules.calculation.domain import (
    AttemptInput,
    GradeRuleInput,
    compute_gpa_from_attempts,
)
from app.modules.calculation.schemas import GpaSummaryOut, GraduationAssessmentOut
from app.modules.records.public import get_student_records_for_calculation
from app.modules.reference.public import (
    get_active_grade_definitions,
    get_courses_for_curriculum_version,
    get_published_curricula_for_consumers,
)


def calculate_student_gpa(db: Session, student_id: str) -> GpaSummaryOut:
    records = get_student_records_for_calculation(db, student_id)
    grade_rules: dict[str, GradeRuleInput] = {}
    try:
        active_grades = get_active_grade_definitions(db)
    except ProblemDetailError as exc:
        if exc.code != "GRADING_SCHEME_NOT_PUBLISHED":
            raise
        active_grades = []

    for g in active_grades:
        grade_rules[g.letter_code] = GradeRuleInput(
            letter_code=g.letter_code,
            coefficient=Decimal(str(g.coefficient)) if g.coefficient is not None else None,
            earned_credit=g.earned_credit,
            earned_credit_status=g.earned_credit_status,
            gpa_inclusion=g.gpa_inclusion,
            gpa_inclusion_status=g.gpa_inclusion_status,
        )

    attempts_by_record: list[list[AttemptInput]] = []
    for rec in records:
        raw_attempts = list(rec.get("attempts") or [])  # type: ignore[arg-type]
        attempts_by_record.append(
            [
                AttemptInput(
                    grade_state=getattr(a, "grade_state", None),
                    letter_grade=getattr(a, "letter_grade", None),
                    ects=Decimal(str(getattr(a, "ects", 0))),
                )
                for a in raw_attempts
            ]
        )

    result = compute_gpa_from_attempts(attempts_by_record, grade_rules)
    return GpaSummaryOut(
        student_id=student_id,
        gpa=result.gpa,
        included_ects=result.included_ects,
        earned_ects=result.earned_ects,
        pending_attempts_count=result.pending_attempts_count,
        unresolved_grades_count=result.unresolved_grades_count,
        completeness_status=result.completeness_status,
    )


def evaluate_student_graduation(
    db: Session,
    student_id: str,
    curriculum_version_id: str | None = None,
) -> GraduationAssessmentOut:
    gpa_summary = calculate_student_gpa(db, student_id)
    published_curricula = get_published_curricula_for_consumers(db)
    target_version_id = curriculum_version_id or (
        published_curricula[0].id if published_curricula else None
    )

    reasons: list[str] = []
    required_ects: Decimal | None = None

    if target_version_id is not None:
        courses = get_courses_for_curriculum_version(db, target_version_id)
        required_ects = sum(
            (Decimal(str(c.ects)) for c in courses),
            Decimal("0.0"),
        )
    else:
        reasons.append("No published curriculum version available for evaluation.")

    if gpa_summary.pending_attempts_count > 0:
        reasons.append(f"{gpa_summary.pending_attempts_count} course attempt(s) still pending.")
    if gpa_summary.unresolved_grades_count > 0:
        reasons.append(
            f"{gpa_summary.unresolved_grades_count} grade rule(s) unresolved or provisional."
        )

    if required_ects is not None and gpa_summary.earned_ects < required_ects:
        reasons.append(
            f"Earned ECTS ({gpa_summary.earned_ects}) below curriculum total ({required_ects})."
        )

    status = "unresolved_or_incomplete" if reasons else "eligible"

    return GraduationAssessmentOut(
        student_id=student_id,
        curriculum_version_id=target_version_id,
        earned_ects=gpa_summary.earned_ects,
        required_total_ects=required_ects,
        gpa=gpa_summary.gpa,
        graduation_status=status,
        reasons=reasons,
    )
