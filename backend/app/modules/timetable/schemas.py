from __future__ import annotations

from datetime import time

from pydantic import BaseModel, ConfigDict, Field, model_validator


class TimetableSlotCreateIn(BaseModel):
    course_record_id: str
    academic_period_id: str
    day_of_week: int = Field(ge=1, le=7)
    start_time: time
    end_time: time

    @model_validator(mode="after")
    def validate_interval(self) -> TimetableSlotCreateIn:
        if self.start_time >= self.end_time:
            raise ValueError("start_time must be earlier than end_time")
        return self


class TimetableSlotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    student_id: str
    course_record_id: str
    academic_period_id: str
    day_of_week: int
    start_time: time
    end_time: time
    row_version: int


class TimetableConflictOut(BaseModel):
    slot_a_id: str
    slot_b_id: str
    day_of_week: int


class TimetableViewOut(BaseModel):
    student_id: str
    academic_period_id: str | None = None
    slots: list[TimetableSlotOut]
    conflicts: list[TimetableConflictOut]
