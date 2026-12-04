"""M6 public interface for M11 (Blueprint 4)."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.modules.calculation import service as _service


def get_cumulative_gpa(db: Session, student_id: str) -> dict[str, Any]:
    """GpaResult (openapi shape) for scope = cumulative."""
    return _service.cumulative_gpa(db, student_id)


def get_graduation_assessment(db: Session, student_id: str) -> dict[str, Any]:
    """GraduationAssessment (openapi shape)."""
    return _service.graduation_assessment(db, student_id)
