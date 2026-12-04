"""Student modules (M2, M3, M4/W1, M6, M10, M11) end to end on PostgreSQL with the dev seed.

Data is the SYNTHETIC demo seed (docs/architecture/seed) plus the architecture import documents,
published with the label "DEV SEED - NOT HUMAN VERIFIED". The grading scheme is the BA V1.1
provisional transcription, so a complete GPA is correctly unavailable (Blueprint 6.1, G-08).
"""

from __future__ import annotations

import pytest
from sqlalchemy import text

from tests.conftest import login

pytestmark = pytest.mark.pg
S1 = "demo.student1@example.test"
S2 = "demo.student2@example.test"


@pytest.fixture
def s1(seeded, client):
    return login(client, S1)


@pytest.fixture
def other(seeded, client):
    from fastapi.testclient import TestClient

    c = TestClient(client.app, base_url="http://localhost:5173")
    yield login(c, S2)
    c.close()


def _period(db_engine, year, term):
    with db_engine.connect() as conn:
        return conn.execute(
            text("SELECT id::text FROM academic_period WHERE academic_year = :y AND term = :t"),
            {"y": year, "t": term},
        ).scalar_one()


# --- M2 profile ------------------------------------------------------------------------------


def test_profile_etag_and_preconditions(s1, seeded):
    r = s1.get("/api/v1/me/profile")
    assert r.status_code == 200
    etag = r.headers["ETag"]
    body = r.json()
    pinned = body["curriculum"]["reference"]["reference_version_id"]
    assert pinned == str(seeded["published"]["curriculum"]["id"])
    assert body["curriculum_is_superseded"] is False
    assert s1.patch("/api/v1/me/profile", json={"display_name": "X"}).status_code == 428
    r = s1.patch("/api/v1/me/profile", json={"display_name": "Renamed"}, headers={"If-Match": etag})
    assert r.status_code == 200 and r.json()["display_name"] == "Renamed"
    assert r.headers["ETag"] != etag
    stale = s1.patch("/api/v1/me/profile", json={"display_name": "Y"}, headers={"If-Match": etag})
    assert stale.status_code == 412 and stale.headers["ETag"] == r.headers["ETag"]


def test_profile_rejects_unpublished_curriculum(s1):
    etag = s1.get("/api/v1/me/profile").headers["ETag"]
    r = s1.patch(
        "/api/v1/me/profile",
        json={"curriculum_version_id": "00000000-0000-4000-8000-000000000000"},
        headers={"If-Match": etag},
    )
    assert r.status_code == 422


# --- M3 records and ownership ----------------------------------------------------------------


def test_records_list_create_and_ownership(s1, other, db_engine):
    records = s1.get("/api/v1/me/course-records").json()
    assert {r["course_code"] for r in records} >= {"SYN101", "SYN307"}
    period = _period(db_engine, "2026-2027", "fall")
    r = s1.post(
        "/api/v1/me/course-records",
        json={
            "course_code": "SYN201",
            "course_title": "SYNTHETIC Data Structures",
            "entry_source": "manual",
            "first_attempt": {"academic_period_id": period, "ects": 6, "grade_state": "pending"},
        },
    )
    assert r.status_code == 201, r.text
    rid = r.json()["id"]
    # another student can neither read nor change it (404, no existence leak)
    assert other.get(f"/api/v1/me/course-records/{rid}").status_code == 404
    r2 = other.patch(
        f"/api/v1/me/course-records/{rid}",
        json={"course_title": "hijack"},
        headers={"If-Match": '"1"'},
    )
    assert r2.status_code == 404
    dup = s1.post(
        "/api/v1/me/course-records",
        json={"course_code": "SYN201", "course_title": "again", "entry_source": "manual"},
    )
    assert dup.status_code == 409


def test_attempt_validation(s1, db_engine):
    rec = next(
        r for r in s1.get("/api/v1/me/course-records").json() if r["course_code"] == "SYN101"
    )
    period = _period(db_engine, "2025-2026", "fall")  # SYN101 already has an attempt there
    r = s1.post(
        f"/api/v1/me/course-records/{rec['id']}/attempts",
        json={
            "academic_period_id": period,
            "ects": 6,
            "grade_state": "graded",
            "letter_grade": "AA",
        },
        headers={"If-Match": f'"{rec["row_version"]}"'},
    )
    assert r.status_code == 409
    r = s1.post(
        f"/api/v1/me/course-records/{rec['id']}/attempts",
        json={"academic_period_id": period, "ects": 6, "grade_state": "graded"},
        headers={"If-Match": f'"{rec["row_version"]}"'},
    )
    assert r.status_code == 422


# --- M6 GPA and graduation -------------------------------------------------------------------


def test_gpa_with_provisional_scheme_is_unavailable_with_estimate(s1):
    r = s1.get("/api/v1/me/gpa", params={"scope": "cumulative"})
    assert r.status_code == 200
    g = r.json()
    assert g["status"] == "unavailable" and g["gpa"] is None
    assert "unverified_grade_rule_affects_gpa" in g["unavailable_reasons"]
    assert g["partial_estimate"]["is_complete"] is False
    assert g["advisory"]["is_advisory"] is True
    reasons = {(e["course_code"], e["reason"]) for e in g["excluded_attempts"]}
    assert ("SYN307", "grade_pending") in reasons
    assert ("SYN102", "superseded_by_later_attempt") in reasons
    assert g["grading_scheme"]["reference_key"] == "ISU-GRADING"


def test_gpa_semester_requires_period(s1, db_engine):
    assert s1.get("/api/v1/me/gpa", params={"scope": "semester"}).status_code == 422
    assert s1.get("/api/v1/me/gpa", params={"scope": "yearly"}).status_code == 422
    period = _period(db_engine, "2025-2026", "spring")
    r = s1.get("/api/v1/me/gpa", params={"scope": "semester", "periodId": period})
    assert r.status_code == 200 and r.json()["academic_period_id"] == period


def test_graduation_assessment(s1):
    r = s1.get("/api/v1/me/graduation-assessment")
    assert r.status_code == 200
    a = r.json()
    assert a["status"] in ("unresolved", "outstanding")
    codes = {q["requirement_code"]: q for q in a["requirements"]}
    assert codes["TOTAL_ECTS"]["requirement_type"] == "total_ects"
    assert codes["MIN_GPA"]["status"] == "unresolved"  # partial GPA never satisfies (PA-03)
    assert codes["MIN_GPA"]["reason"] == "complete_gpa_required"
    assert codes["INTERNSHIP-1"]["status"] == "outstanding"  # recorded in progress
    used = [c for q in a["requirements"] for c in (q["allocated_course_codes"] or [])]
    assert len(used) == len(set(used))  # no course counted twice
    assert a["credit_progress"]["percent"] <= 100
    assert a["curriculum"]["is_synthetic"] is True


def test_graduation_unavailable_without_curriculum(user_client):
    c = user_client("fresh@example.edu")
    a = c.get("/api/v1/me/graduation-assessment").json()
    assert a["status"] == "unavailable" and a["unavailable_reason"] == "no_curriculum_selected"


# --- M4 timetable and W1 ---------------------------------------------------------------------


def test_timetable_conflicts_and_w1_writes(s1, other, db_engine):
    period = _period(db_engine, "2026-2027", "fall")
    t = s1.get("/api/v1/me/timetable", params={"periodId": period}).json()
    assert len(t["conflicts"]) == 1  # seeded overlap SYN307 / SYN499 on Monday
    rec = next(
        r for r in s1.get("/api/v1/me/course-records").json() if r["course_code"] == "SYN307"
    )
    r = s1.post(
        "/api/v1/me/timetable/slots",
        json={
            "course_record_id": rec["id"],
            "academic_period_id": period,
            "day_of_week": 5,
            "start_time": "09:00",
            "end_time": "10:30",
        },
    )
    assert r.status_code == 201, r.text
    slot, etag = r.json()["slot"], r.headers["ETag"]
    assert r.json()["affected_saved_plan_ids"] == []
    bad = dict(day_of_week=5, start_time="11:00", end_time="10:00")
    body = {"course_record_id": rec["id"], "academic_period_id": period, **bad}
    assert (
        s1.patch(
            f"/api/v1/me/timetable/slots/{slot['id']}", json=body, headers={"If-Match": etag}
        ).status_code
        == 422
    )
    body.update(start_time="10:00", end_time="12:00")
    r = s1.patch(f"/api/v1/me/timetable/slots/{slot['id']}", json=body, headers={"If-Match": etag})
    assert r.status_code == 200
    assert (
        s1.delete(
            f"/api/v1/me/timetable/slots/{slot['id']}", headers={"If-Match": etag}
        ).status_code
        == 412
    )
    assert (
        other.delete(
            f"/api/v1/me/timetable/slots/{slot['id']}", headers={"If-Match": r.headers["ETag"]}
        ).status_code
        == 404
    )
    assert (
        s1.delete(
            f"/api/v1/me/timetable/slots/{slot['id']}", headers={"If-Match": r.headers["ETag"]}
        ).status_code
        == 204
    )


# --- M10 planner with W1 revalidation --------------------------------------------------------


def test_plan_generate_save_and_timetable_change(s1, db_engine):
    period = _period(db_engine, "2026-2027", "fall")
    recs = {r["course_code"]: r for r in s1.get("/api/v1/me/course-records").json()}
    params = {
        "availability": [
            {"day_of_week": d, "start_time": "08:00", "end_time": "20:00"} for d in range(1, 6)
        ],
        "priorities": [
            {"course_record_id": recs["SYN307"]["id"], "weight": 3, "target_minutes_per_week": 120}
        ],
    }
    r = s1.post(
        "/api/v1/me/study-plans",
        json={
            "academic_period_id": period,
            "title": "Week plan",
            "start_date": "2026-10-05",
            "end_date": "2026-10-11",
            "parameters": params,
        },
    )
    assert r.status_code == 201, r.text
    plan = r.json()
    r = s1.post(
        f"/api/v1/me/study-plans/{plan['id']}/generate",
        headers={"If-Match": f'"{plan["row_version"]}"'},
    )
    assert r.status_code == 200, r.text
    plan = r.json()
    assert plan["sessions"], "generator produced sessions"
    r = s1.post(
        f"/api/v1/me/study-plans/{plan['id']}/save", headers={"If-Match": r.headers["ETag"]}
    )
    assert r.status_code == 200, r.text
    saved = r.json()
    assert saved["status"] == "saved"
    first = saved["sessions"][0]
    day = __import__("datetime").date.fromisoformat(first["session_date"]).isoweekday()
    # a new class exactly over a saved session: the change is saved and the plan is reported
    w = s1.post(
        "/api/v1/me/timetable/slots",
        json={
            "course_record_id": recs["SYN307"]["id"],
            "academic_period_id": period,
            "day_of_week": day,
            "start_time": first["start_time"],
            "end_time": first["end_time"],
        },
    )
    assert w.status_code == 201, w.text
    assert w.json()["affected_saved_plan_ids"] == [plan["id"]]
    again = s1.get(f"/api/v1/me/study-plans/{plan['id']}").json()
    assert again["revalidation"]["status"] == "conflicts_with_current_timetable"


# --- M11 dashboard ---------------------------------------------------------------------------


def test_dashboard_composes_indicators(s1):
    r = s1.get("/api/v1/me/dashboard")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["cumulative_gpa"]["status"] == "unavailable"
    assert d["graduation"]["status"] in ("unresolved", "outstanding")
    assert d["advisory"]["is_advisory"] is True
    assert len(d["next_study_sessions"]) <= 5


# --- admin M5 ------------------------------------------------------------------------------


def test_admin_reference_lifecycle(user_client, seeded):
    admin = user_client("admin@example.edu", "admin")
    versions = admin.get("/api/v1/admin/reference-versions").json()
    assert {v["status"] for v in versions} == {"published"}
    assert all(v["verified_by_name"] == "DEV SEED - NOT HUMAN VERIFIED" for v in versions)
    cur = seeded["published"]["curriculum"]
    r = admin.post(
        "/api/v1/admin/reference-versions",
        json={
            "kind": "curriculum",
            "reference_key": cur["reference_key"],
            "version_label": "copy-1",
            "is_synthetic": True,
            "copy_from_version_id": str(cur["id"]),
        },
    )
    assert r.status_code == 201, r.text
    new = r.json()
    r = admin.post(
        f"/api/v1/admin/reference-versions/{new['id']}/publish",
        headers={"If-Match": r.headers["ETag"]},
    )
    assert r.status_code == 409 and r.json()["code"] == "STATE_TRANSITION_INVALID"
    assert admin.get("/api/v1/curricula").status_code == 200
