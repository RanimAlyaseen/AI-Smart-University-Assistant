from __future__ import annotations

import uuid
from datetime import time

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    SmallInteger,
    String,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.orm_base import Base, TimestampMixin


class TimetableSlot(Base, TimestampMixin):
    __tablename__ = "timetable_slot"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    student_id: Mapped[str] = mapped_column(String(36), nullable=False)
    course_record_id: Mapped[str] = mapped_column(String(36), nullable=False)
    academic_period_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("academic_period.id"), nullable=False
    )
    day_of_week: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)

    __table_args__ = (
        ForeignKeyConstraint(
            ["course_record_id", "student_id"],
            ["course_record.id", "course_record.student_id"],
            ondelete="CASCADE",
        ),
        UniqueConstraint(
            "student_id",
            "course_record_id",
            "academic_period_id",
            "day_of_week",
            "start_time",
            name="uq_timetable_slot_unique",
        ),
        CheckConstraint("day_of_week BETWEEN 1 AND 7", name="ck_timetable_slot_day"),
        CheckConstraint("start_time < end_time", name="ck_timetable_slot_interval"),
    )
