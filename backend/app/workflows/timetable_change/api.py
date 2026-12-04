"""W1 routes: POST /me/timetable/slots, PATCH and DELETE /me/timetable/slots/{slotId}."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response

from app.contract.models import SlotWriteResult, TimetableSlotWrite
from app.core.db import DbSession
from app.core.etag import IfMatch, required_version, set_etag
from app.modules.identity.public import Principal, require_student
from app.workflows.timetable_change import service

router = APIRouter(prefix="/me/timetable", tags=["M4 Timetable"])
Student = Annotated[Principal, Depends(require_student)]


@router.post("/slots", status_code=201, response_model=SlotWriteResult)
def create_slot(
    body: TimetableSlotWrite, response: Response, student: Student, db: DbSession
) -> dict:
    result = service.create_slot(db, student.student_id, body.model_dump(mode="json"))
    set_etag(response, result["slot"]["row_version"])
    return result


@router.patch("/slots/{slotId}", response_model=SlotWriteResult)
def update_slot(
    slotId: UUID,  # noqa: N803
    body: TimetableSlotWrite,
    response: Response,
    if_match: IfMatch,
    student: Student,
    db: DbSession,
) -> dict:
    expected = required_version(if_match)
    result = service.update_slot(
        db, student.student_id, str(slotId), expected, body.model_dump(mode="json")
    )
    set_etag(response, result["slot"]["row_version"])
    return result


@router.delete("/slots/{slotId}", status_code=204, response_class=Response)
def delete_slot(
    slotId: UUID,
    if_match: IfMatch,
    student: Student,
    db: DbSession,  # noqa: N803
) -> Response:
    service.remove_slot(db, student.student_id, str(slotId), required_version(if_match))
    return Response(status_code=204)
