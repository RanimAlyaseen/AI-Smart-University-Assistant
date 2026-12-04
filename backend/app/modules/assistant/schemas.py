"""M9 Assistant API models (openapi.yaml 0.2.2 AssistantQuestion / AssistantAnswer) and the
model output contract (Blueprint V0.2 7.1)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

AnswerStatus = Literal[
    "answered",
    "insufficient_evidence",
    "conflicting_evidence",
    "clarification_needed",
    "degraded_cited_passages",
]
GenerationMode = Literal["llm_grounded", "fallback_cited_passages", "none"]
CheckResult = Literal["passed", "failed", "not_evaluated"]

MAX_SOURCES = 6
MAX_MODEL_QUOTE = 300
MAX_CLAIM_TEXT = 600  # openapi.yaml Claim.text maxLength

# Passed to Ollama as `format` and checked again by the backend (Blueprint 7.1).
MODEL_OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "status": {
            "type": "string",
            "enum": [
                "answered",
                "insufficient_evidence",
                "conflicting_evidence",
                "clarification_needed",
            ],
        },
        "claims": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "minLength": 1, "maxLength": MAX_CLAIM_TEXT},
                    "sources": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "source": {
                                    "type": "string",
                                    "enum": [f"S{i}" for i in range(1, 7)],
                                },
                                "quote": {
                                    "type": "string",
                                    "minLength": 1,
                                    "maxLength": MAX_MODEL_QUOTE,
                                },
                            },
                            "required": ["source", "quote"],
                        },
                    },
                },
                "required": ["text", "sources"],
            },
        },
        "conflict": {
            "type": ["object", "null"],
            "properties": {
                "sources": {"type": "array", "items": {"type": "string"}},
                "explanation": {"type": "string"},
            },
            "required": ["sources", "explanation"],
        },
        "clarification_question": {"type": ["string", "null"]},
    },
    "required": ["status", "claims", "conflict", "clarification_question"],
}


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AssistantQuestion(_Strict):
    question: str = Field(min_length=5, max_length=1000)
    language: Literal["en"] = "en"


class ReferenceStamp(_Strict):
    reference_version_id: str
    kind: Literal["grading_scheme", "curriculum", "regulation"]
    reference_key: str
    version_label: str
    status: Literal["published", "archived"]
    is_synthetic: bool


class Claim(_Strict):
    claim_id: str = Field(pattern=r"^K[0-9]{1,2}$")
    text: str = Field(min_length=1, max_length=600)
    citation_ids: list[str] = Field(min_length=1)


class Citation(_Strict):
    citation_id: str = Field(pattern=r"^C[0-9]{1,2}$")
    section_id: str
    section_key: str
    article_no: str | None
    heading: str | None
    quote: str = Field(max_length=400)
    document_title: str
    document: ReferenceStamp
    source_url: str | None
    retrieval_score: float


class RetrievedPassage(_Strict):
    passage_id: str = Field(pattern=r"^P[0-9]{1,2}$")
    section_id: str
    section_key: str
    article_no: str | None
    heading: str | None
    excerpt: str = Field(max_length=1200)
    document_title: str
    document: ReferenceStamp
    retrieval_score: float


class Conflict(_Strict):
    citation_ids: list[str] = Field(min_length=2)
    explanation: str


class GroundingChecks(_Strict):
    retrieval_relevance: Literal["passed", "failed"]
    source_status: Literal["passed", "failed"]
    applicability: Literal["passed", "failed"]
    evidence_sufficiency: CheckResult
    citation_integrity: CheckResult
    quote_support: CheckResult
    numeric_consistency: CheckResult
    conflict_check: Literal["none_detected", "conflict_detected", "not_evaluated"]


class Advisory(_Strict):
    is_advisory: Literal[True] = True
    notice: str = "Advisory estimate. Not an official university record or decision."


class AssistantAnswer(_Strict):
    answer_status: AnswerStatus
    generation_mode: GenerationMode
    answer_text: str | None
    claims: list[Claim]
    citations: list[Citation]
    retrieved_passages: list[RetrievedPassage]
    conflict: Conflict | None
    clarification_question: str | None
    degradation_reason: (
        Literal[
            "provider_timeout",
            "provider_error",
            "provider_disabled",
            "output_invalid",
            "checks_unavailable",
        ]
        | None
    )
    uncertainty_notice: str | None
    checks: GroundingChecks
    advisory: Advisory = Field(default_factory=Advisory)
