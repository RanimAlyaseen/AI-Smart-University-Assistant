"""M6 routes: GET /me/gpa and GET /me/graduation-assessment."""

from __future__ import annotations

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.contract.models import GpaResult, GraduationAssessment
from app.core.db import DbSession
from app.modules.calculation import service
from app.modules.identity.public import Principal, require_student

router = APIRouter(prefix="/me", tags=["M6 Academic Calculation"])
Student = Annotated[Principal, Depends(require_student)]


@router.get("/gpa", response_model=GpaResult, response_model_exclude_unset=True)
def get_gpa(
    student: Student,
    db: DbSession,
    scope: Annotated[Literal["cumulative", "semester"], Query()],
    period_id: Annotated[UUID | None, Query(alias="periodId")] = None,
) -> dict:
    return service.get_gpa(db, student.student_id, scope, str(period_id) if period_id else None)


@router.get("/graduation-assessment", response_model=GraduationAssessment)
def get_graduation_assessment(student: Student, db: DbSession) -> dict:
    return service.graduation_assessment(db, student.student_id)
