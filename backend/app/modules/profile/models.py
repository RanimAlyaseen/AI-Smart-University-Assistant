from __future__ import annotations

from sqlalchemy import CheckConstraint, ForeignKey, SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.orm_base import Base, TimestampMixin


class StudentProfile(Base, TimestampMixin):
    __tablename__ = "student_profile"

    student_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    display_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    curriculum_version_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("reference_version.id"),
        nullable=True,
    )
    weekly_study_hours_target: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)

    __table_args__ = (
        CheckConstraint(
            "weekly_study_hours_target IS NULL OR "
            "(weekly_study_hours_target >= 0 AND weekly_study_hours_target <= 80)",
            name="ck_student_profile_weekly_hours",
        ),
        CheckConstraint("row_version >= 1", name="ck_student_profile_row_version"),
    )
