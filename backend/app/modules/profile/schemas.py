from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class StudentProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    student_id: str
    display_name: str | None = None
    curriculum_version_id: str | None = None
    weekly_study_hours_target: int | None = None
    row_version: int


class StudentProfileUpdateIn(BaseModel):
    display_name: str | None = Field(default=None, max_length=80)
    curriculum_version_id: str | None = None
    weekly_study_hours_target: int | None = Field(default=None, ge=0, le=80)
    expected_row_version: int | None = Field(default=None, ge=1)
