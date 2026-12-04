"""Shared fixtures for the PostgreSQL-backed API tests.

Set TEST_POSTGRES_URL to a PostgreSQL 16 server URL (any database; a fresh one is created per
test session and dropped afterwards). The schema is built by running the Alembic baseline,
i.e. the exact schema.sql.

If the server has no `btree_gist` extension (some portable builds), set
SUA_TEST_ALLOW_REDUCED_SCHEMA=1 to build the schema without the two exclusion constraints;
tests marked `requires_exclusion` are then skipped and the run is reported as reduced.
Without that variable the session fails, so a reduced run is never silent.
"""

from __future__ import annotations

import os
import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

BACKEND = Path(__file__).resolve().parents[1]
BASELINE_SQL = BACKEND / "alembic" / "sql" / "0001_baseline.sql"
TEST_ORIGIN = "http://localhost:5173"

_EXCLUDE_PLAN = (
    ",\n  -- Saved plans of one student never overlap in dates (PA-05). With the per-plan session "
    "exclusion below this\n  -- guarantees that no two saved sessions of a student overlap, even "
    "under concurrent saves.\n  EXCLUDE USING gist (student_id WITH =, daterange(start_date, "
    "end_date, '[]') WITH &&) WHERE (status = 'saved')"
)
_EXCLUDE_SESSION = (
    ",\n  EXCLUDE USING gist (study_plan_id WITH =,\n                      tsrange(session_date + "
    "start_time, session_date + end_time) WITH &&)   -- no overlaps within a plan"
)

STATE: dict[str, Any] = {"reduced": False}


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers", "requires_exclusion: needs the btree_gist exclusion constraints of schema.sql"
    )
    config.addinivalue_line("markers", "pg: needs TEST_POSTGRES_URL")


def reduced_schema_sql() -> str:
    sql = BASELINE_SQL.read_text(encoding="utf-8")
    for fragment in (_EXCLUDE_PLAN, _EXCLUDE_SESSION):
        if fragment not in sql:
            raise AssertionError("schema.sql changed; update the reduced-schema fragments")
        sql = sql.replace(fragment, "")
    return sql.replace("CREATE EXTENSION IF NOT EXISTS btree_gist;", "")


def _has_btree_gist(url: str) -> bool:
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            return (
                conn.execute(
                    text("SELECT 1 FROM pg_available_extensions WHERE name = 'btree_gist'")
                ).first()
                is not None
            )
    finally:
        engine.dispose()


def _run_alembic(url: str) -> None:
    from alembic.config import Config

    from alembic import command

    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "alembic"))
    previous = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = url
    try:
        command.upgrade(cfg, "head")
    finally:
        if previous is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = previous


@pytest.fixture(scope="session")
def pg_url() -> Iterator[str]:
    base = os.environ.get("TEST_POSTGRES_URL")
    if not base:
        pytest.skip("TEST_POSTGRES_URL not set; PostgreSQL tests skipped")
    name = f"sua_test_{uuid.uuid4().hex[:10]}"
    admin = create_engine(base, isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        conn.execute(text(f'CREATE DATABASE "{name}"'))
    url = make_url(base).set(database=name).render_as_string(hide_password=False)
    try:
        if _has_btree_gist(url):
            _run_alembic(url)
        elif os.environ.get("SUA_TEST_ALLOW_REDUCED_SCHEMA") == "1":
            STATE["reduced"] = True
            engine = create_engine(url)
            with engine.begin() as conn:
                cursor = conn.connection.dbapi_connection.cursor()
                cursor.execute(reduced_schema_sql())
                cursor.close()
            engine.dispose()
        else:
            pytest.fail(
                "PostgreSQL has no btree_gist; use a full PostgreSQL 16 build or set "
                "SUA_TEST_ALLOW_REDUCED_SCHEMA=1 for a reduced run"
            )
        yield url
    finally:
        from app.core.db import configure_engine

        configure_engine(None)
        with admin.connect() as conn:
            conn.execute(
                text(
                    "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                    "WHERE datname = :n AND pid <> pg_backend_pid()"
                ),
                {"n": name},
            )
            conn.execute(text(f'DROP DATABASE IF EXISTS "{name}"'))
        admin.dispose()


@pytest.fixture(autouse=True)
def _exclusion_guard(request: pytest.FixtureRequest) -> None:
    """Skip `requires_exclusion` tests when the schema was built without btree_gist."""
    if request.node.get_closest_marker("requires_exclusion") is None:
        return
    request.getfixturevalue("pg_url")
    if STATE["reduced"]:
        pytest.skip("schema built without btree_gist exclusion constraints")


def pytest_terminal_summary(terminalreporter: Any) -> None:
    if STATE["reduced"]:
        terminalreporter.write_line(
            "NOTE: reduced schema (no btree_gist exclusion constraints); "
            "requires_exclusion tests were skipped",
            yellow=True,
        )


_TABLES = (
    "security_event, study_session, study_plan, timetable_slot, completion_record, "
    "course_attempt, course_record, student_profile, regulation_section, regulation_document, "
    "course_equivalency, curriculum_requirement, elective_group_course, elective_group, "
    "curriculum_course, curriculum, grade_definition, grading_policy, reference_version, "
    "academic_period, auth_session, user_account"
)


@pytest.fixture
def db_engine(pg_url: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[Any]:
    """An engine on the migrated test database; all tables are emptied after each test."""
    from app.core import config
    from app.core.db import configure_engine

    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("APP_ORIGIN", TEST_ORIGIN)
    monkeypatch.setenv("COOKIE_SECURE", "false")
    monkeypatch.setenv("DATABASE_URL", pg_url)
    config.reset_settings_cache()
    engine = create_engine(pg_url, hide_parameters=True)
    configure_engine(engine)
    yield engine
    with engine.begin() as conn:
        conn.exec_driver_sql(f"TRUNCATE {_TABLES} RESTART IDENTITY CASCADE")
    configure_engine(None)
    engine.dispose()
    config.reset_settings_cache()


@pytest.fixture
def client(db_engine: Any) -> Iterator[Any]:
    from fastapi.testclient import TestClient

    from app.main import create_app
    from app.modules.ai_gateway.public import FakeProvider, configure
    from app.modules.identity import api as identity_api

    identity_api.login_limiter.reset()
    configure(FakeProvider(model="fake"))
    with TestClient(create_app(), base_url="http://localhost:5173") as c:
        yield c
    configure(None)


PASSWORD = "correct horse battery"


def make_user(engine: Any, email: str, role: str = "student") -> str:
    """Create a synthetic account directly (as the CLI does) and return its id."""
    from sqlalchemy.orm import Session

    from app.modules.identity.service import create_user

    with Session(engine) as db, db.begin():
        return create_user(db, email, PASSWORD, role)


def login(c: Any, email: str) -> Any:
    """Log the TestClient in through POST /auth/login; unsafe requests then carry the CSRF
    token automatically."""
    r = c.post(
        "/api/v1/auth/login",
        json={"email": email, "password": PASSWORD},
        headers={"Origin": TEST_ORIGIN},
    )
    assert r.status_code == 200, r.text
    c.headers["X-CSRF-Token"] = r.json()["csrf_token"]
    return c


@pytest.fixture
def user_client(db_engine: Any, client: Any) -> Iterator[Any]:
    """Factory: user_client(email, role) -> a logged-in TestClient of its own (own cookies)."""
    from fastapi.testclient import TestClient

    opened: list[Any] = []

    def factory(email: str, role: str = "student") -> Any:
        make_user(db_engine, email, role)
        c = TestClient(client.app, base_url=TEST_ORIGIN)
        opened.append(c)
        return login(c, email)

    yield factory
    for c in opened:
        c.close()


@pytest.fixture
def seeded(db_engine: Any) -> dict[str, Any]:
    """The dev seed (app.cli) on the test database: the three architecture import documents
    published with the DEV SEED label, and the SYNTHETIC demo students with PASSWORD."""
    import json

    from sqlalchemy.orm import Session

    from app import cli

    root = cli.DEFAULT_ROOT
    published = {}
    for f in sorted((root / "database" / "import-formats").glob("*.json")):
        with Session(db_engine) as db, db.begin():
            v = cli._load_reference(db, json.loads(f.read_text(encoding="utf-8")))
            published[v["kind"]] = v
    students = json.loads((root / "seed" / "synthetic" / "demo-students.json").read_text("utf-8"))
    with Session(db_engine) as db, db.begin():
        loaded = cli._students(db, students, PASSWORD)
    return {"published": published, "loaded": loaded}
