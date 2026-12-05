"""M8 AI Gateway service: provider selection, time budget, retry, warm-up and health."""

from __future__ import annotations

import logging
import threading
import time
from typing import Any

from app.modules.ai_gateway.domain import check_schema_supported, parse_structured_output
from app.modules.ai_gateway.repository import (
    DisabledProvider,
    FakeProvider,
    OllamaAdapter,
    OpenAICompatibleAdapter,
)
from app.modules.ai_gateway.schemas import (
    GenerationRequest,
    GenerationResult,
    HealthStatus,
    LLMProvider,
    LLMSettings,
    ProviderUnavailable,
)

logger = logging.getLogger("app.ai_gateway")

HEALTH_CHECK_TIMEOUT_S = 2.0
# Warm-up runs once in the background and may pay the cold model load (86 s measured on the
# demo laptop on 4 Dec), so it gets a longer budget than a student question.
WARMUP_TIMEOUT_S = 180.0

_WARMUP_REQUEST = GenerationRequest(
    system_prompt="Reply with JSON only.",
    user_prompt='Return {"ok": true}.',
    output_schema={
        "type": "object",
        "properties": {"ok": {"type": "boolean"}},
        "required": ["ok"],
    },
)

_lock = threading.Lock()
_provider: LLMProvider | None = None
_settings: LLMSettings | None = None


def build_provider(settings: LLMSettings) -> LLMProvider:
    if settings.provider == "ollama":
        return OllamaAdapter(settings)
    if settings.provider == "fake":
        return FakeProvider(model="fake")
    if settings.provider == "disabled":
        return DisabledProvider(model=settings.model)
    return OpenAICompatibleAdapter(settings)


def configure(provider: LLMProvider | None, settings: LLMSettings | None = None) -> None:
    """Install a provider (tests, app startup). `None` resets to environment configuration."""
    global _provider, _settings
    with _lock:
        _provider = provider
        _settings = settings


def get_settings() -> LLMSettings:
    global _settings
    with _lock:
        if _settings is None:
            _settings = LLMSettings.from_env()
        return _settings


def get_provider() -> LLMProvider:
    global _provider
    settings = get_settings()
    with _lock:
        if _provider is None:
            _provider = build_provider(settings)
        return _provider


def generate_structured(
    request: GenerationRequest,
    *,
    provider: LLMProvider | None = None,
    settings: LLMSettings | None = None,
) -> GenerationResult:
    """Generate schema-shaped JSON within LLM_TIMEOUT_S, with one retry on invalid output.

    Raises ProviderUnavailable; M9 maps it to `degraded_cited_passages`.
    """
    provider = provider or get_provider()
    settings = settings or get_settings()
    check_schema_supported(request.output_schema)  # a schema we cannot enforce is a defect
    started = time.monotonic()
    deadline = started + settings.timeout_s
    attempts = 0
    while True:
        attempts += 1
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            _log_failure(provider, "provider_timeout", attempts, started)
            raise ProviderUnavailable("provider_timeout")
        try:
            data = parse_structured_output(
                provider.generate(request, timeout_s=remaining), request.output_schema
            )
        except ProviderUnavailable as exc:
            can_retry = (
                exc.reason == "output_invalid"
                and attempts == 1
                and deadline - time.monotonic() >= settings.min_retry_budget_s
            )
            if can_retry:
                continue
            _log_failure(provider, exc.reason, attempts, started)
            raise
        except Exception as exc:  # an adapter defect must still degrade, not crash
            _log_failure(provider, "provider_error", attempts, started)
            raise ProviderUnavailable("provider_error", type(exc).__name__) from exc
        if time.monotonic() > deadline:  # valid but late output is still a timeout (RAG-06)
            _log_failure(provider, "provider_timeout", attempts, started)
            raise ProviderUnavailable("provider_timeout", "output arrived after the deadline")
        latency_ms = int((time.monotonic() - started) * 1000)
        logger.info(
            "llm_generation ok provider=%s model=%s attempts=%d latency_ms=%d",
            provider.name,
            provider.model,
            attempts,
            latency_ms,
        )
        return GenerationResult(
            data=data, model=provider.model, attempts=attempts, latency_ms=latency_ms
        )


def _log_failure(provider: LLMProvider, reason: str, attempts: int, started: float) -> None:
    # Never log the question, prompt or model output (checklist M8, PR-08).
    logger.warning(
        "llm_generation failed provider=%s model=%s reason=%s attempts=%d latency_ms=%d",
        provider.name,
        provider.model,
        reason,
        attempts,
        int((time.monotonic() - started) * 1000),
    )


def llm_health(provider: LLMProvider | None = None) -> dict[str, Any]:
    """`/health` fields `llm_provider` and `llm_model` (openapi.yaml 0.2.2)."""
    provider = provider or get_provider()
    try:
        status: HealthStatus = provider.check(timeout_s=HEALTH_CHECK_TIMEOUT_S)
    except Exception:  # health must never raise
        status = "unreachable"
    return {"llm_provider": status, "llm_model": provider.model}


def warm_up(provider: LLMProvider | None = None) -> HealthStatus:
    """Check the model is present, then load it with one short generation (Blueprint 7.6.2)."""
    provider = provider or get_provider()
    status = llm_health(provider)["llm_provider"]
    if status != "ok":
        logger.warning("llm_warmup skipped provider=%s status=%s", provider.name, status)
        return status
    started = time.monotonic()
    try:
        provider.generate(_WARMUP_REQUEST, timeout_s=WARMUP_TIMEOUT_S)
    except ProviderUnavailable as exc:
        logger.warning("llm_warmup failed provider=%s reason=%s", provider.name, exc.reason)
        return "unreachable" if exc.reason in ("provider_error", "provider_timeout") else status
    logger.info(
        "llm_warmup ok provider=%s model=%s latency_ms=%d",
        provider.name,
        provider.model,
        int((time.monotonic() - started) * 1000),
    )
    return "ok"


def start_warm_up_in_background() -> threading.Thread:
    thread = threading.Thread(target=warm_up, name="llm-warmup", daemon=True)
    thread.start()
    return thread
