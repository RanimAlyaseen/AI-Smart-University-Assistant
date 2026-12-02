from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.auth_deps import AuthenticatedActor, get_student_actor
from app.modules.calculation.schemas import GpaSummaryOut, GraduationAssessmentOut
from app.modules.calculation.service import calculate_student_gpa, evaluate_student_graduation
from app.modules.reference.api import get_db

router = APIRouter(prefix="/me", tags=["calculation"])

StudentActor = Annotated[AuthenticatedActor, Depends(get_student_actor)]
DbSession = Annotated[Session, Depends(get_db)]


@router.get("/gpa", response_model=GpaSummaryOut)
def route_get_my_gpa(actor: StudentActor, db: DbSession) -> GpaSummaryOut:
    return calculate_student_gpa(db, actor.user_id)


@router.get("/graduation", response_model=GraduationAssessmentOut)
def route_get_my_graduation(
    actor: StudentActor,
    db: DbSession,
    curriculum_version_id: str | None = None,
) -> GraduationAssessmentOut:
    return evaluate_student_graduation(
        db, actor.user_id, curriculum_version_id=curriculum_version_id
    )
