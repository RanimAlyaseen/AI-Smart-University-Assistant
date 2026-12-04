"""M8 public interface. Only M9 (assistant) and the platform layer may import this."""

from __future__ import annotations

from app.modules.ai_gateway.repository import DisabledProvider, FakeProvider
from app.modules.ai_gateway.schemas import (
    GenerationRequest,
    GenerationResult,
    LLMProvider,
    LLMSettings,
    ProviderUnavailable,
)
from app.modules.ai_gateway.service import (
    configure,
    generate_structured,
    get_provider,
    get_settings,
    llm_health,
    start_warm_up_in_background,
    warm_up,
)

__all__ = [
    "DisabledProvider",
    "FakeProvider",
    "GenerationRequest",
    "GenerationResult",
    "LLMProvider",
    "LLMSettings",
    "ProviderUnavailable",
    "configure",
    "generate_structured",
    "get_provider",
    "get_settings",
    "llm_health",
    "start_warm_up_in_background",
    "warm_up",
]
