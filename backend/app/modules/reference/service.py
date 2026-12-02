from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.http_contract import ProblemDetailError
from app.modules.reference.models import (
    AcademicPeriod,
    CurriculumCourse,
    GradeDefinition,
    ReferenceVersion,
)
from app.modules.reference.schemas import ReferenceVersionCreateIn

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "draft": {"verified", "archived"},
    "verified": {"published", "draft", "archived"},
    "published": {"archived"},
    "archived": set(),
}


def list_academic_periods(db: Session) -> list[AcademicPeriod]:
    stmt = select(AcademicPeriod).order_by(AcademicPeriod.academic_year, AcademicPeriod.term)
    return list(db.scalars(stmt).all())


def list_published_curricula(db: Session) -> list[ReferenceVersion]:
    stmt = (
        select(ReferenceVersion)
        .where(ReferenceVersion.kind == "curriculum", ReferenceVersion.status == "published")
        .order_by(ReferenceVersion.reference_key)
    )
    return list(db.scalars(stmt).all())


def list_curriculum_courses(db: Session, version_id: str) -> list[CurriculumCourse]:
    version = db.get(ReferenceVersion, version_id)
    if version is None:
        raise ProblemDetailError(
            status=404,
            title="Not Found",
            detail=f"Reference version '{version_id}' was not found.",
            code="REFERENCE_VERSION_NOT_FOUND",
        )
    stmt = (
        select(CurriculumCourse)
        .where(CurriculumCourse.reference_version_id == version_id)
        .order_by(CurriculumCourse.course_code)
    )
    return list(db.scalars(stmt).all())


def get_current_grading_scheme_grades(db: Session) -> list[GradeDefinition]:
    published_version = db.scalar(
        select(ReferenceVersion).where(
            ReferenceVersion.kind == "grading_scheme",
            ReferenceVersion.status == "published",
        )
    )
    if published_version is None:
        raise ProblemDetailError(
            status=404,
            title="Not Found",
            detail="No published grading scheme version is active.",
            code="GRADING_SCHEME_NOT_PUBLISHED",
        )
    stmt = (
        select(GradeDefinition)
        .where(GradeDefinition.reference_version_id == published_version.id)
        .order_by(GradeDefinition.letter_code)
    )
    return list(db.scalars(stmt).all())


def create_draft_version(
    db: Session, payload: ReferenceVersionCreateIn, actor_id: str
) -> ReferenceVersion:
    version = ReferenceVersion(
        kind=payload.kind,
        reference_key=payload.reference_key,
        version_label=payload.version_label,
        status="draft",
        is_synthetic=payload.is_synthetic,
        effective_from=payload.effective_from,
        effective_to=payload.effective_to,
        source_url=payload.source_url,
        source_citation=payload.source_citation,
        created_by=actor_id,
    )
    db.add(version)
    db.flush()
    return version


def transition_version_status(
    db: Session, version_id: str, target_status: str, actor_id: str
) -> ReferenceVersion:
    version = db.get(ReferenceVersion, version_id)
    if version is None:
        raise ProblemDetailError(
            status=404,
            title="Not Found",
            detail=f"Reference version '{version_id}' was not found.",
            code="REFERENCE_VERSION_NOT_FOUND",
        )
    allowed = ALLOWED_TRANSITIONS.get(version.status, set())
    if target_status not in allowed:
        raise ProblemDetailError(
            status=409,
            title="Conflict",
            detail=(
                f"Cannot transition reference version from '{version.status}' to '{target_status}'."
            ),
            code="INVALID_REFERENCE_TRANSITION",
        )
    version.status = target_status
    version.row_version += 1
    if target_status == "verified":
        version.verified_by = actor_id
    elif target_status == "published":
        version.published_by = actor_id
    db.flush()
    return version
