"""M7 Knowledge Retrieval tests.

The PostgreSQL tests port eval/retrieval_experiment.py (Blueprint 7.4.1) and need a real
PostgreSQL: set TEST_POSTGRES_URL (e.g. postgresql+psycopg://postgres@127.0.0.1:55432/postgres).
Without it they are skipped; the pure tests always run.
"""

from __future__ import annotations

import enum
import json
import os
import uuid
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.modules.retrieval.domain import expand_with_synonyms, load_synonyms
from app.modules.retrieval.public import (
    RegulationVersionRef,
    RetrievalSettings,
    RetrievalUnavailable,
    configure,
    retrieve,
)
from app.modules.retrieval.service import (
    M5PublicRegulationSource,
    _applicable_versions,
    _to_ref,
    settings_from_env,
)

CORPUS = json.loads(
    (Path(__file__).parent / "fixtures" / "retrieval_paraphrase_set.json").read_text("utf-8")
)
POSTGRES_URL = os.environ.get("TEST_POSTGRES_URL")


@pytest.fixture(autouse=True)
def _reset_retrieval():
    configure()
    yield
    configure()


# --- pure ------------------------------------------------------------------------------


def test_synonym_expansion_keeps_question_and_appends_matches():
    syn = {"retake": "repeat", "class": "course", "mark": "grade"}
    out = expand_with_synonyms("If I retake a class, which mark counts?", syn)
    assert out.startswith("If I retake a class, which mark counts?")
    assert out.split()[-3:] == ["repeat", "course", "grade"]
    assert expand_with_synonyms("Where is the cafeteria?", syn) == "Where is the cafeteria?"
    assert expand_with_synonyms("anything", None) == "anything"


def test_load_synonyms(tmp_path):
    f = tmp_path / "syn.json"
    f.write_text(json.dumps({"_notice": "x", "Retake": "repeat"}), encoding="utf-8")
    assert load_synonyms(f) == {"retake": "repeat"}
    f.write_text(json.dumps({"retake": ["repeat"]}), encoding="utf-8")
    with pytest.raises(ValueError):
        load_synonyms(f)


def test_settings_defaults_match_blueprint_7_5():
    s = settings_from_env({})
    assert (s.top_k, s.min_rank, s.synonyms) == (6, 0.05, None)


def test_non_postgres_database_is_reported_not_guessed():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    with Session(engine) as db, pytest.raises(RetrievalUnavailable):
        retrieve(db, "attendance rule", source=_Source([]))


def test_m5_public_interface_is_wired():
    """The M5 read interface now exists; the source calls it instead of failing closed."""
    from app.modules.reference import public as m5

    calls = []

    def fake(db, as_of, language):
        calls.append((as_of, language))
        return []

    original = m5.list_applicable_regulation_versions
    m5.list_applicable_regulation_versions = fake
    try:
        assert (
            M5PublicRegulationSource().list_applicable_regulation_versions(
                None, date(2026, 12, 5), "en"
            )
            == []
        )
    finally:
        m5.list_applicable_regulation_versions = original
    assert calls == [(date(2026, 12, 5), "en")]


# --- PostgreSQL --------------------------------------------------------------------------

# Minimal copy of schema.sql V0.2 regulation tables (same search_vector definition).
_DDL = """
CREATE TABLE regulation_section (
  id                   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  reference_version_id uuid NOT NULL,
  section_key          text NOT NULL,
  article_no           text NULL,
  heading              text NULL,
  page_ref             text NULL,
  body                 text NOT NULL,
  display_order        integer NOT NULL,
  search_config        regconfig NOT NULL DEFAULT 'english',
  search_vector        tsvector GENERATED ALWAYS AS (
                          setweight(to_tsvector(search_config, coalesce(heading,'')), 'A') ||
                          setweight(to_tsvector(search_config, body), 'B')) STORED,
  UNIQUE (reference_version_id, section_key)
);
CREATE INDEX ix_regulation_section_fts ON regulation_section USING gin (search_vector);
"""


class _Source:
    """Stand-in for M5 `list_applicable_regulation_versions` (checklist section 0)."""

    def __init__(self, versions):
        self.versions = list(versions)
        self.calls = []

    def list_applicable_regulation_versions(self, db, as_of, language):
        self.calls.append((as_of, language))
        return self.versions


def _version(**kw) -> RegulationVersionRef:
    base = dict(
        reference_version_id=str(uuid.uuid4()),
        reference_key="SYN-REG-EN",
        version_label="synthetic-demo-1",
        document_title="SYNTHETIC test regulation (not official text)",
        language="en",
        is_synthetic=True,
        status="published",
    )
    base.update(kw)
    return RegulationVersionRef(**base)


@pytest.fixture(scope="module")
def pg():
    if not POSTGRES_URL:
        pytest.skip("TEST_POSTGRES_URL not set; PostgreSQL retrieval tests skipped")
    pytest.importorskip("psycopg")
    schema = f"m7_test_{uuid.uuid4().hex[:8]}"
    admin = create_engine(POSTGRES_URL)
    with admin.begin() as conn:
        conn.execute(text(f"CREATE SCHEMA {schema}"))
    engine = create_engine(POSTGRES_URL, connect_args={"options": f"-c search_path={schema}"})
    published, hidden = _version(), _version(version_label="draft-2")
    with engine.begin() as conn:
        conn.execute(text(_DDL))
        for version in (published, hidden):  # same text in a version M5 does not report
            for i, s in enumerate(CORPUS["sections"]):
                conn.execute(
                    text(
                        "INSERT INTO regulation_section (reference_version_id, section_key,"
                        " article_no, heading, body, display_order)"
                        " VALUES (CAST(:v AS uuid), :k, :a, :h, :b, :o)"
                    ),
                    {
                        "v": version.reference_version_id,
                        "k": s["key"],
                        "a": str(i + 1),
                        "h": s["heading"],
                        "b": s["body"],
                        "o": i,
                    },
                )
    yield engine, published, hidden
    engine.dispose()
    with admin.begin() as conn:
        conn.execute(text(f"DROP SCHEMA {schema} CASCADE"))
    admin.dispose()


def _score(engine, source, settings):
    agg = {}
    with Session(engine) as db:
        for item in CORPUS["questions"]:
            got = retrieve(db, item["q"], source=source, settings=settings)
            a = agg.setdefault(item["type"], {"n": 0, "top1": 0, "recall_at_6": 0, "any": 0})
            keys = [r.section_key for r in got]
            a["n"] += 1
            a["any"] += bool(keys)
            if item["expected"]:
                a["top1"] += bool(keys) and keys[0] == item["expected"]
                a["recall_at_6"] += item["expected"] in keys
    return agg


def test_or_query_reproduces_recorded_experiment_s2(pg):
    engine, published, _ = pg
    agg = _score(engine, _Source([published]), RetrievalSettings())
    # eval/retrieval_paraphrase_set_results.json, strategy S2
    assert agg["direct"] == {"n": 6, "top1": 6, "recall_at_6": 6, "any": 6}
    assert agg["paraphrase"]["top1"] == 3 and agg["paraphrase"]["recall_at_6"] == 4
    assert agg["unanswerable"]["recall_at_6"] == 0 and agg["unanswerable"]["any"] <= 1


def test_synonyms_reproduce_recorded_experiment_s3(pg):
    engine, published, _ = pg
    settings = RetrievalSettings(synonyms=CORPUS["synonyms_candidate"])
    agg = _score(engine, _Source([published]), settings)
    assert agg["direct"]["top1"] == 6
    assert agg["paraphrase"] == {"n": 8, "top1": 8, "recall_at_6": 8, "any": 8}


def test_result_fields_rank_order_and_threshold(pg):
    engine, published, _ = pg
    with Session(engine) as db:
        got = retrieve(
            db,
            "What is the attendance requirement for practical sessions?",
            source=_Source([published]),
            settings=RetrievalSettings(),
        )
    assert got and got[0].section_key == "S-ATTEND"
    assert all(r.rank >= 0.05 for r in got)
    assert [r.rank for r in got] == sorted((r.rank for r in got), reverse=True)
    top = got[0]
    assert top.heading == "Attendance" and top.article_no == "2"
    assert top.body.startswith("Students must attend")
    uuid.UUID(top.section_id)
    assert top.reference_stamp() == {
        "reference_version_id": published.reference_version_id,
        "kind": "regulation",
        "reference_key": "SYN-REG-EN",
        "version_label": "synthetic-demo-1",
        "status": "published",
        "is_synthetic": True,
    }


def test_top_k_limit(pg):
    engine, published, _ = pg
    with Session(engine) as db:
        got = retrieve(
            db,
            "student course grade examination ECTS",
            source=_Source([published]),
            settings=RetrievalSettings(top_k=2, min_rank=0.0),
        )
    assert len(got) == 2


def test_only_versions_reported_by_m5_are_searched(pg):
    engine, published, hidden = pg
    with Session(engine) as db:
        got = retrieve(
            db,
            "Which grade is used in the GPA when a course is repeated?",
            source=_Source([published]),
            settings=RetrievalSettings(),
        )
        assert {r.version.reference_version_id for r in got} == {published.reference_version_id}
        assert (
            retrieve(db, "repeated course grade", source=_Source([]), settings=RetrievalSettings())
            == []
        )


def test_wrong_language_version_is_ignored(pg):
    engine, published, _ = pg
    tr_ref = _version(reference_version_id=published.reference_version_id, language="tr")
    with Session(engine) as db:
        assert (
            retrieve(
                db,
                "repeated course grade",
                language="en",
                source=_Source([tr_ref]),
                settings=RetrievalSettings(),
            )
            == []
        )


@pytest.mark.parametrize("question", ["the and of", "???", "Where is the cafeteria?"])
def test_stopword_only_or_unmatched_questions_return_nothing(pg, question):
    engine, published, _ = pg
    with Session(engine) as db:
        assert (
            retrieve(db, question, source=_Source([published]), settings=RetrievalSettings()) == []
        )


def test_punctuation_in_question_cannot_break_the_query(pg):
    engine, published, _ = pg
    with Session(engine) as db:
        got = retrieve(
            db,
            "attendance' | ) ( !:* & withdraw's",
            source=_Source([published]),
            settings=RetrievalSettings(),
        )
    assert {"S-ATTEND", "S-WITHDRAW"} <= {r.section_key for r in got}


# --- review correction RAG-05: version status is kept and enforced ------------------------


class _Status(enum.Enum):
    PUBLISHED = "published"
    ARCHIVED = "archived"


def _m5_row(status, as_dto):
    row = {
        "reference_version_id": str(uuid.uuid4()),
        "reference_key": "SYN-REG-EN",
        "version_label": "synthetic-demo-1",
        "document_title": "SYNTHETIC test regulation (not official text)",
        "language": "en",
        "is_synthetic": True,
    }
    if status is not None:
        row["status"] = status
    return SimpleNamespace(**row) if as_dto else row


@pytest.mark.parametrize("as_dto", [False, True], ids=["dict", "dto"])
@pytest.mark.parametrize(
    ("status", "expected"),
    [
        ("published", "published"),
        ("archived", "archived"),
        ("draft", "draft"),
        (" Published ", "published"),
        (_Status.PUBLISHED, "published"),
        (_Status.ARCHIVED, "archived"),
        (None, ""),
    ],
)
def test_rag05_to_ref_preserves_status(status, expected, as_dto):
    assert _to_ref(_m5_row(status, as_dto)).status == expected


def test_rag05_status_is_required_on_the_dto():
    with pytest.raises(TypeError):
        RegulationVersionRef(
            reference_version_id="x",
            reference_key="K",
            version_label="1",
            document_title="T",
            language="en",
            is_synthetic=True,
        )


@pytest.mark.parametrize("as_dto", [False, True], ids=["dict", "dto"])
def test_rag05_only_published_versions_reach_sql(monkeypatch, as_dto):
    from app.modules.reference import public as reference_public

    rows = [_m5_row(s, as_dto) for s in ("published", "archived", "draft", None)]
    monkeypatch.setattr(
        reference_public,
        "list_applicable_regulation_versions",
        lambda db, as_of, language: rows,
        raising=False,
    )
    refs = M5PublicRegulationSource().list_applicable_regulation_versions(None, date.today(), "en")
    assert [r.status for r in refs] == ["published", "archived", "draft", ""]
    kept = _applicable_versions(refs, "en")
    published_id = rows[0]["reference_version_id"] if not as_dto else rows[0].reference_version_id
    assert list(kept) == [published_id]
    archived = _version(status="archived")
    assert _applicable_versions([archived, _version(status="draft")], "en") == {}


@pytest.mark.parametrize("status", ["archived", "draft", ""])
def test_rag05_non_published_version_is_never_searched(pg, status):
    engine, published, hidden = pg
    question = "Which grade is used in the GPA when a course is repeated?"
    with Session(engine) as db:
        stale = _version(reference_version_id=published.reference_version_id, status=status)
        assert retrieve(db, question, source=_Source([stale]), settings=RetrievalSettings()) == []
        other = _version(reference_version_id=hidden.reference_version_id, status=status)
        got = retrieve(
            db, question, source=_Source([published, other]), settings=RetrievalSettings()
        )
        assert got and {r.version.reference_version_id for r in got} == {
            published.reference_version_id
        }
