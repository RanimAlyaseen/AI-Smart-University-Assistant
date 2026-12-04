"""M9 AssistantService: screen -> retrieve -> gate -> generate -> validate -> build.

Blueprint V0.2 7.1 and 7.3. Nothing is stored and nothing of the question or answer is
logged (PR-08, PR-17).
"""

from __future__ import annotations

import logging
import threading
import time
from collections import deque
from collections.abc import Sequence
from datetime import date

from sqlalchemy.orm import Session

from app.core.http_contract import ProblemDetailError
from app.modules.ai_gateway.public import (
    GenerationRequest,
    LLMProvider,
    ProviderUnavailable,
    generate_structured,
)
from app.modules.assistant.domain import (
    SYSTEM_PROMPT,
    ValidatedCitation,
    Validation,
    assign_citation_ids,
    build_answer_text,
    build_user_prompt,
    conflict_explanation,
    contains_personal_data,
    validate_output,
)
from app.modules.assistant.schemas import (
    MAX_SOURCES,
    MODEL_OUTPUT_SCHEMA,
    AssistantAnswer,
    Citation,
    Claim,
    Conflict,
    GroundingChecks,
    ReferenceStamp,
    RetrievedPassage,
)
from app.modules.retrieval.public import RetrievalUnavailable, RetrievedSection, retrieve

logger = logging.getLogger("app.assistant")

NOTICE_INSUFFICIENT = (
    "The approved sources do not answer this question. Please contact the Student Affairs "
    "Office or your academic advisor."
)
NOTICE_CONFLICT = (
    "The approved sources conflict on this point. Please confirm with the Student Affairs Office."
)
NOTICE_DEGRADED = (
    "The AI service is unavailable. The passages below were found by search and may be "
    "relevant. No answer was generated."
)
DEGRADED_PASSAGES = 3
MAX_EXCERPT = 1200


# --- rate limit (10 questions per minute per user, Blueprint 7.1 step 1) ----------------


class RateLimiter:
    """In-process sliding window. Interim until the shared rate-limit helper exists."""

    def __init__(self, limit: int = 10, window_s: float = 60.0) -> None:
        self.limit, self.window_s = limit, window_s
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str, now: float | None = None) -> None:
        now = time.monotonic() if now is None else now
        with self._lock:
            hits = self._hits.setdefault(key, deque())
            while hits and now - hits[0] >= self.window_s:
                hits.popleft()
            if len(hits) >= self.limit:
                retry_after = max(1, int(self.window_s - (now - hits[0])) + 1)
                raise ProblemDetailError(
                    status=429,
                    title="Too many requests",
                    detail="Too many questions. Please wait before asking again.",
                    problem_type="https://sua.example/problems/rate-limited",
                    code="RATE_LIMITED",
                    extra={"retry_after": retry_after},
                )
            hits.append(now)


rate_limiter = RateLimiter()


# --- response builders ---------------------------------------------------------------


def _checks(**overrides: str) -> GroundingChecks:
    base = {
        "retrieval_relevance": "passed",
        "source_status": "passed",  # only published, verified versions are searched (M5)
        "applicability": "passed",  # only versions in force, in the requested language (M5)
        "evidence_sufficiency": "not_evaluated",
        "citation_integrity": "not_evaluated",
        "quote_support": "not_evaluated",
        "numeric_consistency": "not_evaluated",
        "conflict_check": "not_evaluated",
    }
    base.update(overrides)
    return GroundingChecks(**base)


def _stamp(section: RetrievedSection) -> ReferenceStamp:
    return ReferenceStamp(**section.reference_stamp())


def _empty(
    status: str, mode: str, notice: str | None, checks: GroundingChecks, **extra: object
) -> AssistantAnswer:
    return AssistantAnswer(
        answer_status=status,  # type: ignore[arg-type]
        generation_mode=mode,  # type: ignore[arg-type]
        answer_text=None,
        claims=[],
        citations=[],
        retrieved_passages=[],
        conflict=None,
        clarification_question=None,
        degradation_reason=None,
        uncertainty_notice=notice,
        checks=checks,
        **extra,  # type: ignore[arg-type]
    )


def _citation(cid: str, c: ValidatedCitation) -> Citation:
    s = c.section
    return Citation(
        citation_id=cid,
        section_id=s.section_id,
        section_key=s.section_key,
        article_no=s.article_no,
        heading=s.heading,
        quote=c.quote,
        document_title=s.document_title,
        document=_stamp(s),
        source_url=s.version.source_url,
        retrieval_score=round(s.rank, 4),
    )


def degraded(sections: Sequence[RetrievedSection], reason: str) -> AssistantAnswer:
    """Top 3 retrieved passages, verbatim, no generated text. Never counted as RAG."""
    passages = [
        RetrievedPassage(
            passage_id=f"P{i}",
            section_id=s.section_id,
            section_key=s.section_key,
            article_no=s.article_no,
            heading=s.heading,
            excerpt=s.body[:MAX_EXCERPT],
            document_title=s.document_title,
            document=_stamp(s),
            retrieval_score=round(s.rank, 4),
        )
        for i, s in enumerate(sections[:DEGRADED_PASSAGES], start=1)
    ]
    answer = _empty(
        "degraded_cited_passages", "fallback_cited_passages", NOTICE_DEGRADED, _checks()
    )
    answer.retrieved_passages = passages
    answer.degradation_reason = reason  # type: ignore[assignment]
    return answer


def build_response(v: Validation) -> AssistantAnswer:
    """Map validated model output to the API semantics table (Blueprint 7.1)."""
    evaluated = {
        "citation_integrity": v.citation_integrity,
        "quote_support": v.quote_support,
        "numeric_consistency": v.numeric_consistency,
    }
    if v.status == "answered" and v.claims and v.all_passed:
        groups, ordered = assign_citation_ids([cited for _, cited in v.claims])
        claims = [
            Claim(claim_id=f"K{i}", text=text, citation_ids=ids)
            for i, ((text, _), ids) in enumerate(zip(v.claims, groups, strict=True), start=1)
        ]
        answer = _empty(
            "answered",
            "llm_grounded",
            None,
            _checks(evidence_sufficiency="passed", conflict_check="none_detected", **evaluated),
        )
        answer.claims = claims
        answer.citations = [_citation(cid, c) for cid, c in ordered]
        answer.answer_text = build_answer_text([(c.text, c.citation_ids) for c in claims])
        return answer
    if v.status == "conflicting_evidence" and v.conflict and v.all_passed:
        _, ordered = assign_citation_ids([v.conflict])
        answer = _empty(
            "conflicting_evidence",
            "llm_grounded",
            NOTICE_CONFLICT,
            _checks(evidence_sufficiency="passed", conflict_check="conflict_detected", **evaluated),
        )
        answer.citations = [_citation(cid, c) for cid, c in ordered]
        answer.conflict = Conflict(
            citation_ids=[cid for cid, _ in ordered],
            explanation=conflict_explanation(ordered),  # backend text, never model text
        )
        return answer
    if v.status == "clarification_needed" and v.clarification_question:
        answer = _empty(
            "clarification_needed", "llm_grounded", None, _checks(evidence_sufficiency="failed")
        )
        answer.clarification_question = v.clarification_question
        return answer
    # Model declined, or a claim failed a check: withhold the whole answer.
    if v.status in ("answered", "conflicting_evidence"):
        checks = _checks(evidence_sufficiency="passed", **evaluated)
    else:
        checks = _checks(evidence_sufficiency="failed")
    return _empty("insufficient_evidence", "llm_grounded", NOTICE_INSUFFICIENT, checks)


# --- pipeline --------------------------------------------------------------------------


def screen_question(question: str) -> None:
    if contains_personal_data(question):
        raise ProblemDetailError(
            status=422,
            title="Personal data detected",
            detail=(
                "Remove personal information such as e-mail addresses, identity numbers or "
                "student numbers from your question."
            ),
            problem_type="https://sua.example/problems/personal-data-detected",
            code="PERSONAL_DATA_DETECTED",
        )


def answer_question(
    db: Session,
    question: str,
    *,
    language: str = "en",
    as_of: date | None = None,
    provider: LLMProvider | None = None,
) -> AssistantAnswer:
    started = time.monotonic()
    screen_question(question)  # before anything else: nothing reaches M7 or M8 (PR-08)
    try:
        sections = retrieve(db, question, language=language, as_of=as_of)  # type: ignore[arg-type]
    except RetrievalUnavailable as exc:
        logger.error("assistant retrieval_unavailable")
        raise ProblemDetailError(
            status=503,
            title="Assistant unavailable",
            detail="Regulation search is not available.",
            code="RETRIEVAL_UNAVAILABLE",
        ) from exc
    if not sections:  # sufficiency gate: no model call
        _log("insufficient_evidence", "none", started)
        return _empty(
            "insufficient_evidence",
            "none",
            NOTICE_INSUFFICIENT,
            _checks(retrieval_relevance="failed"),
        )
    sections = sections[:MAX_SOURCES]
    request = GenerationRequest(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=build_user_prompt(question, sections),
        output_schema=MODEL_OUTPUT_SCHEMA,
    )
    try:
        result = generate_structured(request, provider=provider)
    except ProviderUnavailable as exc:
        answer = degraded(sections, exc.degradation_reason)
        _log(answer.answer_status, answer.generation_mode, started, exc.degradation_reason)
        return answer
    try:
        answer = build_response(validate_output(result.data, sections))
    except Exception as exc:  # a validator defect must degrade, never answer unchecked
        # No traceback or message: exception text can carry model output (RAG-01).
        logger.error("assistant checks_unavailable error_type=%s", type(exc).__name__)
        answer = degraded(sections, "checks_unavailable")
    _log(answer.answer_status, answer.generation_mode, started, answer.degradation_reason)
    return answer


def _log(status: str, mode: str, started: float, reason: str | None = None) -> None:
    logger.info(
        "assistant answered status=%s mode=%s reason=%s latency_ms=%d",
        status,
        mode,
        reason,
        int((time.monotonic() - started) * 1000),
    )
