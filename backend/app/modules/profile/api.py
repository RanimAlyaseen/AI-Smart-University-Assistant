"""M2 routes: GET and PATCH /me/profile (openapi.yaml 0.2.2)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.core.db import DbSession
from app.core.etag import IfMatch, required_version, set_etag
from app.modules.identity.public import Principal, require_student
from app.modules.profile import service
from app.modules.profile.schemas import Profile, ProfileUpdate

router = APIRouter(prefix="/me", tags=["M2 Student Profile"])
Student = Annotated[Principal, Depends(require_student)]


@router.get("/profile", response_model=Profile)
def get_profile(response: Response, student: Student, db: DbSession) -> dict:
    view = service.get_profile(db, student.student_id)
    set_etag(response, view["row_version"])
    return view


@router.patch("/profile", response_model=Profile)
def update_profile(
    body: ProfileUpdate, response: Response, if_match: IfMatch, student: Student, db: DbSession
) -> dict:
    expected = required_version(if_match)
    view = service.update_profile(
        db, student.student_id, expected, body.model_dump(mode="json", exclude_unset=True)
    )
    set_etag(response, view["row_version"])
    return view
