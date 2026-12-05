"""M11 route: GET /me/dashboard."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.contract.models import Dashboard
from app.core.clock import local_today
from app.core.db import DbSession
from app.modules.dashboard import service
from app.modules.identity.public import Principal, require_student

router = APIRouter(prefix="/me", tags=["M11 Dashboard"])
Student = Annotated[Principal, Depends(require_student)]


@router.get("/dashboard", response_model=Dashboard, response_model_exclude_unset=True)
def get_dashboard(student: Student, db: DbSession) -> dict:
    return service.dashboard(db, student.student_id, local_today())
