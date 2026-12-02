from __future__ import annotations

from datetime import date, datetime, time

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StudyPlanCreateIn(BaseModel):
    academic_period_id: str
    title: str = Field(min_length=1, max_length=120)
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def validate_dates(self) -> StudyPlanCreateIn:
        if self.start_date > self.end_date:
            raise ValueError("start_date must be on or before end_date")
        if (self.end_date - self.start_date).days > 55:
            raise ValueError("study plan duration cannot exceed 55 days")
        return self


class StudySessionCreateIn(BaseModel):
    session_date: date
    start_time: time
    end_time: time
    activity: str = Field(min_length=1, max_length=200)
    course_record_id: str | None = None
    origin: str = Field(default="manual", pattern="^(generated|manual)$")

    @model_validator(mode="after")
    def validate_times(self) -> StudySessionCreateIn:
        if self.start_time >= self.end_time:
            raise ValueError("start_time must be earlier than end_time")
        return self


class StudySessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    student_id: str
    study_plan_id: str
    course_record_id: str | None = None
    session_date: date
    start_time: time
    end_time: time
    activity: str
    origin: str


class StudyPlanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    student_id: str
    academic_period_id: str
    title: str
    start_date: date
    end_date: date
    status: str
    saved_at: datetime | None = None
    row_version: int
    sessions: list[StudySessionOut] = []
