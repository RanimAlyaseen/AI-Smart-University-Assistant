from __future__ import annotations

import uuid
from datetime import date, datetime, time

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    String,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.orm_base import Base, TimestampMixin


class StudyPlan(Base, TimestampMixin):
    __tablename__ = "study_plan"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    student_id: Mapped[str] = mapped_column(String(36), nullable=False)
    academic_period_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("academic_period.id"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="draft")
    saved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        UniqueConstraint("id", "student_id", name="uq_study_plan_id_student"),
        CheckConstraint("start_date <= end_date", name="ck_study_plan_dates"),
        CheckConstraint("status IN ('draft', 'saved')", name="ck_study_plan_status"),
    )


class StudySession(Base, TimestampMixin):
    __tablename__ = "study_session"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    student_id: Mapped[str] = mapped_column(String(36), nullable=False)
    study_plan_id: Mapped[str] = mapped_column(String(36), nullable=False)
    course_record_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    session_date: Mapped[date] = mapped_column(Date, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    activity: Mapped[str] = mapped_column(String(200), nullable=False)
    origin: Mapped[str] = mapped_column(String(16), nullable=False, default="manual")

    __table_args__ = (
        ForeignKeyConstraint(
            ["study_plan_id", "student_id"],
            ["study_plan.id", "study_plan.student_id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["course_record_id", "student_id"],
            ["course_record.id", "course_record.student_id"],
            ondelete="CASCADE",
        ),
        CheckConstraint("start_time < end_time", name="ck_study_session_interval"),
        CheckConstraint("origin IN ('generated', 'manual')", name="ck_study_session_origin"),
    )
