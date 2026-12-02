from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.auth_deps import AuthenticatedActor, get_student_actor
from app.modules.dashboard.schemas import DashboardSummaryOut
from app.modules.dashboard.service import compose_student_dashboard
from app.modules.reference.api import get_db

router = APIRouter(prefix="/me/dashboard", tags=["dashboard"])

StudentActor = Annotated[AuthenticatedActor, Depends(get_student_actor)]
DbSession = Annotated[Session, Depends(get_db)]


@router.get("", response_model=DashboardSummaryOut)
def route_get_dashboard(actor: StudentActor, db: DbSession) -> DashboardSummaryOut:
    return compose_student_dashboard(db, actor.user_id)
