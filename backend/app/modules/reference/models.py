from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.orm_base import Base, TimestampMixin


class AcademicPeriod(Base, TimestampMixin):
    __tablename__ = "academic_period"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    academic_year: Mapped[str] = mapped_column(String(9), nullable=False)
    term: Mapped[str] = mapped_column(String(16), nullable=False)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    __table_args__ = (
        UniqueConstraint("academic_year", "term", name="uq_academic_period_year_term"),
        CheckConstraint(
            "start_date IS NULL OR end_date IS NULL OR start_date < end_date",
            name="ck_academic_period_dates",
        ),
    )


class ReferenceVersion(Base, TimestampMixin):
    __tablename__ = "reference_version"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    reference_key: Mapped[str] = mapped_column(String(64), nullable=False)
    version_label: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="draft")
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    effective_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_citation: Mapped[str | None] = mapped_column(Text, nullable=True)
    verified_by_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    verification_evidence: Mapped[str | None] = mapped_column(Text, nullable=True)
    verified_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    published_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    supersedes_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("reference_version.id"), nullable=True
    )
    created_by: Mapped[str | None] = mapped_column(String(36), nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "kind", "reference_key", "version_label", name="uq_reference_version_key_label"
        ),
        CheckConstraint("row_version >= 1", name="ck_reference_version_row_version"),
    )


class Curriculum(Base):
    __tablename__ = "curriculum"

    reference_version_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("reference_version.id", ondelete="CASCADE"), primary_key=True
    )
    program_code: Mapped[str] = mapped_column(String(20), nullable=False)
    program_name: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(8), nullable=False)
    cohort_label: Mapped[str] = mapped_column(Text, nullable=False)
    required_total_ects: Mapped[Decimal] = mapped_column(Numeric(5, 1), nullable=False)
    min_graduation_gpa: Mapped[Decimal] = mapped_column(Numeric(3, 2), nullable=False)
    total_ects_status: Mapped[str] = mapped_column(String(16), nullable=False)
    min_gpa_status: Mapped[str] = mapped_column(String(16), nullable=False)


class CurriculumCourse(Base):
    __tablename__ = "curriculum_course"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    reference_version_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("reference_version.id", ondelete="CASCADE"), nullable=False
    )
    course_code: Mapped[str] = mapped_column(String(16), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    ects: Mapped[Decimal] = mapped_column(Numeric(4, 1), nullable=False)
    recommended_semester: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    course_type: Mapped[str] = mapped_column(String(16), nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "reference_version_id", "course_code", name="uq_curriculum_course_version_code"
        ),
        CheckConstraint("ects > 0 AND ects <= 60", name="ck_curriculum_course_ects"),
    )


class GradeDefinition(Base):
    __tablename__ = "grade_definition"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    reference_version_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("reference_version.id", ondelete="CASCADE"), nullable=False
    )
    letter_code: Mapped[str] = mapped_column(String(8), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    coefficient: Mapped[Decimal | None] = mapped_column(Numeric(3, 2), nullable=True)
    coefficient_status: Mapped[str] = mapped_column(String(20), nullable=False)
    gpa_inclusion: Mapped[str] = mapped_column(String(16), nullable=False)
    gpa_inclusion_status: Mapped[str] = mapped_column(String(16), nullable=False)
    completion_classification: Mapped[str] = mapped_column(String(24), nullable=False)
    completion_classification_status: Mapped[str] = mapped_column(String(16), nullable=False)
    earned_credit: Mapped[str] = mapped_column(String(16), nullable=False)
    earned_credit_status: Mapped[str] = mapped_column(String(16), nullable=False)
    source_ref: Mapped[str] = mapped_column(Text, nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "reference_version_id", "letter_code", name="uq_grade_definition_version_letter"
        ),
    )
