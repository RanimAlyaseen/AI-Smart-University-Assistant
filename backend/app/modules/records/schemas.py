"""M3 API schemas (openapi.yaml 0.2.2)."""

from __future__ import annotations

from app.contract.models import (
    CompletionRecord,
    CompletionRecordWrite,
    CourseAttempt,
    CourseAttemptWrite,
    CourseRecord,
    CourseRecordCreate,
    CourseRecordUpdate,
)

__all__ = [
    "CompletionRecord",
    "CompletionRecordWrite",
    "CourseAttempt",
    "CourseAttemptWrite",
    "CourseRecord",
    "CourseRecordCreate",
    "CourseRecordUpdate",
]
