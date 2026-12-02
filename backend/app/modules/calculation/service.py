from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.orm import Session

from app.modules.calculation.schemas import GpaSummaryOut, GraduationAssessmentOut
from app.modules.records.public import get_student_records_for_calculation
from app.modules.reference.public import (
    get_active_grade_definitions,
    get_courses_for_curriculum_version,
    get_published_curricula_for_consumers,
)


def calculate_student_gpa(db: Session, student_id: str) -> GpaSummaryOut:
    records = get_student_records_for_calculation(db, student_id)
    try:
        grade_defs = {g.letter_code: g for g in get_active_grade_definitions(db)}
    except Exception:
        grade_defs = {}

    weighted_points = Decimal("0.00")
    included_ects = Decimal("0.0")
    earned_ects = Decimal("0.0")
    pending_count = 0
    unresolved_count = 0

    for rec in records:
        attempts = list(rec.get("attempts") or [])  # type: ignore[arg-type]
        graded_attempts = [a for a in attempts if getattr(a, "grade_state", None) == "graded"]
        pending_count += sum(1 for a in attempts if getattr(a, "grade_state", None) == "pending")
        effective_attempt = graded_attempts[-1] if graded_attempts else None
        if effective_attempt is None:
            continue

        letter = getattr(effective_attempt, "letter_grade", None)
        ects = Decimal(str(getattr(effective_attempt, "ects", 0)))
        grade_def = grade_defs.get(str(letter)) if letter else None

        if grade_def is None:
            unresolved_count += 1
            continue

        if grade_def.earned_credit == "eligible" and grade_def.earned_credit_status == "verified":
            earned_ects += ects

        if (
            grade_def.gpa_inclusion == "included"
            and grade_def.gpa_inclusion_status == "verified"
            and grade_def.coefficient is not None
        ):
            weighted_points += Decimal(str(grade_def.coefficient)) * ects
            included_ects += ects
        elif grade_def.gpa_inclusion_status != "verified":
            unresolved_count += 1

    gpa_value: Decimal | None = None
    if included_ects > Decimal("0.0"):
        raw_gpa = weighted_points / included_ects
        gpa_value = raw_gpa.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    if unresolved_count > 0 or pending_count > 0:
        completeness = "partial_or_unresolved"
    elif gpa_value is None:
        completeness = "no_graded_credits"
    else:
        completeness = "complete"

    return GpaSummaryOut(
        student_id=student_id,
        gpa=gpa_value,
        included_ects=included_ects,
        earned_ects=earned_ects,
        pending_attempts_count=pending_count,
        unresolved_grades_count=unresolved_count,
        completeness_status=completeness,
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
