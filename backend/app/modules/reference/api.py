"""M5 routes (openapi.yaml 0.2.2): academic periods, published reference reads and the
administrator reference-version lifecycle (Blueprint 10)."""

from __future__ import annotations

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.db import DbSession
from app.core.etag import IfMatch, required_version, set_etag
from app.core.http_contract import not_found
from app.modules.identity.public import Principal, require_admin, require_any_user
from app.modules.reference import service
from app.modules.reference.schemas import (
    AcademicPeriod,
    AcademicPeriodWrite,
    ContentValidationReport,
    CurriculumCourse,
    CurriculumSummary,
    GradingSchemeView,
    ReferenceContent,
    ReferenceImport,
    ReferenceVersion,
    ReferenceVersionCreate,
    ReferenceVersionMetadataUpdate,
    VerifyRequest,
)

router = APIRouter(tags=["M5 Academic Reference"])
AnyUser = Annotated[Principal, Depends(require_any_user)]
Admin = Annotated[Principal, Depends(require_admin)]


# --- shared reads ----------------------------------------------------------------------


@router.get("/academic-periods", response_model=list[AcademicPeriod])
def list_academic_periods(_: AnyUser, db: DbSession) -> list[dict]:
    return service.list_periods(db)


@router.get("/curricula", response_model=list[CurriculumSummary])
def list_published_curricula(_: AnyUser, db: DbSession) -> list[dict]:
    return service.published_curricula(db)


@router.get("/curricula/{versionId}/courses", response_model=list[CurriculumCourse])
def list_curriculum_courses(
    versionId: UUID,  # noqa: N803 - contract parameter name
    _: AnyUser,
    db: DbSession,
    q: Annotated[str | None, Query(max_length=80)] = None,
) -> list[dict]:
    return service.curriculum_courses(db, str(versionId), q)


@router.get("/grading-schemes/current", response_model=GradingSchemeView)
def get_current_grading_scheme(_: AnyUser, db: DbSession) -> dict:
    view = service.current_grading_scheme(db)
    if view is None:
        raise not_found("No grading scheme is published.")
    return view


# --- administrator: academic periods -------------------------------------------------------


@router.post("/admin/academic-periods", status_code=201, response_model=AcademicPeriod)
def create_academic_period(
    body: AcademicPeriodWrite, response: Response, _: Admin, db: DbSession
) -> dict:
    period = service.create_period(db, body.model_dump())
    set_etag(response, period["row_version"])
    return period


@router.patch("/admin/academic-periods/{periodId}", response_model=AcademicPeriod)
def update_academic_period(
    periodId: UUID,  # noqa: N803
    body: AcademicPeriodWrite,
    response: Response,
    if_match: IfMatch,
    _: Admin,
    db: DbSession,
) -> dict:
    expected = required_version(if_match)
    period = service.update_period(db, str(periodId), expected, body.model_dump())
    set_etag(response, period["row_version"])
    return period


# --- administrator: reference versions ---------------------------------------------------


@router.get("/admin/reference-versions", response_model=list[ReferenceVersion])
def list_reference_versions(
    _: Admin,
    db: DbSession,
    kind: Literal["grading_scheme", "curriculum", "regulation"] | None = None,
    status: Literal["draft", "verified", "published", "archived"] | None = None,
) -> list[dict]:
    return service.list_versions(db, kind, status)


@router.post("/admin/reference-versions", status_code=201, response_model=ReferenceVersion)
def create_reference_version(
    body: ReferenceVersionCreate, response: Response, admin: Admin, db: DbSession
) -> dict:
    view = service.create_version(db, admin.user_id, body.model_dump(mode="json"))
    set_etag(response, view["row_version"])
    return view


@router.post("/admin/reference-versions/import", status_code=201, response_model=ReferenceVersion)
def import_reference_version(
    body: ReferenceImport, response: Response, admin: Admin, db: DbSession
) -> dict:
    metadata = body.metadata.model_dump(mode="json")
    metadata["copy_from_version_id"] = None
    content = body.content.model_dump(mode="json")
    view = service.create_version(db, admin.user_id, metadata, content)
    set_etag(response, view["row_version"])
    return view


@router.get("/admin/reference-versions/{versionId}", response_model=ReferenceVersion)
def get_reference_version(
    versionId: UUID,  # noqa: N803
    response: Response,
    _: Admin,
    db: DbSession,
) -> dict:
    view = service.get_version(db, str(versionId))
    set_etag(response, view["row_version"])
    return view


@router.patch("/admin/reference-versions/{versionId}", response_model=ReferenceVersion)
def update_reference_version_metadata(
    versionId: UUID,  # noqa: N803
    body: ReferenceVersionMetadataUpdate,
    response: Response,
    if_match: IfMatch,
    admin: Admin,
    db: DbSession,
) -> dict:
    expected = required_version(if_match)
    view = service.update_metadata(
        db,
        admin.user_id,
        str(versionId),
        expected,
        body.model_dump(mode="json", exclude_unset=True),
    )
    set_etag(response, view["row_version"])
    return view


@router.delete("/admin/reference-versions/{versionId}", status_code=204, response_class=Response)
def delete_reference_version(
    versionId: UUID,  # noqa: N803
    if_match: IfMatch,
    admin: Admin,
    db: DbSession,
) -> Response:
    service.delete_version(db, admin.user_id, str(versionId), required_version(if_match))
    return Response(status_code=204)


@router.get("/admin/reference-versions/{versionId}/content", response_model=ReferenceContent)
def get_reference_content(
    versionId: UUID,  # noqa: N803
    response: Response,
    _: Admin,
    db: DbSession,
) -> dict:
    content, row_version = service.get_content(db, str(versionId))
    set_etag(response, row_version)
    return content


@router.put("/admin/reference-versions/{versionId}/content", response_model=ContentValidationReport)
def replace_reference_content(
    versionId: UUID,  # noqa: N803
    body: ReferenceContent,
    response: Response,
    if_match: IfMatch,
    admin: Admin,
    db: DbSession,
) -> dict:
    expected = required_version(if_match)
    report, row_version = service.replace_content(
        db, admin.user_id, str(versionId), expected, body.model_dump(mode="json")
    )
    set_etag(response, row_version)
    return report


@router.post(
    "/admin/reference-versions/{versionId}/validate", response_model=ContentValidationReport
)
def validate_reference_version(
    versionId: UUID,  # noqa: N803
    _: Admin,
    db: DbSession,
) -> dict:
    return service.validate_version(db, str(versionId))


def _transition(
    version_id: UUID,
    action: str,
    response: Response,
    if_match: str | None,
    admin: Principal,
    db: Session,
    verify: dict | None = None,
) -> dict:
    expected = required_version(if_match)
    view = service.transition(db, admin.user_id, str(version_id), expected, action, verify)
    set_etag(response, view["row_version"])
    return view


@router.post("/admin/reference-versions/{versionId}/verify", response_model=ReferenceVersion)
def verify_reference_version(
    versionId: UUID,  # noqa: N803
    body: VerifyRequest,
    response: Response,
    if_match: IfMatch,
    admin: Admin,
    db: DbSession,
) -> dict:
    return _transition(versionId, "verify", response, if_match, admin, db, body.model_dump())


@router.post(
    "/admin/reference-versions/{versionId}/return-to-draft", response_model=ReferenceVersion
)
def return_reference_version_to_draft(
    versionId: UUID,  # noqa: N803
    response: Response,
    if_match: IfMatch,
    admin: Admin,
    db: DbSession,
) -> dict:
    return _transition(versionId, "return_to_draft", response, if_match, admin, db)


@router.post("/admin/reference-versions/{versionId}/publish", response_model=ReferenceVersion)
def publish_reference_version(
    versionId: UUID,  # noqa: N803
    response: Response,
    if_match: IfMatch,
    admin: Admin,
    db: DbSession,
) -> dict:
    return _transition(versionId, "publish", response, if_match, admin, db)


@router.post("/admin/reference-versions/{versionId}/archive", response_model=ReferenceVersion)
def archive_reference_version(
    versionId: UUID,  # noqa: N803
    response: Response,
    if_match: IfMatch,
    admin: Admin,
    db: DbSession,
) -> dict:
    return _transition(versionId, "archive", response, if_match, admin, db)
