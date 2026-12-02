from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.reference.models import CurriculumCourse, GradeDefinition, ReferenceVersion
from app.modules.reference.service import (
    get_current_grading_scheme_grades,
    list_curriculum_courses,
    list_published_curricula,
)


def get_published_curricula_for_consumers(db: Session) -> list[ReferenceVersion]:
    return list_published_curricula(db)


def get_courses_for_curriculum_version(db: Session, version_id: str) -> list[CurriculumCourse]:
    return list_curriculum_courses(db, version_id)


def get_active_grade_definitions(db: Session) -> list[GradeDefinition]:
    return get_current_grading_scheme_grades(db)
