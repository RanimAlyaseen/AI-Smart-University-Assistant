from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.auth_deps import AuthenticatedActor, get_student_actor
from app.modules.planner.schemas import (
    StudyPlanCreateIn,
    StudyPlanOut,
    StudySessionCreateIn,
    StudySessionOut,
)
from app.modules.planner.service import (
    add_study_session,
    create_study_plan,
    list_study_plans,
    save_study_plan,
)
from app.modules.reference.api import get_db

router = APIRouter(prefix="/me/study-plans", tags=["planner"])

StudentActor = Annotated[AuthenticatedActor, Depends(get_student_actor)]
DbSession = Annotated[Session, Depends(get_db)]


@router.get("", response_model=list[StudyPlanOut])
def route_list_plans(actor: StudentActor, db: DbSession) -> list[StudyPlanOut]:
    return [StudyPlanOut.model_validate(item) for item in list_study_plans(db, actor.user_id)]


@router.post("", response_model=StudyPlanOut, status_code=status.HTTP_201_CREATED)
def route_create_plan(
    payload: StudyPlanCreateIn,
    actor: StudentActor,
    db: DbSession,
) -> StudyPlanOut:
    return StudyPlanOut.model_validate(create_study_plan(db, actor.user_id, payload))


@router.post(
    "/{plan_id}/sessions",
    response_model=StudySessionOut,
    status_code=status.HTTP_201_CREATED,
)
def route_add_session(
    plan_id: str,
    payload: StudySessionCreateIn,
    actor: StudentActor,
    db: DbSession,
) -> StudySessionOut:
    session = add_study_session(db, actor.user_id, plan_id, payload)
    return StudySessionOut.model_validate(session)


@router.post("/{plan_id}/save", response_model=StudyPlanOut)
def route_save_plan(plan_id: str, actor: StudentActor, db: DbSession) -> StudyPlanOut:
    return StudyPlanOut.model_validate(save_study_plan(db, actor.user_id, plan_id))
