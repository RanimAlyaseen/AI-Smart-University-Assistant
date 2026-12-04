"""POST /assistant/questions (openapi.yaml 0.2.2, operationId askAssistant)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.auth_deps import AuthenticatedActor, get_student_actor
from app.core.db import get_db
from app.modules.assistant import service
from app.modules.assistant.schemas import AssistantAnswer, AssistantQuestion

router = APIRouter(prefix="/assistant", tags=["M9 Assistant"])

StudentActor = Annotated[AuthenticatedActor, Depends(get_student_actor)]
DbSession = Annotated[Session, Depends(get_db)]


@router.post("/questions", response_model=AssistantAnswer)
def ask_assistant(body: AssistantQuestion, actor: StudentActor, db: DbSession) -> AssistantAnswer:
    service.rate_limiter.check(actor.user_id)
    return service.answer_question(db, body.question, language=body.language)
