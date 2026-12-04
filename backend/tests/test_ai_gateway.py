"""M8 AI Gateway tests. No real model: FakeProvider plus a local stub of the Ollama API."""

from __future__ import annotations

import json
import logging
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.modules.ai_gateway.public import (
    DisabledProvider,
    FakeProvider,
    GenerationRequest,
    LLMSettings,
    ProviderUnavailable,
    configure,
    generate_structured,
    llm_health,
    warm_up,
)
from app.modules.ai_gateway.repository import OllamaAdapter
from app.modules.ai_gateway.service import build_provider

SCHEMA = {
    "type": "object",
    "properties": {"status": {"type": "string"}, "claims": {"type": "array"}},
    "required": ["status", "claims"],
}
SECRET_QUESTION = "SECRET-QUESTION-TEXT what is the attendance rule"
REQUEST = GenerationRequest(
    system_prompt="Answer only from the excerpts.",
    user_prompt=SECRET_QUESTION,
    output_schema=SCHEMA,
)
VALID = {"status": "answered", "claims": []}


@pytest.fixture(autouse=True)
def _reset_gateway():
    configure(None)
    yield
    configure(None)


# --- settings and provider selection -------------------------------------------------


def test_settings_defaults_match_blueprint_7_5():
    s = LLMSettings.from_env({})
    assert (s.provider, s.base_url, s.model) == ("ollama", "http://127.0.0.1:11434", "qwen3:4b")
    assert (s.timeout_s, s.num_ctx, s.keep_alive) == (30.0, 8192, "30m")


def test_settings_reject_unknown_provider():
    with pytest.raises(ValueError):
        LLMSettings.from_env({"LLM_PROVIDER": "paid_api"})


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("ollama", "ollama"),
        ("fake", "fake"),
        ("disabled", "disabled"),
        ("openai_compatible", "openai_compatible"),
    ],
)
def test_build_provider(name, expected):
    assert build_provider(LLMSettings(provider=name)).name == expected


# --- generate_structured: retry, budget, failure reasons -----------------------------


def test_fake_provider_success():
    fake = FakeProvider([VALID])
    result = generate_structured(REQUEST, provider=fake, settings=LLMSettings())
    assert result.data == VALID
    assert result.attempts == 1


def test_one_retry_on_invalid_json_then_success():
    fake = FakeProvider(["not json", VALID])
    result = generate_structured(REQUEST, provider=fake, settings=LLMSettings())
    assert result.attempts == 2
    assert result.data == VALID


def test_invalid_json_twice_is_output_invalid():
    fake = FakeProvider(["not json", '{"status": "answered"}', VALID])
    with pytest.raises(ProviderUnavailable) as exc:
        generate_structured(REQUEST, provider=fake, settings=LLMSettings())
    assert exc.value.reason == "output_invalid"
    assert exc.value.degradation_reason == "output_invalid"
    assert len(fake.requests) == 2  # exactly one retry


def test_no_retry_when_budget_is_too_small():
    fake = FakeProvider(["not json", VALID])
    settings = LLMSettings(timeout_s=1.0, min_retry_budget_s=5.0)
    with pytest.raises(ProviderUnavailable) as exc:
        generate_structured(REQUEST, provider=fake, settings=settings)
    assert exc.value.reason == "output_invalid"
    assert len(fake.requests) == 1


@pytest.mark.parametrize("reason", ["provider_error", "provider_timeout", "provider_disabled"])
def test_provider_failures_are_not_retried(reason):
    fake = FakeProvider([ProviderUnavailable(reason), VALID])
    with pytest.raises(ProviderUnavailable) as exc:
        generate_structured(REQUEST, provider=fake, settings=LLMSettings())
    assert exc.value.reason == reason
    assert len(fake.requests) == 1


def test_model_missing_maps_to_api_provider_error():
    assert ProviderUnavailable("model_missing").degradation_reason == "provider_error"


def test_adapter_defect_degrades_instead_of_crashing():
    class Broken(FakeProvider):
        def generate(self, request, *, timeout_s):
            raise KeyError("bug")

    with pytest.raises(ProviderUnavailable) as exc:
        generate_structured(REQUEST, provider=Broken(), settings=LLMSettings())
    assert exc.value.reason == "provider_error"


def test_disabled_provider():
    with pytest.raises(ProviderUnavailable) as exc:
        generate_structured(REQUEST, provider=DisabledProvider(), settings=LLMSettings())
    assert exc.value.reason == "provider_disabled"
    assert llm_health(DisabledProvider("qwen3:4b")) == {
        "llm_provider": "disabled",
        "llm_model": "qwen3:4b",
    }


def test_logs_never_contain_question_or_output(caplog):
    caplog.set_level(logging.DEBUG)
    leaked = {"status": "answered", "claims": [{"text": "SECRET-MODEL-OUTPUT"}]}
    generate_structured(REQUEST, provider=FakeProvider([leaked]), settings=LLMSettings())
    with pytest.raises(ProviderUnavailable):
        generate_structured(
            REQUEST, provider=FakeProvider(["SECRET-MODEL-OUTPUT"] * 2), settings=LLMSettings()
        )
    assert "SECRET-QUESTION-TEXT" not in caplog.text
    assert "SECRET-MODEL-OUTPUT" not in caplog.text
    assert "Answer only from" not in caplog.text


# --- OllamaAdapter against a local stub server ---------------------------------------


class _StubOllama(BaseHTTPRequestHandler):
    mode = "ok"
    last_body: dict | None = None

    def log_message(self, *args):  # keep test output clean
        pass

    def _send(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/tags":
            self._send(200, {"models": [{"name": "qwen3:4b", "model": "qwen3:4b"}]})

    def do_POST(self):
        length = int(self.headers["Content-Length"])
        type(self).last_body = json.loads(self.rfile.read(length))
        mode = type(self).mode
        if mode == "slow":
            time.sleep(1.5)
            self._send(200, {"message": {"content": json.dumps(VALID)}})
        elif mode == "missing":
            self._send(404, {"error": "model 'qwen3:4b' not found"})
        elif mode == "server_error":
            self._send(500, {"error": "boom"})
        elif mode == "trickle":  # headers at once, then one byte every 0.1 s for 5 s
            self.send_response(200)
            self.send_header("Content-Length", "50")
            self.end_headers()
            for _ in range(50):
                self.wfile.write(b" ")
                self.wfile.flush()
                time.sleep(0.1)
        elif mode == "bad_json":
            self._send(200, {"message": {"content": "I think the answer is..."}})
        else:
            self._send(200, {"message": {"content": json.dumps(VALID)}})


class _QuietServer(ThreadingHTTPServer):
    def handle_error(self, request, client_address):  # client hung up after a timeout
        pass


@pytest.fixture
def stub_ollama():
    server = _QuietServer(("127.0.0.1", 0), _StubOllama)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    _StubOllama.mode = "ok"
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


def _adapter(url, **kw):
    return OllamaAdapter(LLMSettings(base_url=url, **kw))


def test_ollama_request_follows_blueprint_7_1(stub_ollama):
    text = _adapter(stub_ollama).generate(REQUEST, timeout_s=5)
    assert json.loads(text) == VALID
    body = _StubOllama.last_body
    assert body["model"] == "qwen3:4b"
    assert body["format"] == SCHEMA
    assert body["stream"] is False
    assert body["think"] is False
    assert body["keep_alive"] == "30m"
    assert body["options"] == {"temperature": 0, "num_ctx": 8192}


@pytest.mark.parametrize(
    ("mode", "reason"),
    [
        ("missing", "model_missing"),
        ("server_error", "provider_error"),
        ("bad_json", "output_invalid"),
    ],
)
def test_ollama_failure_mapping(stub_ollama, mode, reason):
    _StubOllama.mode = mode
    with pytest.raises(ProviderUnavailable) as exc:
        generate_structured(REQUEST, provider=_adapter(stub_ollama), settings=LLMSettings())
    assert exc.value.reason == reason


def test_ollama_timeout(stub_ollama):
    _StubOllama.mode = "slow"
    with pytest.raises(ProviderUnavailable) as exc:
        _adapter(stub_ollama).generate(REQUEST, timeout_s=0.3)
    assert exc.value.reason == "provider_timeout"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_ollama_unreachable():
    # Windows retries a refused loopback connect for about 2 s, so give it room to see
    # the refusal (provider_error) rather than our own timeout.
    adapter = _adapter(f"http://127.0.0.1:{_free_port()}")
    with pytest.raises(ProviderUnavailable) as exc:
        adapter.generate(REQUEST, timeout_s=10)
    assert exc.value.reason == "provider_error"
    assert adapter.check(timeout_s=1) == "unreachable"


def test_ollama_health_model_present_and_missing(stub_ollama):
    assert _adapter(stub_ollama).check(timeout_s=2) == "ok"
    assert _adapter(stub_ollama, model="qwen3:8b").check(timeout_s=2) == "model_missing"


def test_warm_up(stub_ollama):
    assert warm_up(_adapter(stub_ollama)) == "ok"
    assert warm_up(_adapter(stub_ollama, model="qwen3:8b")) == "model_missing"


# --- /health ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("provider", "status", "llm_provider"),
    [
        (FakeProvider(model="qwen3:4b"), "ok", "ok"),
        (FakeProvider(model="qwen3:4b", health="model_missing"), "degraded", "model_missing"),
        (DisabledProvider("qwen3:4b"), "degraded", "disabled"),
    ],
)
def test_health_reports_llm_fields(provider, status, llm_provider):
    configure(provider, LLMSettings(provider="fake"))
    body = TestClient(create_app()).get("/health").json()
    assert body["status"] == status
    assert body["llm_provider"] == llm_provider
    assert body["llm_model"] == "qwen3:4b"
    assert body["version"] == "0.2.2"


# --- review corrections RAG-03 (full schema validation) and RAG-06 (deadline) ----------------

STRICT = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": ["answered", "insufficient_evidence"]},
        "claims": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"text": {"type": "string", "minLength": 1, "maxLength": 20}},
                "required": ["text"],
            },
        },
        "note": {"type": ["string", "null"]},
    },
    "required": ["status", "claims"],
}
STRICT_REQUEST = GenerationRequest(system_prompt="s", user_prompt="u", output_schema=STRICT)


@pytest.mark.parametrize(
    "bad",
    [
        {"status": "bogus", "claims": []},
        {"status": "answered", "claims": [{"text": 2}]},
        {"status": "answered", "claims": [{"text": ""}]},
        {"status": "answered", "claims": [{"text": "SECRETMODELTEXT is far too long"}]},
        {"status": "answered", "claims": [{}]},
        {"status": "answered", "claims": "none"},
        {"status": "answered", "claims": [], "note": 5},
        {"status": True, "claims": []},
    ],
)
def test_rag03_full_schema_violation_retries_once_then_output_invalid(bad):
    fake = FakeProvider([bad, bad])
    with pytest.raises(ProviderUnavailable) as exc:
        generate_structured(STRICT_REQUEST, provider=fake, settings=LLMSettings())
    assert exc.value.reason == "output_invalid"
    assert len(fake.requests) == 2
    assert "SECRETMODELTEXT" not in str(exc.value.detail)


def test_rag03_schema_violation_then_valid_succeeds():
    good = {"status": "answered", "claims": [{"text": "ok"}], "note": None}
    fake = FakeProvider([{"status": "bogus", "claims": []}, good])
    result = generate_structured(STRICT_REQUEST, provider=fake, settings=LLMSettings())
    assert (result.data, result.attempts) == (good, 2)


def test_rag03_unsupported_schema_keyword_is_rejected():
    from app.modules.ai_gateway.domain import check_schema_supported

    check_schema_supported(STRICT)
    with pytest.raises(ValueError):
        check_schema_supported({"type": "string", "pattern": "^x$"})
    request = GenerationRequest("s", "u", {"type": "object", "oneOf": []})
    with pytest.raises(ValueError):
        generate_structured(request, provider=FakeProvider([VALID]), settings=LLMSettings())


def test_rag03_assistant_schema_is_fully_supported():
    from app.modules.ai_gateway.domain import check_schema_supported
    from app.modules.assistant.schemas import MODEL_OUTPUT_SCHEMA

    check_schema_supported(MODEL_OUTPUT_SCHEMA)


class _Clock:
    def __init__(self):
        self.now = 1000.0

    def monotonic(self):
        return self.now


class _TimedProvider(FakeProvider):
    """Each call takes a scripted number of (fake) seconds; records the budget it was given."""

    def __init__(self, clock, script):
        super().__init__([out for _, out in script])
        self._clock, self._durations, self.budgets = clock, [d for d, _ in script], []

    def generate(self, request, *, timeout_s):
        self.budgets.append(timeout_s)
        self._clock.now += self._durations.pop(0)
        return super().generate(request, timeout_s=timeout_s)


@pytest.fixture
def clock(monkeypatch):
    from app.modules.ai_gateway import service as gateway_service

    c = _Clock()
    monkeypatch.setattr(gateway_service, "time", c)
    return c


def _run(clock, script, **settings):
    provider = _TimedProvider(clock, script)
    try:
        return provider, generate_structured(
            REQUEST, provider=provider, settings=LLMSettings(**settings)
        )
    except ProviderUnavailable as exc:
        return provider, exc


def test_rag06_valid_output_after_deadline_is_timeout(clock):
    _, result = _run(clock, [(31, VALID)])
    assert isinstance(result, ProviderUnavailable) and result.reason == "provider_timeout"


def test_rag06_valid_output_at_deadline_is_accepted(clock):
    _, result = _run(clock, [(30, VALID)])
    assert result.data == VALID


def test_rag06_retry_gets_only_the_remaining_budget(clock):
    provider, result = _run(clock, [(20, "not json"), (5, VALID)])
    assert result.attempts == 2
    assert provider.budgets == [30, 10]


def test_rag06_no_retry_below_minimum_budget(clock):
    provider, result = _run(clock, [(26, "not json"), (1, VALID)])
    assert isinstance(result, ProviderUnavailable) and result.reason == "output_invalid"
    assert len(provider.budgets) == 1


def test_rag06_late_retry_is_timeout(clock):
    _, result = _run(clock, [(20, "not json"), (11, VALID)])
    assert isinstance(result, ProviderUnavailable) and result.reason == "provider_timeout"


def test_rag06_trickling_server_cannot_exceed_the_budget(stub_ollama):
    """urllib's timeout is per socket read; a server sending a byte every 0.1 s never trips
    it. The total deadline must still stop the call."""
    _StubOllama.mode = "trickle"
    started = time.monotonic()
    with pytest.raises(ProviderUnavailable) as exc:
        _adapter(stub_ollama).generate(REQUEST, timeout_s=0.5)
    assert exc.value.reason == "provider_timeout"
    assert time.monotonic() - started < 1.5
