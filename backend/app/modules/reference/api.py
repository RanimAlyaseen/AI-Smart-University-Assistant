from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.auth_deps import AuthenticatedActor, require_admin_actor
from app.core.orm_base import Base
from app.modules.reference.schemas import (
    AcademicPeriodOut,
    CurriculumCourseOut,
    GradeDefinitionOut,
    ReferenceVersionCreateIn,
    ReferenceVersionOut,
)
from app.modules.reference.service import (
    create_draft_version,
    get_current_grading_scheme_grades,
    list_academic_periods,
    list_curriculum_courses,
    list_published_curricula,
    transition_version_status,
)

router = APIRouter(tags=["reference"])

_DEFAULT_ENGINE = create_engine("sqlite+pysqlite:///:memory:", future=True)
Base.metadata.create_all(_DEFAULT_ENGINE)
_SessionLocal = sessionmaker(bind=_DEFAULT_ENGINE, future=True)


def get_db():
    with _SessionLocal() as session:
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise


DbSession = Annotated[Session, Depends(get_db)]
AdminActor = Annotated[AuthenticatedActor, Depends(require_admin_actor)]


@router.get("/academic-periods", response_model=list[AcademicPeriodOut])
def route_list_academic_periods(db: DbSession) -> list[AcademicPeriodOut]:
    return [AcademicPeriodOut.model_validate(item) for item in list_academic_periods(db)]


@router.get("/curricula", response_model=list[ReferenceVersionOut])
def route_list_curricula(db: DbSession) -> list[ReferenceVersionOut]:
    return [ReferenceVersionOut.model_validate(item) for item in list_published_curricula(db)]


@router.get("/curricula/{version_id}/courses", response_model=list[CurriculumCourseOut])
def route_list_curriculum_courses(version_id: str, db: DbSession) -> list[CurriculumCourseOut]:
    return [
        CurriculumCourseOut.model_validate(item) for item in list_curriculum_courses(db, version_id)
    ]


@router.get("/grading-schemes/current", response_model=list[GradeDefinitionOut])
def route_current_grading_scheme(db: DbSession) -> list[GradeDefinitionOut]:
    return [
        GradeDefinitionOut.model_validate(item)
        for item in get_current_grading_scheme_grades(db)
    ]


@router.post(
    "/admin/reference-versions",
    response_model=ReferenceVersionOut,
    status_code=status.HTTP_201_CREATED,
)
def route_create_reference_version(
    payload: ReferenceVersionCreateIn,
    actor: AdminActor,
    db: DbSession,
) -> ReferenceVersionOut:
    version = create_draft_version(db, payload, actor.user_id)
    return ReferenceVersionOut.model_validate(version)


@router.post(
    "/admin/reference-versions/{version_id}/verify",
    response_model=ReferenceVersionOut,
)
def route_verify_reference_version(
    version_id: str,
    actor: AdminActor,
    db: DbSession,
) -> ReferenceVersionOut:
    version = transition_version_status(db, version_id, "verified", actor.user_id)
    return ReferenceVersionOut.model_validate(version)


@router.post(
    "/admin/reference-versions/{version_id}/publish",
    response_model=ReferenceVersionOut,
)
def route_publish_reference_version(
    version_id: str,
    actor: AdminActor,
    db: DbSession,
) -> ReferenceVersionOut:
    version = transition_version_status(db, version_id, "published", actor.user_id)
    return ReferenceVersionOut.model_validate(version)
