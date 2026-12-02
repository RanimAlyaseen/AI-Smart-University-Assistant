from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.auth_deps import AuthenticatedActor, get_student_actor
from app.modules.reference.api import get_db
from app.modules.timetable.schemas import (
    TimetableSlotCreateIn,
    TimetableSlotOut,
    TimetableViewOut,
)
from app.modules.timetable.service import (
    create_timetable_slot,
    delete_timetable_slot,
    get_student_timetable,
)

router = APIRouter(prefix="/me/timetable", tags=["timetable"])

StudentActor = Annotated[AuthenticatedActor, Depends(get_student_actor)]
DbSession = Annotated[Session, Depends(get_db)]


@router.get("", response_model=TimetableViewOut)
def route_get_timetable(
    actor: StudentActor,
    db: DbSession,
    academic_period_id: str | None = None,
) -> TimetableViewOut:
    return get_student_timetable(db, actor.user_id, academic_period_id=academic_period_id)


@router.post("/slots", response_model=TimetableSlotOut, status_code=status.HTTP_201_CREATED)
def route_create_slot(
    payload: TimetableSlotCreateIn,
    actor: StudentActor,
    db: DbSession,
) -> TimetableSlotOut:
    slot = create_timetable_slot(db, actor.user_id, payload)
    return TimetableSlotOut.model_validate(slot)


@router.delete("/slots/{slot_id}", status_code=status.HTTP_204_NO_CONTENT)
def route_delete_slot(slot_id: str, actor: StudentActor, db: DbSession) -> Response:
    delete_timetable_slot(db, actor.user_id, slot_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
