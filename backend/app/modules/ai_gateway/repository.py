"""M8 provider adapters (the gateway's outbound I/O).

Every adapter turns its own failures into ProviderUnavailable(reason). Nothing here logs
question text, prompts or model output.
"""

from __future__ import annotations

import json
import socket
import urllib.error
import urllib.request
from collections.abc import Iterable
from typing import Any

from app.modules.ai_gateway.schemas import (
    GenerationRequest,
    HealthStatus,
    LLMSettings,
    ProviderUnavailable,
)

# Loopback calls must never go through a system proxy.
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _is_timeout(exc: BaseException) -> bool:
    reason = getattr(exc, "reason", None)
    return isinstance(exc, TimeoutError | socket.timeout) or isinstance(
        reason, TimeoutError | socket.timeout
    )


class OllamaAdapter:
    """Ollama `/api/chat` with structured output (Blueprint 7.1 step 6, 7.6)."""

    name = "ollama"

    def __init__(self, settings: LLMSettings) -> None:
        self._settings = settings
        self.model: str | None = settings.model

    def _request(
        self, path: str, payload: dict[str, Any] | None, timeout_s: float
    ) -> dict[str, Any]:
        url = f"{self._settings.base_url}{path}"
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="GET" if payload is None else "POST",
        )
        try:
            with _OPENER.open(req, timeout=max(timeout_s, 0.001)) as resp:
                body = resp.read()
        except urllib.error.HTTPError as exc:
            text = exc.read().decode("utf-8", "replace").lower()
            if exc.code == 404 and "not found" in text:
                raise ProviderUnavailable("model_missing", f"HTTP {exc.code}") from exc
            raise ProviderUnavailable("provider_error", f"HTTP {exc.code}") from exc
        except (urllib.error.URLError, OSError) as exc:
            if _is_timeout(exc):
                raise ProviderUnavailable("provider_timeout") from exc
            raise ProviderUnavailable("provider_error", type(exc).__name__) from exc
        try:
            envelope = json.loads(body)
        except ValueError as exc:
            raise ProviderUnavailable("provider_error", "invalid response envelope") from exc
        if not isinstance(envelope, dict):
            raise ProviderUnavailable("provider_error", "invalid response envelope")
        return envelope

    def generate(self, request: GenerationRequest, *, timeout_s: float) -> str:
        s = self._settings
        payload = {
            "model": s.model,
            "messages": [
                {"role": "system", "content": request.system_prompt},
                {"role": "user", "content": request.user_prompt},
            ],
            "format": dict(request.output_schema),
            "stream": False,
            "think": False,
            "keep_alive": s.keep_alive,
            "options": {"temperature": 0, "num_ctx": s.num_ctx},
        }
        envelope = self._request("/api/chat", payload, timeout_s)
        if envelope.get("error"):
            raise ProviderUnavailable("provider_error", "provider returned an error")
        content = (envelope.get("message") or {}).get("content")
        if not isinstance(content, str):
            raise ProviderUnavailable("output_invalid", "no message content")
        return content

    def check(self, *, timeout_s: float) -> HealthStatus:
        try:
            tags = self._request("/api/tags", None, timeout_s)
        except ProviderUnavailable:
            return "unreachable"
        names = {m.get("name") for m in tags.get("models", []) if isinstance(m, dict)}
        names |= {m.get("model") for m in tags.get("models", []) if isinstance(m, dict)}
        return "ok" if self._settings.model in names else "model_missing"


class FakeProvider:
    """Deterministic provider for tests and CI (`LLM_PROVIDER=fake`).

    Each scripted item is a dict (returned), a str (parsed like raw model text) or a
    ProviderUnavailable (raised). With no script, every call raises output_invalid.
    """

    name = "fake"

    def __init__(
        self,
        responses: Iterable[dict[str, Any] | str | ProviderUnavailable] = (),
        *,
        model: str = "fake",
        health: HealthStatus = "ok",
    ) -> None:
        self._responses = list(responses)
        self.model: str | None = model
        self.health: HealthStatus = health
        self.requests: list[GenerationRequest] = []

    def generate(self, request: GenerationRequest, *, timeout_s: float) -> str:
        self.requests.append(request)
        if not self._responses:
            raise ProviderUnavailable("output_invalid", "fake provider has no scripted response")
        item = self._responses.pop(0)
        if isinstance(item, ProviderUnavailable):
            raise item
        return item if isinstance(item, str) else json.dumps(item)

    def check(self, *, timeout_s: float) -> HealthStatus:
        return self.health


class DisabledProvider:
    """`LLM_PROVIDER=disabled`: always degraded, never calls a model."""

    name = "disabled"

    def __init__(self, model: str | None = None) -> None:
        self.model = model

    def generate(self, request: GenerationRequest, *, timeout_s: float) -> str:
        raise ProviderUnavailable("provider_disabled")

    def check(self, *, timeout_s: float) -> HealthStatus:
        return "disabled"


class OpenAICompatibleAdapter:
    """Free-tier contingency (Blueprint 7.6.3). Stub only: not reached unless the selection
    rule fails for both local models and a privacy review has been done."""

    name = "openai_compatible"

    def __init__(self, settings: LLMSettings) -> None:
        self.model: str | None = settings.model

    def generate(self, request: GenerationRequest, *, timeout_s: float) -> str:
        raise ProviderUnavailable("provider_error", "openai_compatible adapter not implemented")

    def check(self, *, timeout_s: float) -> HealthStatus:
        return "not_checked"
