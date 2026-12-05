"""M4 route: GET /me/timetable (openapi.yaml 0.2.2). Slot writes are W1 operations."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.core.db import DbSession
from app.modules.identity.public import Principal, require_student
from app.modules.timetable import service
from app.modules.timetable.schemas import TimetableView

router = APIRouter(prefix="/me", tags=["M4 Timetable"])
Student = Annotated[Principal, Depends(require_student)]


@router.get("/timetable", response_model=TimetableView)
def get_timetable(periodId: UUID, student: Student, db: DbSession) -> dict:  # noqa: N803
    return service.get_timetable(db, student.student_id, str(periodId))
