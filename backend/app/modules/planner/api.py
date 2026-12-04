"""M10 routes: /me/study-plans... (openapi.yaml 0.2.2). Session changes use the plan's ETag."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response

from app.core.db import DbSession
from app.core.etag import IfMatch, required_version, set_etag
from app.modules.identity.public import Principal, require_student
from app.modules.planner import service
from app.modules.planner.schemas import (
    StudyPlan,
    StudyPlanCreate,
    StudyPlanSummary,
    StudyPlanUpdate,
    StudySessionWrite,
)

router = APIRouter(prefix="/me/study-plans", tags=["M10 Study Planner"])
Student = Annotated[Principal, Depends(require_student)]


def _with_etag(response: Response, view: dict) -> dict:
    set_etag(response, view["row_version"])
    return view


@router.get("", response_model=list[StudyPlanSummary])
def list_study_plans(student: Student, db: DbSession) -> list[dict]:
    return service.list_plans(db, student.student_id)


@router.post("", status_code=201, response_model=StudyPlan)
def create_study_plan(
    body: StudyPlanCreate, response: Response, student: Student, db: DbSession
) -> dict:
    return _with_etag(
        response, service.create_plan(db, student.student_id, body.model_dump(mode="json"))
    )


@router.get("/{planId}", response_model=StudyPlan)
def get_study_plan(
    planId: UUID,
    response: Response,
    student: Student,
    db: DbSession,  # noqa: N803
) -> dict:
    return _with_etag(response, service.get_plan(db, student.student_id, str(planId)))


@router.patch("/{planId}", response_model=StudyPlan)
def update_study_plan(
    planId: UUID,  # noqa: N803
    body: StudyPlanUpdate,
    response: Response,
    if_match: IfMatch,
    student: Student,
    db: DbSession,
) -> dict:
    expected = required_version(if_match)
    view = service.update_plan(
        db,
        student.student_id,
        str(planId),
        expected,
        body.model_dump(mode="json", exclude_unset=True),
    )
    return _with_etag(response, view)


@router.delete("/{planId}", status_code=204, response_class=Response)
def delete_study_plan(
    planId: UUID,
    if_match: IfMatch,
    student: Student,
    db: DbSession,  # noqa: N803
) -> Response:
    service.delete_plan(db, student.student_id, str(planId), required_version(if_match))
    return Response(status_code=204)


@router.post("/{planId}/generate", response_model=StudyPlan)
def generate_study_plan(
    planId: UUID,
    response: Response,
    if_match: IfMatch,
    student: Student,
    db: DbSession,  # noqa: N803
) -> dict:
    expected = required_version(if_match)
    return _with_etag(response, service.generate(db, student.student_id, str(planId), expected))


@router.post("/{planId}/sessions", status_code=201, response_model=StudyPlan)
def add_study_session(
    planId: UUID,  # noqa: N803
    body: StudySessionWrite,
    response: Response,
    if_match: IfMatch,
    student: Student,
    db: DbSession,
) -> dict:
    expected = required_version(if_match)
    view = service.add_session(
        db, student.student_id, str(planId), expected, body.model_dump(mode="json")
    )
    return _with_etag(response, view)


@router.patch("/{planId}/sessions/{sessionId}", response_model=StudyPlan)
def update_study_session(
    planId: UUID,  # noqa: N803
    sessionId: UUID,  # noqa: N803
    body: StudySessionWrite,
    response: Response,
    if_match: IfMatch,
    student: Student,
    db: DbSession,
) -> dict:
    expected = required_version(if_match)
    view = service.update_session(
        db,
        student.student_id,
        str(planId),
        str(sessionId),
        expected,
        body.model_dump(mode="json"),
    )
    return _with_etag(response, view)


@router.delete("/{planId}/sessions/{sessionId}", response_model=StudyPlan)
def delete_study_session(
    planId: UUID,  # noqa: N803
    sessionId: UUID,  # noqa: N803
    response: Response,
    if_match: IfMatch,
    student: Student,
    db: DbSession,
) -> dict:
    expected = required_version(if_match)
    view = service.delete_session(db, student.student_id, str(planId), str(sessionId), expected)
    return _with_etag(response, view)


@router.post("/{planId}/save", response_model=StudyPlan)
def save_study_plan(
    planId: UUID,
    response: Response,
    if_match: IfMatch,
    student: Student,
    db: DbSession,  # noqa: N803
) -> dict:
    expected = required_version(if_match)
    return _with_etag(response, service.save(db, student.student_id, str(planId), expected))


@router.post("/{planId}/revise", response_model=StudyPlan)
def revise_study_plan(
    planId: UUID,
    response: Response,
    if_match: IfMatch,
    student: Student,
    db: DbSession,  # noqa: N803
) -> dict:
    expected = required_version(if_match)
    return _with_etag(response, service.revise(db, student.student_id, str(planId), expected))
