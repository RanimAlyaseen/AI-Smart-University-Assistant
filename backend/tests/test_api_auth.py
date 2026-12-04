"""M1 authentication and authorisation through the real app on PostgreSQL (Blueprint 9, PA-02).

All identities come from server-side sessions created by POST /auth/login. No header identity.
"""

from __future__ import annotations

import pytest
from sqlalchemy import text

from tests.conftest import PASSWORD, TEST_ORIGIN, login, make_user

pytestmark = pytest.mark.pg
LOGIN = "/api/v1/auth/login"
ORIGIN = {"Origin": TEST_ORIGIN}


def _login(c, email, password=PASSWORD, headers=ORIGIN):
    return c.post(LOGIN, json={"email": email, "password": password}, headers=headers)


def test_login_sets_cookies_and_session(db_engine, client):
    make_user(db_engine, "s1@example.edu")
    r = _login(client, "s1@example.edu")
    assert r.status_code == 200
    body = r.json()
    assert body["user"]["role"] == "student" and body["csrf_token"]
    cookies = r.headers.get_list("set-cookie")
    session_cookie = next(c for c in cookies if c.startswith("sua_session="))
    assert "HttpOnly" in session_cookie and "SameSite=lax" in session_cookie
    assert any(c.startswith("sua_csrf=") for c in cookies)
    s = client.get("/api/v1/auth/session")
    assert s.status_code == 200 and s.json()["user"]["email"] == "s1@example.edu"
    with db_engine.connect() as conn:  # only hashes are stored
        stored = bytes(conn.execute(text("SELECT token_hash FROM auth_session")).scalar_one())
    raw = client.cookies.get("sua_session")
    assert raw.encode() not in stored and len(stored) == 32  # SHA-256 only


def test_wrong_password_and_unknown_email_look_the_same(db_engine, client):
    make_user(db_engine, "s1@example.edu")
    a = _login(client, "s1@example.edu", "wrong password!!")
    b = _login(client, "nobody@example.edu", "wrong password!!")
    assert a.status_code == b.status_code == 401
    assert a.json()["code"] == b.json()["code"] == "INVALID_CREDENTIALS"
    assert a.json()["detail"] == b.json()["detail"]


def test_login_requires_same_origin(db_engine, client):
    make_user(db_engine, "s1@example.edu")
    r = _login(client, "s1@example.edu", headers={"Origin": "https://evil.example"})
    assert r.status_code == 403 and r.json()["code"] == "ORIGIN_REJECTED"
    r = _login(client, "s1@example.edu", headers={})
    assert r.status_code == 403 and r.json()["code"] == "ORIGIN_REJECTED"


def test_lockout_after_five_failures(db_engine, client):
    make_user(db_engine, "s1@example.edu")
    for _ in range(5):
        assert _login(client, "s1@example.edu", "wrong password!!").status_code == 401
    r = _login(client, "s1@example.edu")  # right password, but locked
    assert r.status_code == 401 and r.json()["code"] == "INVALID_CREDENTIALS"
    with db_engine.connect() as conn:
        events = conn.execute(
            text("SELECT count(*) FROM security_event WHERE event_type = 'login_failure'")
        ).scalar_one()
    assert events >= 5  # recorded autonomously although the requests failed


def test_login_rate_limit(client):
    codes = [_login(client, f"x{i}@example.edu", "wrong password!!").status_code for i in range(21)]
    assert codes[:20] == [401] * 20 and codes[20] == 429


def test_unauthenticated_and_csrf(db_engine, client):
    r = client.get("/api/v1/me/profile")
    assert r.status_code == 401 and r.json()["code"] == "UNAUTHENTICATED"
    assert r.headers["content-type"].startswith("application/problem+json")
    make_user(db_engine, "s1@example.edu")
    login(client, "s1@example.edu")
    token = client.headers.pop("X-CSRF-Token")
    r = client.patch("/api/v1/me/profile", json={"display_name": "x"}, headers={"If-Match": '"1"'})
    assert r.status_code == 403 and r.json()["code"] == "CSRF_FAILED"
    client.headers["X-CSRF-Token"] = token


def test_roles_are_enforced(user_client):
    student = user_client("s1@example.edu")
    admin = user_client("a1@example.edu", "admin")
    assert student.get("/api/v1/admin/reference-versions").status_code == 403
    assert admin.get("/api/v1/me/profile").status_code == 403
    assert admin.get("/api/v1/admin/reference-versions").status_code == 200


def test_logout_revokes_session(user_client):
    c = user_client("s1@example.edu")
    assert c.post("/api/v1/auth/logout", headers={"X-CSRF-Token": "bad"}).status_code == 403
    assert c.post("/api/v1/auth/logout").status_code == 204
    assert c.get("/api/v1/me/profile").status_code == 401


def test_caller_identity_headers_are_ignored(db_engine, client):
    uid = make_user(db_engine, "s1@example.edu")
    r = client.get("/api/v1/me/profile", headers={"x-actor-id": uid, "x-actor-role": "student"})
    assert r.status_code == 401


def test_problem_json_trace_id(client):
    r = client.get("/api/v1/me/profile")
    assert r.json()["trace_id"] == r.headers["X-Trace-Id"]
    assert set(r.json()) >= {"type", "title", "status", "code", "trace_id"}
