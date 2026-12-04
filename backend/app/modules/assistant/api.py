"""POST /assistant/questions (openapi.yaml 0.2.2, operationId askAssistant)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.db import DbSession
from app.modules.assistant import service
from app.modules.assistant.schemas import AssistantAnswer, AssistantQuestion
from app.modules.identity.public import Principal, require_student

router = APIRouter(prefix="/assistant", tags=["M9 Assistant"])

Student = Annotated[Principal, Depends(require_student)]


@router.post("/questions", response_model=AssistantAnswer)
def ask_assistant(body: AssistantQuestion, student: Student, db: DbSession) -> AssistantAnswer:
    service.rate_limiter.check(student.user_id)
    return service.answer_question(db, body.question, language=body.language)
