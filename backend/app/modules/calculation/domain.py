from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal


@dataclass(frozen=True)
class AttemptInput:
    grade_state: str | None
    letter_grade: str | None
    ects: Decimal


@dataclass(frozen=True)
class GradeRuleInput:
    letter_code: str
    coefficient: Decimal | None
    earned_credit: str | None
    earned_credit_status: str | None
    gpa_inclusion: str | None
    gpa_inclusion_status: str | None


@dataclass(frozen=True)
class GpaComputationResult:
    gpa: Decimal | None
    included_ects: Decimal
    earned_ects: Decimal
    pending_attempts_count: int
    unresolved_grades_count: int
    completeness_status: str


def compute_gpa_from_attempts(
    attempts_by_record: list[list[AttemptInput]],
    grade_rules: dict[str, GradeRuleInput],
) -> GpaComputationResult:
    weighted_points = Decimal("0.00")
    included_ects = Decimal("0.0")
    earned_ects = Decimal("0.0")
    pending_count = 0
    unresolved_count = 0

    for attempts in attempts_by_record:
        graded_attempts = [a for a in attempts if a.grade_state == "graded"]
        pending_count += sum(1 for a in attempts if a.grade_state == "pending")
        effective_attempt = graded_attempts[-1] if graded_attempts else None
        if effective_attempt is None:
            continue

        letter = effective_attempt.letter_grade
        rule = grade_rules.get(letter) if letter else None
        if rule is None:
            unresolved_count += 1
            continue

        if rule.earned_credit == "eligible" and rule.earned_credit_status == "verified":
            earned_ects += effective_attempt.ects

        if (
            rule.gpa_inclusion == "included"
            and rule.gpa_inclusion_status == "verified"
            and rule.coefficient is not None
        ):
            weighted_points += rule.coefficient * effective_attempt.ects
            included_ects += effective_attempt.ects
        elif rule.gpa_inclusion_status != "verified":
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

    return GpaComputationResult(
        gpa=gpa_value,
        included_ects=included_ects,
        earned_ects=earned_ects,
        pending_attempts_count=pending_count,
        unresolved_grades_count=unresolved_count,
        completeness_status=completeness,
    )
