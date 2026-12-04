"""M8 AI Gateway contract types: provider protocol, settings and failure reasons.

Blueprint V0.2 sections 7.1 (step 6), 7.3 and 7.5. Shared by every layer of the module.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol

ProviderName = Literal["ollama", "openai_compatible", "fake", "disabled"]

# Internal failure reasons. `model_missing` is reported to the API as `provider_error`
# (Blueprint 7.3); `/health` reports it as `model_missing`.
FailureReason = Literal[
    "provider_error",
    "provider_timeout",
    "provider_disabled",
    "output_invalid",
    "model_missing",
]

# Values allowed by openapi.yaml 0.2.2 `Health.llm_provider`.
HealthStatus = Literal["ok", "disabled", "unreachable", "model_missing", "not_checked"]

_API_DEGRADATION_REASON: dict[str, str] = {
    "provider_error": "provider_error",
    "provider_timeout": "provider_timeout",
    "provider_disabled": "provider_disabled",
    "output_invalid": "output_invalid",
    "model_missing": "provider_error",
}


class ProviderUnavailable(Exception):  # noqa: N818 - name fixed by the RAG checklist
    """The provider could not produce schema-valid output. M9 falls back to degraded mode."""

    def __init__(self, reason: FailureReason, detail: str = "") -> None:
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason: FailureReason = reason
        self.detail = detail

    @property
    def degradation_reason(self) -> str:
        """Value for the API field `degradation_reason` (openapi.yaml 0.2.2)."""
        return _API_DEGRADATION_REASON[self.reason]


@dataclass(frozen=True)
class GenerationRequest:
    """One structured generation. Must never contain user identifiers (Blueprint 7.1 step 5)."""

    system_prompt: str
    user_prompt: str
    output_schema: Mapping[str, Any]


@dataclass(frozen=True)
class GenerationResult:
    data: dict[str, Any]
    model: str | None
    attempts: int
    latency_ms: int


@dataclass(frozen=True)
class LLMSettings:
    provider: ProviderName = "ollama"
    base_url: str = "http://127.0.0.1:11434"
    model: str = "qwen3:4b"
    timeout_s: float = 30.0
    num_ctx: int = 8192
    keep_alive: str = "30m"
    api_key: str = field(default="", repr=False)
    # Retry on invalid JSON only if at least this much of the budget remains.
    min_retry_budget_s: float = 5.0

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> LLMSettings:
        env = os.environ if env is None else env
        provider = env.get("LLM_PROVIDER", cls.provider).strip().lower()
        if provider not in ("ollama", "openai_compatible", "fake", "disabled"):
            raise ValueError(f"Unsupported LLM_PROVIDER: {provider!r}")
        return cls(
            provider=provider,  # type: ignore[arg-type]
            base_url=env.get("LLM_BASE_URL", cls.base_url).rstrip("/"),
            model=env.get("LLM_MODEL", cls.model),
            timeout_s=float(env.get("LLM_TIMEOUT_S", cls.timeout_s)),
            num_ctx=int(env.get("LLM_NUM_CTX", cls.num_ctx)),
            keep_alive=env.get("LLM_KEEP_ALIVE", cls.keep_alive),
            api_key=env.get("LLM_API_KEY", ""),
        )


class LLMProvider(Protocol):
    """Adapter contract. Implementations raise ProviderUnavailable, never other errors."""

    name: str
    model: str | None

    def generate(self, request: GenerationRequest, *, timeout_s: float) -> str:
        """Return the raw model text for `request`; the service parses and validates it."""
        ...

    def check(self, *, timeout_s: float) -> HealthStatus:
        """Report availability without generating text."""
        ...
