"""M9 Assistant tests with FakeProvider (no real model). Each row of the API semantics table
(Blueprint 7.1) and of the failure table (7.3) has a test; SEM-03/04/06/08/09/10 are asserted
on real responses."""

from __future__ import annotations

import logging
import re

import pytest
from fastapi.testclient import TestClient

from app.core.db import get_db
from app.core.http_contract import ProblemDetailError
from app.main import create_app
from app.modules.ai_gateway.public import FakeProvider, ProviderUnavailable
from app.modules.ai_gateway.public import configure as configure_gateway
from app.modules.assistant import service
from app.modules.assistant.domain import (
    build_user_prompt,
    contains_personal_data,
    normalise,
    numbers_in,
)
from app.modules.assistant.service import RateLimiter, answer_question
from app.modules.retrieval.public import (
    RegulationVersionRef,
    RetrievalUnavailable,
    RetrievedSection,
)

VERSION = RegulationVersionRef(
    reference_version_id="7f1c2b9e-0000-4000-8000-000000000003",
    reference_key="SYN-REG-EN",
    version_label="synthetic-demo-1",
    document_title="Synthetic test regulation (not official text)",
    language="en",
    is_synthetic=True,
)
DIRECTIVE = RegulationVersionRef(
    reference_version_id="7f1c2b9e-0000-4000-8000-000000000004",
    reference_key="SYN-FACULTY-DIRECTIVE-EN",
    version_label="synthetic-demo-1",
    document_title="Synthetic faculty directive (not official text)",
    language="en",
    is_synthetic=True,
)


def _section(key, article, heading, body, rank=0.4, version=VERSION, n=0):
    return RetrievedSection(
        section_id=f"9a9a0000-0000-4000-8000-{n:012d}",
        section_key=key,
        article_no=article,
        heading=heading,
        body=body,
        rank=rank,
        version=version,
    )


REPEAT = _section(
    "ART-30",
    "30",
    "Repeated courses",
    "When a student repeats a course, only the grade of the latest attempt is used in the "
    "cumulative grade point average. Earlier grades remain on the transcript.",
    n=30,
)
ATTEND = _section(
    "ART-12",
    "12",
    "Attendance",
    "Students must attend at least seventy percent of theoretical classes and eighty percent "
    "of practical sessions.",
    rank=0.2,
    n=12,
)
GRADUATE = _section(
    "ART-33",
    "33",
    "Graduation",
    "To graduate, a student must obtain at least two hundred forty ECTS.",
    rank=0.1,
    n=33,
)
DIRECTIVE_REPEAT = _section(
    "DIR-4",
    "4",
    "Repeated courses (faculty directive)",
    "For repeated courses, the highest grade obtained in any attempt is used in the cumulative "
    "grade point average.",
    rank=0.39,
    version=DIRECTIVE,
    n=104,
)
SECTIONS = [REPEAT, ATTEND, GRADUATE]
Q = "Which grade counts if I repeat a course?"


@pytest.fixture(autouse=True)
def _reset(monkeypatch):
    configure_gateway(None)
    service.rate_limiter = RateLimiter()
    yield
    configure_gateway(None)


@pytest.fixture
def sections(monkeypatch):
    holder = {"value": list(SECTIONS), "calls": 0}

    def fake_retrieve(db, question, *, language="en", as_of=None):
        holder["calls"] += 1
        return holder["value"]

    monkeypatch.setattr(service, "retrieve", fake_retrieve)
    return holder


def _ask(provider, question=Q):
    return answer_question(None, question, provider=provider)


def _claim(text, *sources):
    return {"text": text, "sources": [{"source": s, "quote": q} for s, q in sources]}


def _out(status="answered", claims=(), conflict=None, clarification=None):
    return {
        "status": status,
        "claims": list(claims),
        "conflict": conflict,
        "clarification_question": clarification,
    }


GOOD = _out(
    claims=[
        _claim(
            "When you repeat a course, only the grade of your latest attempt is used in the "
            "cumulative GPA.",
            (
                "S1",
                "only the grade of the latest attempt is used in the cumulative "
                "grade point average",
            ),
        )
    ]
)


def assert_semantics(a):
    """Blueprint 7.1 semantics table plus SEM-03/04/06/08/09/10."""
    d = a.model_dump()
    s = d["answer_status"]
    assert d["advisory"]["is_advisory"] is True
    if s == "answered":
        assert d["generation_mode"] == "llm_grounded" and d["claims"] and d["citations"]
        assert d["answer_text"] == " ".join(
            f"{k['text']} [{', '.join(k['citation_ids'])}]" for k in d["claims"]
        )
        used = {i for k in d["claims"] for i in k["citation_ids"]}
        assert used == {c["citation_id"] for c in d["citations"]}
        assert not d["retrieved_passages"] and d["conflict"] is None
        assert d["degradation_reason"] is None
    elif s == "insufficient_evidence":
        assert d["generation_mode"] in ("none", "llm_grounded")
        assert d["answer_text"] is None and not d["claims"] and not d["citations"]
        assert not d["retrieved_passages"] and d["conflict"] is None
        assert d["uncertainty_notice"]
    elif s == "conflicting_evidence":
        assert d["generation_mode"] == "llm_grounded" and d["answer_text"] is None
        assert not d["claims"] and len(d["citations"]) >= 2 and not d["retrieved_passages"]
        assert set(d["conflict"]["citation_ids"]) == {c["citation_id"] for c in d["citations"]}
        assert len({c["section_id"] for c in d["citations"]}) == len(d["citations"])
        assert d["uncertainty_notice"]
    elif s == "clarification_needed":
        assert d["generation_mode"] == "llm_grounded" and d["answer_text"] is None
        assert not d["claims"] and not d["citations"] and not d["retrieved_passages"]
        assert d["clarification_question"]
    elif s == "degraded_cited_passages":
        assert d["generation_mode"] == "fallback_cited_passages"
        assert d["answer_text"] is None and not d["claims"] and not d["citations"]
        assert d["retrieved_passages"] and d["degradation_reason"] and d["uncertainty_notice"]
    for c in d["citations"]:
        section = next(x for x in [*SECTIONS, DIRECTIVE_REPEAT] if x.section_id == c["section_id"])
        assert normalise(c["quote"]) in normalise(f"{section.heading} {section.body}")


# --- personal-data screen and gate --------------------------------------------------------


@pytest.mark.parametrize(
    "q",
    [
        "My email is ali.veli@example.com, which grade counts?",
        "My ID is 12345678901, can I repeat a course?",
        "Student 220911045 asks: which grade counts?",
    ],
)
def test_personal_data_rejected_before_retrieval_and_model(sections, q):
    fake = FakeProvider([GOOD])
    with pytest.raises(ProblemDetailError) as exc:
        _ask(fake, q)
    assert getattr(exc.value, "code", None) == "PERSONAL_DATA_DETECTED"
    assert exc.value.status == 422
    assert sections["calls"] == 0 and fake.requests == []


def test_screen_allows_normal_numbers():
    assert not contains_personal_data("Do I need 240 ECTS and 70% attendance in 2026?")


def test_gate_no_section_means_no_model_call(sections):
    sections["value"] = []
    fake = FakeProvider([GOOD])
    a = _ask(fake)
    assert (a.answer_status, a.generation_mode) == ("insufficient_evidence", "none")
    assert a.checks.retrieval_relevance == "failed"
    assert a.checks.citation_integrity == "not_evaluated"
    assert fake.requests == []
    assert_semantics(a)


def test_retrieval_unavailable_is_503(sections, monkeypatch):
    def boom(*a, **k):
        raise RetrievalUnavailable("no M5")

    monkeypatch.setattr(service, "retrieve", boom)
    with pytest.raises(ProblemDetailError) as exc:
        _ask(FakeProvider([GOOD]))
    assert exc.value.status == 503


# --- answered and withheld ------------------------------------------------------------------


def test_answered_with_verbatim_quote(sections):
    a = _ask(FakeProvider([GOOD]))
    assert (a.answer_status, a.generation_mode) == ("answered", "llm_grounded")
    assert a.citations[0].citation_id == "C1" and a.citations[0].section_key == "ART-30"
    assert a.citations[0].document.reference_key == "SYN-REG-EN"
    assert a.answer_text.endswith("[C1]")
    assert a.checks.model_dump() == {
        "retrieval_relevance": "passed",
        "source_status": "passed",
        "applicability": "passed",
        "evidence_sufficiency": "passed",
        "citation_integrity": "passed",
        "quote_support": "passed",
        "numeric_consistency": "passed",
        "conflict_check": "none_detected",
    }
    assert_semantics(a)


def test_quote_match_ignores_case_and_whitespace(sections):
    out = _out(
        claims=[
            _claim("The latest attempt counts.", ("S1", "ONLY the grade   of the latest\nattempt"))
        ]
    )
    assert _ask(FakeProvider([out])).answer_status == "answered"


def test_shared_quote_gets_one_citation_id_and_every_citation_is_used(sections):
    q = ("S1", "only the grade of the latest attempt is used")
    out = _out(
        claims=[
            _claim("Only the latest attempt counts.", q),
            _claim(
                "Earlier grades stay on the transcript.",
                q,
                ("S1", "Earlier grades remain on the transcript"),
            ),
        ]
    )
    a = _ask(FakeProvider([out]))
    assert [c.citation_id for c in a.citations] == ["C1", "C2"]
    assert [k.citation_ids for k in a.claims] == [["C1"], ["C1", "C2"]]
    assert_semantics(a)


def test_numbers_written_as_words_are_consistent(sections):
    out = _out(
        claims=[
            _claim(
                "You must attend 70% of theoretical classes.",
                ("S2", "at least seventy percent of theoretical classes"),
            )
        ]
    )
    a = _ask(FakeProvider([out]))
    assert a.answer_status == "answered" and a.checks.numeric_consistency == "passed"


@pytest.mark.parametrize(
    ("out", "failed_check"),
    [
        (_out(claims=[_claim("Latest counts.", ("S9", "latest attempt"))]), "citation_integrity"),
        (_out(claims=[_claim("Latest counts.")]), "citation_integrity"),
        (
            _out(claims=[_claim("Latest counts [S1].", ("S1", "latest attempt"))]),
            "citation_integrity",
        ),
        (_out(claims=[]), "citation_integrity"),
        (
            _out(claims=[_claim("The best grade counts.", ("S1", "the best grade is used"))]),
            "quote_support",
        ),
        (
            _out(
                claims=[
                    _claim(
                        "You must attend 60% of theoretical classes.",
                        ("S2", "at least seventy percent of theoretical classes"),
                    )
                ]
            ),
            "numeric_consistency",
        ),
        (
            _out(
                claims=[
                    _claim(
                        "You need 250 ECTS to graduate.",
                        ("S3", "obtain at least two hundred forty ECTS"),
                    )
                ]
            ),
            "numeric_consistency",
        ),
    ],
)
def test_any_failed_check_withholds_the_whole_answer(sections, out, failed_check):
    a = _ask(FakeProvider([out]))
    assert (a.answer_status, a.generation_mode) == ("insufficient_evidence", "llm_grounded")
    assert getattr(a.checks, failed_check) == "failed"
    assert_semantics(a)


def test_one_bad_claim_withholds_the_good_one(sections):
    out = _out(
        claims=[
            GOOD["claims"][0],
            _claim("Old grades are deleted.", ("S1", "old grades are deleted")),
        ]
    )
    a = _ask(FakeProvider([out]))
    assert a.answer_status == "insufficient_evidence" and a.claims == []


def test_model_declined(sections):
    a = _ask(FakeProvider([_out("insufficient_evidence")]))
    assert (a.answer_status, a.generation_mode) == ("insufficient_evidence", "llm_grounded")
    assert a.checks.evidence_sufficiency == "failed"
    assert a.checks.citation_integrity == "not_evaluated"
    assert_semantics(a)


# --- conflict and clarification ---------------------------------------------------------------

CONFLICT_OUT = _out(
    "conflicting_evidence",
    claims=[
        _claim(
            "The regulation uses the latest attempt.",
            ("S1", "only the grade of the latest attempt is used"),
        ),
        _claim(
            "The directive uses the highest grade.",
            ("S2", "the highest grade obtained in any attempt is used"),
        ),
    ],
    conflict={"sources": ["S1", "S2"], "explanation": "Latest attempt versus highest grade."},
)


def test_conflicting_evidence_verified(sections):
    sections["value"] = [REPEAT, DIRECTIVE_REPEAT]
    a = _ask(FakeProvider([CONFLICT_OUT]))
    assert (a.answer_status, a.generation_mode) == ("conflicting_evidence", "llm_grounded")
    assert a.checks.conflict_check == "conflict_detected"
    assert [c.document.reference_key for c in a.citations] == [
        "SYN-REG-EN",
        "SYN-FACULTY-DIRECTIVE-EN",
    ]
    assert_semantics(a)


@pytest.mark.parametrize(
    "conflict",
    [
        {"sources": ["S1"], "explanation": "x"},
        {"sources": ["S1", "S1"], "explanation": "x"},
        {"sources": ["S1", "S5"], "explanation": "x"},
    ],
)
def test_unverifiable_conflict_is_withheld(sections, conflict):
    sections["value"] = [REPEAT, DIRECTIVE_REPEAT]
    out = dict(CONFLICT_OUT, conflict=conflict)
    a = _ask(FakeProvider([out]))
    assert a.answer_status == "insufficient_evidence"
    assert_semantics(a)


def test_conflict_without_verbatim_quotes_is_withheld(sections):
    sections["value"] = [REPEAT, DIRECTIVE_REPEAT]
    out = dict(CONFLICT_OUT, claims=[])
    assert _ask(FakeProvider([out])).answer_status == "insufficient_evidence"


def test_clarification_needed(sections):
    a = _ask(
        FakeProvider(
            [_out("clarification_needed", clarification="Do you mean a course or an exam?")]
        )
    )
    assert a.answer_status == "clarification_needed"
    assert a.clarification_question == "Do you mean a course or an exam?"
    assert_semantics(a)
    empty = _ask(FakeProvider([_out("clarification_needed", clarification="  ")]))
    assert empty.answer_status == "insufficient_evidence"


# --- degraded mode (Blueprint 7.3) ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("failure", "reason"),
    [
        (ProviderUnavailable("provider_timeout"), "provider_timeout"),
        (ProviderUnavailable("provider_error"), "provider_error"),
        (ProviderUnavailable("model_missing"), "provider_error"),
        (ProviderUnavailable("provider_disabled"), "provider_disabled"),
    ],
)
def test_provider_failures_degrade_to_cited_passages(sections, failure, reason):
    a = _ask(FakeProvider([failure]))
    assert (a.answer_status, a.generation_mode) == (
        "degraded_cited_passages",
        "fallback_cited_passages",
    )
    assert a.degradation_reason == reason
    assert [p.passage_id for p in a.retrieved_passages] == ["P1", "P2", "P3"]
    assert a.retrieved_passages[0].excerpt == REPEAT.body
    assert_semantics(a)


def test_invalid_json_twice_degrades_output_invalid(sections):
    a = _ask(FakeProvider(["not json", "still not json"]))
    assert a.degradation_reason == "output_invalid"


def test_validator_defect_degrades_checks_unavailable(sections, monkeypatch):
    def broken(*a, **k):
        raise RuntimeError("bug")

    monkeypatch.setattr(service, "validate_output", broken)
    a = _ask(FakeProvider([GOOD]))
    assert (a.answer_status, a.degradation_reason) == (
        "degraded_cited_passages",
        "checks_unavailable",
    )


# --- prompt, privacy, API -------------------------------------------------------------------------


def test_prompt_labels_at_most_six_excerpts():
    many = [_section(f"ART-{i}", str(i), f"H{i}", f"Body {i}", n=i) for i in range(1, 9)]
    prompt = build_user_prompt(Q, many)
    assert re.findall(r"\[S(\d)\]", prompt) == ["1", "2", "3", "4", "5", "6"]
    assert prompt.startswith(f"Question: {Q}")


def test_numbers_in():
    assert numbers_in("two hundred forty ECTS and forty-five credits") == {"240", "45"}
    assert numbers_in("one make-up exam, 30% and 2.5") == {"30", "2.5"}


@pytest.fixture
def client(sections):
    app = create_app()
    app.dependency_overrides[get_db] = lambda: None
    return TestClient(app)


HEADERS = {"x-actor-id": "student-7f3a-SECRET-ID", "x-actor-role": "student"}


def test_api_answer_and_no_user_identifier_in_model_payload(client):
    fake = FakeProvider([GOOD])
    configure_gateway(fake)
    r = client.post("/assistant/questions", json={"question": Q}, headers=HEADERS)
    assert r.status_code == 200
    assert r.json()["answer_status"] == "answered"
    sent = fake.requests[0]
    assert "SECRET-ID" not in sent.system_prompt + sent.user_prompt  # TC-33


def test_api_requires_authentication(client):
    assert client.post("/assistant/questions", json={"question": Q}).status_code == 401


@pytest.mark.parametrize(
    "body",
    [
        {"question": "abcd"},
        {"question": "x" * 1001},
        {"question": Q, "language": "tr"},
        {"question": Q, "x": 1},
    ],
)
def test_api_input_validation(client, body):
    assert client.post("/assistant/questions", json=body, headers=HEADERS).status_code == 422


def test_api_personal_data_problem_json(client):
    configure_gateway(FakeProvider([GOOD]))
    r = client.post(
        "/assistant/questions", json={"question": "mail me at a@b.co please"}, headers=HEADERS
    )
    assert r.status_code == 422 and r.json()["code"] == "PERSONAL_DATA_DETECTED"
    assert r.headers["content-type"].startswith("application/problem+json")


def test_api_rate_limit_ten_per_minute(client):
    configure_gateway(FakeProvider([_out("insufficient_evidence")] * 11))
    codes = [
        client.post("/assistant/questions", json={"question": Q}, headers=HEADERS).status_code
        for _ in range(11)
    ]
    assert codes == [200] * 10 + [429]
    other = {"x-actor-id": "another-student"}
    assert (
        client.post("/assistant/questions", json={"question": Q}, headers=other).status_code == 200
    )


def test_rate_limiter_window_slides():
    rl = RateLimiter(limit=2, window_s=60)
    rl.check("u", now=0)
    rl.check("u", now=1)
    with pytest.raises(ProblemDetailError):
        rl.check("u", now=59)
    rl.check("u", now=60.5)


def test_logs_never_contain_question_or_answer(sections, caplog):
    caplog.set_level(logging.DEBUG)
    _ask(FakeProvider([GOOD]), "SECRET-QUESTION which grade counts when repeating?")
    _ask(FakeProvider([ProviderUnavailable("provider_timeout")]), "SECRET-QUESTION again")
    assert "SECRET-QUESTION" not in caplog.text
    assert "latest attempt" not in caplog.text
