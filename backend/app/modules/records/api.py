from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Header, Response, status
from sqlalchemy.orm import Session

from app.core.auth_deps import AuthenticatedActor, get_student_actor
from app.modules.records.schemas import (
    AttemptCreateIn,
    AttemptOut,
    AttemptUpdateIn,
    CourseRecordCreateIn,
    CourseRecordOut,
)
from app.modules.records.service import (
    add_attempt_to_record,
    create_course_record,
    delete_course_record,
    get_owned_course_record,
    list_student_course_records,
    update_attempt,
)
from app.modules.reference.api import get_db

router = APIRouter(tags=["records"])

StudentActor = Annotated[AuthenticatedActor, Depends(get_student_actor)]
DbSession = Annotated[Session, Depends(get_db)]


def _parse_if_match(if_match: str | None) -> int | None:
    if not if_match:
        return None
    cleaned = if_match.strip().strip('"')
    if cleaned.startswith("W/"):
        cleaned = cleaned[2:].strip().strip('"')
    return int(cleaned) if cleaned.isdigit() else None


@router.get("/me/course-records", response_model=list[CourseRecordOut])
def route_list_course_records(
    actor: StudentActor,
    db: DbSession,
    academic_period_id: str | None = None,
) -> list[CourseRecordOut]:
    rows = list_student_course_records(db, actor.user_id, academic_period_id=academic_period_id)
    return [CourseRecordOut.model_validate(item) for item in rows]


@router.post(
    "/me/course-records",
    response_model=CourseRecordOut,
    status_code=status.HTTP_201_CREATED,
)
def route_create_course_record(
    payload: CourseRecordCreateIn,
    actor: StudentActor,
    db: DbSession,
) -> CourseRecordOut:
    row = create_course_record(db, actor.user_id, payload)
    return CourseRecordOut.model_validate(row)


@router.get("/me/course-records/{record_id}", response_model=CourseRecordOut)
def route_get_course_record(
    record_id: str,
    actor: StudentActor,
    db: DbSession,
) -> CourseRecordOut:
    record = get_owned_course_record(db, actor.user_id, record_id)
    return CourseRecordOut.model_validate(record)


@router.delete("/me/course-records/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def route_delete_course_record(
    record_id: str,
    actor: StudentActor,
    db: DbSession,
) -> Response:
    delete_course_record(db, actor.user_id, record_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/me/course-records/{record_id}/attempts",
    response_model=AttemptOut,
    status_code=status.HTTP_201_CREATED,
)
def route_add_attempt(
    record_id: str,
    payload: AttemptCreateIn,
    actor: StudentActor,
    db: DbSession,
    if_match: Annotated[str | None, Header(alias="If-Match")] = None,
) -> AttemptOut:
    attempt = add_attempt_to_record(
        db,
        student_id=actor.user_id,
        record_id=record_id,
        payload=payload,
        expected_record_version=_parse_if_match(if_match),
    )
    return AttemptOut.model_validate(attempt)


@router.patch("/me/attempts/{attempt_id}", response_model=AttemptOut)
def route_update_attempt(
    attempt_id: str,
    payload: AttemptUpdateIn,
    actor: StudentActor,
    db: DbSession,
) -> AttemptOut:
    attempt = update_attempt(db, actor.user_id, attempt_id, payload)
    return AttemptOut.model_validate(attempt)
