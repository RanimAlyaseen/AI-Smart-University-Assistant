"""M9 Assistant tests with FakeProvider (no real model). Each row of the API semantics table
(Blueprint 7.1) and of the failure table (7.3) has a test; SEM-03/04/06/08/09/10 are asserted
on real responses."""

from __future__ import annotations

import json
import logging
import re

import pytest

from app.core.http_contract import ProblemDetailError
from app.modules.ai_gateway.public import FakeProvider, ProviderUnavailable
from app.modules.ai_gateway.public import configure as configure_gateway
from app.modules.assistant import service
from app.modules.assistant.domain import (
    build_user_prompt,
    contains_personal_data,
    normalise,
    numbers_in,
    validate_output,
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
    status="published",
)
DIRECTIVE = RegulationVersionRef(
    reference_version_id="7f1c2b9e-0000-4000-8000-000000000004",
    reference_key="SYN-FACULTY-DIRECTIVE-EN",
    version_label="synthetic-demo-1",
    document_title="Synthetic faculty directive (not official text)",
    language="en",
    is_synthetic=True,
    status="published",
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
        known = [*SECTIONS, DIRECTIVE_REPEAT, EXAMS, EXAMS_DIRECTIVE, GPA]
        section = next(x for x in known if x.section_id == c["section_id"])
        assert normalise(c["quote"]) in normalise(section.body)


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
        (_out(claims=[_claim("Latest counts.", ("S6", "latest attempt"))]), "citation_integrity"),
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
    assert numbers_in("one make-up exam, 30% and 2.5") == {"1", "30", "2.5"}


@pytest.fixture
def api(sections, user_client):
    """A logged-in student on the real app and PostgreSQL session store (no header identity)."""
    return user_client("student-secret@example.edu")


URL = "/api/v1/assistant/questions"


@pytest.mark.pg
def test_api_answer_and_no_user_identifier_in_model_payload(api):
    fake = FakeProvider([GOOD])
    configure_gateway(fake)
    r = api.post(URL, json={"question": Q})
    assert r.status_code == 200
    assert r.json()["answer_status"] == "answered"
    sent = fake.requests[0]
    payload = sent.system_prompt + sent.user_prompt
    assert "student-secret" not in payload  # TC-33: no e-mail
    session = api.get("/api/v1/auth/session").json()
    assert session["user"]["id"] not in payload  # TC-33: no user id


@pytest.mark.pg
def test_api_requires_authentication(sections, client):
    r = client.post(URL, json={"question": Q})
    assert r.status_code == 401 and r.json()["code"] == "UNAUTHENTICATED"


@pytest.mark.pg
def test_api_rejects_admin(sections, user_client):
    admin = user_client("admin@example.edu", "admin")
    assert admin.post(URL, json={"question": Q}).status_code == 403


@pytest.mark.pg
def test_api_requires_csrf(api):
    r = api.post(URL, json={"question": Q}, headers={"X-CSRF-Token": "wrong"})
    assert r.status_code == 403 and r.json()["code"] == "CSRF_FAILED"


@pytest.mark.pg
@pytest.mark.parametrize(
    "body",
    [
        {"question": "abcd"},
        {"question": "x" * 1001},
        {"question": Q, "language": "tr"},
        {"question": Q, "x": 1},
    ],
)
def test_api_input_validation(api, body):
    assert api.post(URL, json=body).status_code == 422


@pytest.mark.pg
def test_api_personal_data_problem_json(api):
    configure_gateway(FakeProvider([GOOD]))
    r = api.post(URL, json={"question": "mail me at a@b.co please"})
    assert r.status_code == 422 and r.json()["code"] == "PERSONAL_DATA_DETECTED"
    assert r.headers["content-type"].startswith("application/problem+json")


@pytest.mark.pg
def test_api_rate_limit_ten_per_minute(api, user_client):
    configure_gateway(FakeProvider([_out("insufficient_evidence")] * 11))
    codes = [api.post(URL, json={"question": Q}).status_code for _ in range(11)]
    assert codes == [200] * 10 + [429]
    other = user_client("other-student@example.edu")
    assert other.post(URL, json={"question": Q}).status_code == 200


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


# --- review corrections RAG-01, 02, 03, 04, 07 --------------------------------------------------

EXAMS = _section("ART-5", "5", "Examinations", "A student may take two exams in one day.", n=5)
EXAMS_DIRECTIVE = _section(
    "DIR-5",
    "5",
    "Examinations (faculty directive)",
    "A student may take three exams in one day.",
    version=DIRECTIVE,
    n=6,
)
GPA = _section(
    "ART-34", "34", "Graduation GPA", "A cumulative GPA of at least 2.00 is required.", n=34
)


def test_rag01_real_pydantic_error_logs_no_model_text(sections, monkeypatch, caplog):
    """A real ValidationError (claim longer than the API limit) degrades without logging the
    question, prompt or model text, and without a traceback."""
    schema = json.loads(json.dumps(service.MODEL_OUTPUT_SCHEMA))
    del schema["properties"]["claims"]["items"]["properties"]["text"]["maxLength"]
    monkeypatch.setattr(service, "MODEL_OUTPUT_SCHEMA", schema)
    sections["value"] = [REPEAT]
    long_text = "SECRETMODELTEXT only the grade of the latest attempt is used. " * 12
    out = _out(claims=[_claim(long_text, ("S1", "only the grade of the latest attempt is used"))])
    caplog.set_level(logging.DEBUG)
    a = _ask(FakeProvider([out]), "SECRETQUESTION which grade counts when repeating?")
    assert (a.answer_status, a.degradation_reason) == (
        "degraded_cited_passages",
        "checks_unavailable",
    )
    assert "error_type=ValidationError" in caplog.text
    for secret in ("SECRETMODELTEXT", "SECRETQUESTION", "latest attempt", "Traceback"):
        assert secret not in caplog.text
    assert all(r.exc_info is None for r in caplog.records)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("one hundred and twenty ECTS", {"120"}),
        ("two point five", {"2.5"}),
        ("GPA 2.00", {"2"}),
        ("GPA 2.0", {"2"}),
        ("-2 exams", {"-2"}),
        ("minus two", {"-2"}),
        ("the second attempt or the 3rd", {"2", "3"}),
        ("the twenty-first day", {"21"}),
        ("one exam", {"1"}),
        ("1,000 students", {"1000"}),
        ("pages 10-20 of ART-30", {"10", "20", "30"}),
        ("someone or anyone", set()),
    ],
)
def test_rag02_number_normalisation(text, expected):
    assert numbers_in(text) == expected


@pytest.mark.parametrize(
    ("section", "quote", "claim", "ok"),
    [
        (EXAMS, "may take two exams in one day", "You may take two exams in one day.", True),
        (EXAMS, "may take two exams in one day", "You may take 2 exams in one day.", True),
        (EXAMS, "may take two exams in one day", "You may take one exam in one day.", False),
        (EXAMS, "may take two exams in one day", "You may take -2 exams in one day.", False),
        (EXAMS, "may take two exams in one day", "You may take a second exam.", True),
        (EXAMS, "may take two exams in one day", "You may take a third exam.", False),
        (GPA, "A cumulative GPA of at least 2.00", "You need a GPA of at least 2.0.", True),
        (GPA, "A cumulative GPA of at least 2.00", "You need a GPA of at least 2.5.", False),
    ],
)
def test_rag02_numeric_consistency(section, quote, claim, ok):
    v = validate_output(_out(claims=[_claim(claim, ("S1", quote))]), [section])
    assert (v.numeric_consistency == "passed") is ok


@pytest.mark.parametrize(
    "out",
    [
        _out(status="bogus"),
        {
            "status": "answered",
            "claims": [{"text": 2, "sources": []}],
            "conflict": None,
            "clarification_question": None,
        },
        {
            "status": "answered",
            "claims": [{"text": "x", "sources": [{"source": "S1"}]}],
            "conflict": None,
            "clarification_question": None,
        },
        {"status": "answered", "claims": "none", "conflict": None, "clarification_question": None},
    ],
)
def test_rag03_schema_violation_is_retried_then_degraded(sections, out):
    fake = FakeProvider([out, out])
    a = _ask(fake)
    assert len(fake.requests) == 2  # one bounded retry
    assert (a.answer_status, a.degradation_reason) == ("degraded_cited_passages", "output_invalid")
    assert_semantics(a)


def test_rag03_schema_violation_then_valid_output_answers(sections):
    a = _ask(FakeProvider([_out(status="bogus"), GOOD]))
    assert a.answer_status == "answered"


def _conflict_out(claim1, claim2, explanation="MODELTEXT the sources disagree"):
    return _out(
        "conflicting_evidence",
        claims=[
            _claim(claim1, ("S1", "may take two exams in one day")),
            _claim(claim2, ("S2", "may take three exams in one day")),
        ],
        conflict={"sources": ["S1", "S2"], "explanation": explanation},
    )


def test_rag04_conflict_claims_get_numeric_checks(sections):
    sections["value"] = [EXAMS, EXAMS_DIRECTIVE]
    bad = _ask(FakeProvider([_conflict_out("You may take 99 exams.", "You may take 100 exams.")]))
    assert bad.answer_status == "insufficient_evidence"
    assert bad.checks.numeric_consistency == "failed"
    assert_semantics(bad)


def test_rag04_conflict_explanation_is_backend_generated(sections):
    sections["value"] = [EXAMS, EXAMS_DIRECTIVE]
    a = _ask(
        FakeProvider(
            [_conflict_out("You may take two exams in a day.", "You may take three exams.")]
        )
    )
    assert a.answer_status == "conflicting_evidence"
    assert a.checks.numeric_consistency == "passed"
    assert a.conflict.citation_ids == ["C1", "C2"]
    assert "MODELTEXT" not in a.conflict.explanation
    assert "C1 (SYN-REG-EN, Article 5)" in a.conflict.explanation
    assert "C2 (SYN-FACULTY-DIRECTIVE-EN, Article 5)" in a.conflict.explanation
    assert_semantics(a)


@pytest.mark.parametrize(
    ("quote", "ok"),
    [
        ("may take two exams", True),
        ("MAY   take two\nexams", True),  # case and whitespace still normalised
        ("may take two exam", False),  # partial word
        ("ay take two exams", False),  # partial word at the start
        ("Examinations A student may take", False),  # spans heading and body
        ("Examinations", False),  # heading only
    ],
)
def test_rag07_quote_boundaries_and_canonical_source(quote, ok):
    v = validate_output(_out(claims=[_claim("You may take two exams.", ("S1", quote))]), [EXAMS])
    assert (v.quote_support == "passed") is ok


# --- fail-closed rule for ambiguous numeric claims (known limitation of RAG-02) -------------


@pytest.mark.parametrize(
    ("claim", "ok"),
    [
        ("You may take two exams in one day.", True),
        ("You may take one exam in two days.", False),  # same numbers, swapped pairing
        ("In one day you may take two exams.", False),  # reordered: withheld, fail closed
        ("Article 5 allows two exams in one day.", True),  # article number ignored
        ("You may take two exams.", True),
    ],
)
def test_numbers_must_keep_the_source_order(claim, ok):
    v = validate_output(
        _out(claims=[_claim(claim, ("S1", "may take two exams in one day"))]), [EXAMS]
    )
    assert (v.numeric_consistency == "passed") is ok


def test_reordered_numbers_withhold_the_answer(sections):
    sections["value"] = [EXAMS]
    out = _out(claims=[_claim("You may take one exam in two days.", ("S1", "may take two exams"))])
    a = _ask(FakeProvider([out]))
    assert (a.answer_status, a.checks.numeric_consistency) == ("insufficient_evidence", "failed")
    assert_semantics(a)


def test_practical_attendance_wrong_percentage_rejected(sections):
    out = _out(
        claims=[
            _claim(
                "Students must attend 70% of practical sessions.",
                ("S2", "at least seventy percent of theoretical classes"),
            )
        ]
    )
    a = _ask(FakeProvider([out]))
    assert a.answer_status == "insufficient_evidence"
    assert a.checks.numeric_consistency == "failed"


def test_theoretical_attendance_correct_percentage_accepted(sections):
    out = _out(
        claims=[
            _claim(
                "Students must attend 70% of theoretical classes.",
                ("S2", "at least seventy percent of theoretical classes"),
            )
        ]
    )
    a = _ask(FakeProvider([out]))
    assert a.answer_status == "answered"
    assert a.checks.numeric_consistency == "passed"
