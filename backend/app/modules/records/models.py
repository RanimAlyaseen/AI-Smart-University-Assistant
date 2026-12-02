from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.orm_base import Base, TimestampMixin


class CourseRecord(Base, TimestampMixin):
    __tablename__ = "course_record"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    student_id: Mapped[str] = mapped_column(String(36), nullable=False)
    course_code: Mapped[str] = mapped_column(String(16), nullable=False)
    course_title: Mapped[str] = mapped_column(String(160), nullable=False)
    entry_source: Mapped[str] = mapped_column(String(16), nullable=False)
    data_origin: Mapped[str] = mapped_column(String(16), nullable=False, default="student_entered")

    __table_args__ = (
        UniqueConstraint("student_id", "course_code", name="uq_course_record_student_course"),
        UniqueConstraint("id", "student_id", name="uq_course_record_id_student"),
        CheckConstraint("entry_source IN ('catalogue', 'manual')", name="ck_course_record_source"),
        CheckConstraint(
            "data_origin IN ('student_entered', 'verified')", name="ck_course_record_origin"
        ),
    )


class CourseAttempt(Base, TimestampMixin):
    __tablename__ = "course_attempt"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    student_id: Mapped[str] = mapped_column(String(36), nullable=False)
    course_record_id: Mapped[str] = mapped_column(String(36), nullable=False)
    academic_period_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("academic_period.id"), nullable=False
    )
    attempt_no: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    ects: Mapped[Decimal] = mapped_column(Numeric(4, 1), nullable=False)
    grade_state: Mapped[str] = mapped_column(String(16), nullable=False)
    letter_grade: Mapped[str | None] = mapped_column(String(8), nullable=True)

    __table_args__ = (
        ForeignKeyConstraint(
            ["course_record_id", "student_id"],
            ["course_record.id", "course_record.student_id"],
            ondelete="CASCADE",
        ),
        UniqueConstraint("course_record_id", "attempt_no", name="uq_course_attempt_record_no"),
        UniqueConstraint(
            "course_record_id", "academic_period_id", name="uq_course_attempt_record_period"
        ),
        UniqueConstraint("id", "student_id", name="uq_course_attempt_id_student"),
        CheckConstraint("attempt_no BETWEEN 1 AND 10", name="ck_course_attempt_no_range"),
        CheckConstraint("ects > 0 AND ects <= 30", name="ck_course_attempt_ects_range"),
        CheckConstraint("grade_state IN ('pending', 'graded')", name="ck_course_attempt_state"),
        CheckConstraint(
            "(grade_state = 'graded') = (letter_grade IS NOT NULL)",
            name="ck_course_attempt_graded_letter",
        ),
    )


class CompletionRecord(Base, TimestampMixin):
    __tablename__ = "completion_record"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    student_id: Mapped[str] = mapped_column(String(36), nullable=False)
    curriculum_version_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("reference_version.id"), nullable=False
    )
    requirement_code: Mapped[str] = mapped_column(String(32), nullable=False)
    requirement_type: Mapped[str] = mapped_column(String(24), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        CheckConstraint(
            "requirement_type IN ('internship', 'capstone', 'practical', 'other')",
            name="ck_completion_req_type",
        ),
        CheckConstraint(
            "status IN ('incomplete', 'in_progress', 'completed', 'unresolved')",
            name="ck_completion_status",
        ),
    )
