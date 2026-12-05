"""Regression tests for the independent review findings BE-01..BE-08 (cycle 1)."""

from __future__ import annotations

import logging
import threading
from typing import Any

import pytest
import yaml
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.conftest import PASSWORD, TEST_ORIGIN, login, make_user
from tests.test_contract import METHODS, SPEC

pytestmark = pytest.mark.pg


def _parallel(n: int, fn) -> list[Any]:
    barrier = threading.Barrier(n)
    out: list[Any] = [None] * n

    def run(i: int) -> None:
        barrier.wait()
        out[i] = fn(i)

    threads = [threading.Thread(target=run, args=(i,)) for i in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return out


# --- BE-01: no request data in logs or error text --------------------------------------------


def test_be01_unhandled_error_logs_no_message_or_traceback(client, caplog):
    app = client.app

    @app.get("/api/v1/__boom")
    def boom() -> None:
        raise ValueError("SECRET-QUESTION-TEXT a@b.co")

    caplog.set_level(logging.DEBUG)
    c = TestClient(app, raise_server_exceptions=False, base_url=TEST_ORIGIN)
    r = c.get("/api/v1/__boom")
    assert r.status_code == 500 and r.json()["code"] == "INTERNAL_ERROR"
    assert "SECRET-QUESTION-TEXT" not in caplog.text and "a@b.co" not in caplog.text
    assert "error_types=ValueError" in caplog.text
    assert all(rec.exc_info is None for rec in caplog.records)


def test_be01_sql_parameters_are_hidden(db_engine):
    """Bound values are not echoed by SQLAlchemy. (PostgreSQL's own message can still quote a
    value, which is why the handlers log only exception types; see the test above.)"""
    from app.core.db import configure_engine, get_engine

    configure_engine(db_engine.url.render_as_string(hide_password=False))
    try:
        assert get_engine().hide_parameters is True
        with get_engine().connect() as conn, pytest.raises(Exception) as exc:
            conn.execute(text("SELECT CAST(:q AS integer)"), {"q": "SECRET-QUESTION"})
        assert "SQL parameters hidden" in str(exc.value)
    finally:
        configure_engine(db_engine)


def test_be01_failed_login_logs_no_email_or_password(db_engine, client, caplog):
    make_user(db_engine, "private.person@example.edu")
    caplog.set_level(logging.DEBUG)
    client.post(
        "/api/v1/auth/login",
        json={"email": "private.person@example.edu", "password": "SECRET-PASSWORD-1"},
        headers={"Origin": TEST_ORIGIN},
    )
    assert "private.person" not in caplog.text and "SECRET-PASSWORD" not in caplog.text


# --- BE-02: concurrent wrong passwords still lock the account --------------------------------


def test_be02_concurrent_failures_lock_account(db_engine, client):
    make_user(db_engine, "target@example.edu")
    clients = [TestClient(client.app, base_url=TEST_ORIGIN) for _ in range(6)]
    codes = _parallel(
        6,
        lambda i: (
            clients[i]
            .post(
                "/api/v1/auth/login",
                json={"email": "target@example.edu", "password": "wrong password!!"},
                headers={"Origin": TEST_ORIGIN},
            )
            .status_code
        ),
    )
    assert codes == [401] * 6
    with db_engine.connect() as conn:
        locked = conn.execute(
            text("SELECT locked_until FROM user_account WHERE email = 'target@example.edu'")
        ).scalar_one()
    assert locked is not None  # 6 concurrent failures >= threshold 5
    r = client.post(
        "/api/v1/auth/login",
        json={"email": "target@example.edu", "password": PASSWORD},
        headers={"Origin": TEST_ORIGIN},
    )
    assert r.status_code == 401
    for c in clients:
        c.close()


# --- BE-03 / BE-07: manual sessions and blank text -------------------------------------------


@pytest.fixture
def s1(seeded, client):
    return login(client, "demo.student1@example.test")


def _period(db_engine, year, term):
    with db_engine.connect() as conn:
        return conn.execute(
            text("SELECT id::text FROM academic_period WHERE academic_year = :y AND term = :t"),
            {"y": year, "t": term},
        ).scalar_one()


def _draft_plan(s1, period, recs):
    params = {
        "availability": [{"day_of_week": 1, "start_time": "08:00", "end_time": "20:00"}],
        "priorities": [{"course_record_id": recs["SYN307"]["id"], "weight": 3}],
    }
    r = s1.post(
        "/api/v1/me/study-plans",
        json={
            "academic_period_id": period,
            "title": "Plan",
            "start_date": "2026-10-05",
            "end_date": "2026-10-11",
            "parameters": params,
        },
    )
    assert r.status_code == 201, r.text
    return r.json(), r.headers["ETag"]


def test_be03_manual_session_over_class_is_plan_conflict(s1, db_engine):
    period = _period(db_engine, "2026-2027", "fall")
    recs = {r["course_code"]: r for r in s1.get("/api/v1/me/course-records").json()}
    plan, etag = _draft_plan(s1, period, recs)
    # 2026-10-05 is a Monday; SYN307 has a class on Monday 09:00-11:00 in the seed
    body = {
        "session_date": "2026-10-05",
        "start_time": "09:30",
        "end_time": "10:30",
        "activity": "Revise",
    }
    r = s1.post(
        f"/api/v1/me/study-plans/{plan['id']}/sessions", json=body, headers={"If-Match": etag}
    )
    assert r.status_code == 422 and r.json()["code"] == "PLAN_CONFLICT"
    assert r.json()["errors"][0]["code"] == "overlaps_class"
    ok = {**body, "start_time": "16:00", "end_time": "17:00"}
    r = s1.post(
        f"/api/v1/me/study-plans/{plan['id']}/sessions", json=ok, headers={"If-Match": etag}
    )
    assert r.status_code == 201, r.text
    session_id = r.json()["sessions"][0]["id"]
    r = s1.patch(
        f"/api/v1/me/study-plans/{plan['id']}/sessions/{session_id}",
        json=body,
        headers={"If-Match": r.headers["ETag"]},
    )
    assert r.status_code == 422 and r.json()["errors"][0]["code"] == "overlaps_class"


def test_be07_blank_text_is_field_error(s1, db_engine):
    r = s1.post(
        "/api/v1/me/course-records",
        json={"course_code": "SYN777", "course_title": "   ", "entry_source": "manual"},
    )
    assert r.status_code == 422 and r.json()["errors"][0]["field"] == "body.course_title"
    period = _period(db_engine, "2026-2027", "fall")
    recs = {r["course_code"]: r for r in s1.get("/api/v1/me/course-records").json()}
    plan, etag = _draft_plan(s1, period, recs)
    r = s1.post(
        f"/api/v1/me/study-plans/{plan['id']}/sessions",
        json={
            "session_date": "2026-10-06",
            "start_time": "16:00",
            "end_time": "17:00",
            "activity": "  ",
        },
        headers={"If-Match": etag},
    )
    assert r.status_code == 422 and r.json()["errors"][0]["field"] == "body.activity"


# --- BE-04: concurrent duplicate creates are 409, never 500 ----------------------------------


def test_be04_concurrent_period_create(user_client, client):
    admin = user_client("admin@example.edu", "admin")
    cookies, csrf = admin.cookies, admin.headers["X-CSRF-Token"]
    clients = []
    for _ in range(4):
        c = TestClient(client.app, base_url=TEST_ORIGIN, cookies=cookies)
        c.headers["X-CSRF-Token"] = csrf
        clients.append(c)
    body = {"academic_year": "2030-2031", "term": "fall"}
    codes = _parallel(
        4, lambda i: clients[i].post("/api/v1/admin/academic-periods", json=body).status_code
    )
    assert sorted(codes) == [201, 409, 409, 409]
    for c in clients:
        c.close()


# --- BE-08: every protected operation rejects anonymous and wrong-role callers ---------------


def _operations():
    spec = yaml.safe_load(SPEC.read_text(encoding="utf-8"))
    for path, item in spec["paths"].items():
        for method, op in item.items():
            if method in METHODS:
                yield method, path, op


def _concrete(path: str) -> str:
    import re

    return "/api/v1" + re.sub(r"\{[^}]+\}", "00000000-0000-4000-8000-000000000001", path)


def test_be08_every_secured_operation_requires_a_session(client):
    checked = 0
    for method, path, op in _operations():
        # /auth/logout is idempotent without a session (contract: 204, cookies cleared)
        if op.get("security") == [] or path in ("/auth/login", "/auth/logout"):
            continue
        r = client.request(method.upper(), _concrete(path), json={})
        assert r.status_code == 401, (method, path, r.status_code)
        checked += 1
    assert checked >= 50


def test_be08_roles_match_x_roles(user_client):
    student = user_client("s@example.edu")
    admin = user_client("a@example.edu", "admin")
    for method, path, op in _operations():
        roles = set(op.get("x-roles") or [])
        if roles != {"student"} and roles != {"admin"}:
            continue
        wrong = admin if roles == {"student"} else student
        r = wrong.request(method.upper(), _concrete(path), json={})
        assert r.status_code == 403, (method, path, r.status_code)


@pytest.mark.requires_exclusion
def test_be08_concurrent_overlapping_plan_saves(s1, db_engine, client):
    """Two overlapping draft plans saved at the same time: exactly one is saved (PA-05)."""
    period = _period(db_engine, "2026-2027", "fall")
    recs = {r["course_code"]: r for r in s1.get("/api/v1/me/course-records").json()}
    plans = [_draft_plan(s1, period, recs) for _ in range(2)]
    cookies, csrf = s1.cookies, s1.headers["X-CSRF-Token"]
    clients = []
    for _ in range(2):
        c = TestClient(client.app, base_url=TEST_ORIGIN, cookies=cookies)
        c.headers["X-CSRF-Token"] = csrf
        clients.append(c)
    codes = _parallel(
        2,
        lambda i: (
            clients[i]
            .post(
                f"/api/v1/me/study-plans/{plans[i][0]['id']}/save",
                headers={"If-Match": plans[i][1]},
            )
            .status_code
        ),
    )
    assert sorted(codes) == [200, 409]


def test_be01_retrieval_failure_is_503_without_question_in_logs(s1, caplog, monkeypatch):
    from sqlalchemy.exc import DBAPIError

    from app.modules.retrieval import service as retrieval

    def broken(*args, **kwargs):
        raise DBAPIError("SELECT ... SECRET-QUESTION", {}, Exception("SECRET-QUESTION"))

    monkeypatch.setattr(retrieval, "search_sections", broken)
    caplog.set_level(logging.DEBUG)
    r = s1.post("/api/v1/assistant/questions", json={"question": "SECRET-QUESTION about repeats?"})
    assert r.status_code == 503 and r.json()["code"] == "RETRIEVAL_UNAVAILABLE"
    assert "SECRET-QUESTION" not in caplog.text
