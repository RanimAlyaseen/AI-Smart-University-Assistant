from __future__ import annotations

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class AcademicPeriodOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    academic_year: str
    term: str
    start_date: date | None = None
    end_date: date | None = None


class ReferenceVersionCreateIn(BaseModel):
    kind: str = Field(pattern="^(grading_scheme|curriculum|regulation)$")
    reference_key: str = Field(min_length=2, max_length=64)
    version_label: str = Field(min_length=1, max_length=64)
    is_synthetic: bool = False
    effective_from: date | None = None
    effective_to: date | None = None
    source_url: str | None = None
    source_citation: str | None = None


class ReferenceVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    kind: str
    reference_key: str
    version_label: str
    status: str
    is_synthetic: bool
    effective_from: date | None = None
    effective_to: date | None = None
    source_url: str | None = None
    source_citation: str | None = None
    row_version: int


class CurriculumCourseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    reference_version_id: str
    course_code: str
    title: str
    ects: Decimal
    recommended_semester: int | None = None
    course_type: str


class GradeDefinitionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    reference_version_id: str
    letter_code: str
    description: str | None = None
    coefficient: Decimal | None = None
    coefficient_status: str
    gpa_inclusion: str
    gpa_inclusion_status: str
    completion_classification: str
    completion_classification_status: str
    earned_credit: str
    earned_credit_status: str
    source_ref: str
