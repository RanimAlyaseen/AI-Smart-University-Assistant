from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session

from app.core.auth_deps import AuthenticatedActor, get_student_actor
from app.modules.profile.schemas import StudentProfileOut, StudentProfileUpdateIn
from app.modules.profile.service import get_or_create_profile, update_profile
from app.modules.reference.api import get_db

router = APIRouter(prefix="/me/profile", tags=["profile"])

StudentActor = Annotated[AuthenticatedActor, Depends(get_student_actor)]
DbSession = Annotated[Session, Depends(get_db)]


def _parse_if_match(if_match: str | None) -> int | None:
    if not if_match:
        return None
    cleaned = if_match.strip().strip('"')
    if cleaned.startswith("W/"):
        cleaned = cleaned[2:].strip().strip('"')
    return int(cleaned) if cleaned.isdigit() else None


@router.get("", response_model=StudentProfileOut)
def route_get_my_profile(actor: StudentActor, db: DbSession) -> StudentProfileOut:
    profile = get_or_create_profile(db, actor.user_id)
    return StudentProfileOut.model_validate(profile)


@router.put("", response_model=StudentProfileOut)
def route_update_my_profile(
    payload: StudentProfileUpdateIn,
    actor: StudentActor,
    db: DbSession,
    if_match: Annotated[str | None, Header(alias="If-Match")] = None,
) -> StudentProfileOut:
    profile = update_profile(
        db,
        student_id=actor.user_id,
        payload=payload,
        if_match_version=_parse_if_match(if_match),
    )
    return StudentProfileOut.model_validate(profile)
