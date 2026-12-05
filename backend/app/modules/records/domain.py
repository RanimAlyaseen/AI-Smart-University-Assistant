"""M3 rules without persistence (BDE-03, BDE-04, BDE-14)."""

from __future__ import annotations

COURSE_REQUIREMENT_TYPES = frozenset({"compulsory_course", "elective_group"})


def grade_consistent(grade_state: str, letter_grade: str | None) -> bool:
    """A graded attempt has a letter; a pending attempt has none (schema CHECK, BR-06)."""
    return (grade_state == "graded") == (letter_grade is not None)


def completion_consistent(status: str, completed_on: object) -> bool:
    return status != "completed" or completed_on is not None
