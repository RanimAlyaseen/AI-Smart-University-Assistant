"""M3 routes: course records, attempts and completion records (openapi.yaml 0.2.2)."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response

from app.core.db import DbSession
from app.core.etag import IfMatch, required_version, set_etag
from app.modules.identity.public import Principal, require_student
from app.modules.records import service
from app.modules.records.schemas import (
    CompletionRecord,
    CompletionRecordWrite,
    CourseAttempt,
    CourseAttemptWrite,
    CourseRecord,
    CourseRecordCreate,
    CourseRecordUpdate,
)

router = APIRouter(prefix="/me", tags=["M3 Academic Records"])
Student = Annotated[Principal, Depends(require_student)]


@router.get("/course-records", response_model=list[CourseRecord])
def list_course_records(
    student: Student,
    db: DbSession,
    periodId: UUID | None = None,  # noqa: N803
) -> list[dict]:
    return service.list_records(db, student.student_id, str(periodId) if periodId else None)


@router.post("/course-records", status_code=201, response_model=CourseRecord)
def create_course_record(
    body: CourseRecordCreate, response: Response, student: Student, db: DbSession
) -> dict:
    view = service.create_record(db, student.student_id, body.model_dump(mode="json"))
    set_etag(response, view["row_version"])
    return view


@router.get("/course-records/{recordId}", response_model=CourseRecord)
def get_course_record(
    recordId: UUID,
    response: Response,
    student: Student,
    db: DbSession,  # noqa: N803
) -> dict:
    view = service.get_record(db, student.student_id, str(recordId))
    set_etag(response, view["row_version"])
    return view


@router.patch("/course-records/{recordId}", response_model=CourseRecord)
def update_course_record(
    recordId: UUID,  # noqa: N803
    body: CourseRecordUpdate,
    response: Response,
    if_match: IfMatch,
    student: Student,
    db: DbSession,
) -> dict:
    expected = required_version(if_match)
    view = service.update_record(
        db, student.student_id, str(recordId), expected, body.model_dump(exclude_unset=True)
    )
    set_etag(response, view["row_version"])
    return view


@router.delete("/course-records/{recordId}", status_code=204, response_class=Response)
def delete_course_record(
    recordId: UUID,
    if_match: IfMatch,
    student: Student,
    db: DbSession,  # noqa: N803
) -> Response:
    service.delete_record(db, student.student_id, str(recordId), required_version(if_match))
    return Response(status_code=204)


@router.post("/course-records/{recordId}/attempts", status_code=201, response_model=CourseAttempt)
def create_attempt(
    recordId: UUID,  # noqa: N803
    body: CourseAttemptWrite,
    response: Response,
    if_match: IfMatch,
    student: Student,
    db: DbSession,
) -> dict:
    expected = required_version(if_match)
    view = service.create_attempt(
        db, student.student_id, str(recordId), expected, body.model_dump(mode="json")
    )
    set_etag(response, view["row_version"])
    return view


@router.patch("/attempts/{attemptId}", response_model=CourseAttempt)
def update_attempt(
    attemptId: UUID,  # noqa: N803
    body: CourseAttemptWrite,
    response: Response,
    if_match: IfMatch,
    student: Student,
    db: DbSession,
) -> dict:
    expected = required_version(if_match)
    view = service.update_attempt(
        db, student.student_id, str(attemptId), expected, body.model_dump(mode="json")
    )
    set_etag(response, view["row_version"])
    return view


@router.delete("/attempts/{attemptId}", status_code=204, response_class=Response)
def delete_attempt(
    attemptId: UUID,
    if_match: IfMatch,
    student: Student,
    db: DbSession,  # noqa: N803
) -> Response:
    service.delete_attempt(db, student.student_id, str(attemptId), required_version(if_match))
    return Response(status_code=204)


@router.get("/completion-records", response_model=list[CompletionRecord])
def list_completion_records(student: Student, db: DbSession) -> list[dict]:
    return service.list_completions(db, student.student_id)


@router.post("/completion-records", status_code=201, response_model=CompletionRecord)
def create_completion_record(
    body: CompletionRecordWrite, response: Response, student: Student, db: DbSession
) -> dict:
    view = service.create_completion(db, student.student_id, body.model_dump(mode="json"))
    set_etag(response, view["row_version"])
    return view


@router.patch("/completion-records/{completionId}", response_model=CompletionRecord)
def update_completion_record(
    completionId: UUID,  # noqa: N803
    body: CompletionRecordWrite,
    response: Response,
    if_match: IfMatch,
    student: Student,
    db: DbSession,
) -> dict:
    expected = required_version(if_match)
    view = service.update_completion(
        db, student.student_id, str(completionId), expected, body.model_dump(mode="json")
    )
    set_etag(response, view["row_version"])
    return view


@router.delete("/completion-records/{completionId}", status_code=204, response_class=Response)
def delete_completion_record(
    completionId: UUID,
    if_match: IfMatch,
    student: Student,
    db: DbSession,  # noqa: N803
) -> Response:
    service.delete_completion(db, student.student_id, str(completionId), required_version(if_match))
    return Response(status_code=204)
