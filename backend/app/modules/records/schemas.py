from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AttemptCreateIn(BaseModel):
    academic_period_id: str
    attempt_no: int = Field(ge=1, le=10)
    ects: Decimal = Field(gt=0, le=30)
    grade_state: str = Field(pattern="^(pending|graded)$")
    letter_grade: str | None = Field(default=None, min_length=1, max_length=8)

    @model_validator(mode="after")
    def validate_grade_pairing(self) -> AttemptCreateIn:
        if self.grade_state == "graded" and not self.letter_grade:
            raise ValueError("letter_grade is required when grade_state is 'graded'")
        if self.grade_state == "pending" and self.letter_grade is not None:
            raise ValueError("letter_grade must be null when grade_state is 'pending'")
        return self


class AttemptUpdateIn(BaseModel):
    academic_period_id: str | None = None
    ects: Decimal | None = Field(default=None, gt=0, le=30)
    grade_state: str | None = Field(default=None, pattern="^(pending|graded)$")
    letter_grade: str | None = Field(default=None, min_length=1, max_length=8)


class AttemptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    student_id: str
    course_record_id: str
    academic_period_id: str
    attempt_no: int
    ects: Decimal
    grade_state: str
    letter_grade: str | None = None
    row_version: int


class CourseRecordCreateIn(BaseModel):
    course_code: str = Field(min_length=3, max_length=16)
    course_title: str = Field(min_length=1, max_length=160)
    entry_source: str = Field(pattern="^(catalogue|manual)$")
    first_attempt: AttemptCreateIn | None = None


class CourseRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    student_id: str
    course_code: str
    course_title: str
    entry_source: str
    data_origin: str
    row_version: int
    attempts: list[AttemptOut] = []
