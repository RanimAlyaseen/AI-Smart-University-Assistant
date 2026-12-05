"""M10 Study Planner service (Blueprint 6.4, PA-05, PA-11; FR-13, FR-14, BR-11).

Generation is the architect's deterministic engine (planner.domain). Plans are drafts until
saved; saved plans of one student are date-disjoint (exclusion constraint + check here) and
are revalidated against the CURRENT timetable on every read. Every write runs under the
per-student advisory lock and the plan's If-Match compare (sessions use the plan's ETag).
"""

from __future__ import annotations

import math
from datetime import UTC, date, datetime, time
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.concurrency import lock_for_write
from app.core.db_errors import is_exclusion
from app.core.http_contract import conflict, not_found, problem
from app.core.student_lock import acquire_student_lock
from app.modules.planner import repository as repo
from app.modules.planner.domain import Priority, Window, _merge, plan, revalidate
from app.modules.planner.domain import Session as PlannedSession
from app.modules.records.public import get_owned_course_record
from app.modules.reference.public import get_academic_period
from app.modules.timetable.public import hhmm, weekly_classes

ADVISORY = {
    "is_advisory": True,
    "notice": "Advisory study plan. Not an official university record or decision.",
}
MAX_PLAN_DAYS = 56
_ERROR_CODES = frozenset({"overlaps_class", "overlaps_session", "outside_plan_dates"})


def _t(value: str) -> time:
    h, m = value.split(":")
    return time(int(h), int(m))


def _minutes(t: time) -> int:
    return t.hour * 60 + t.minute


def _plan_conflict(detail: str, field: str, code: str) -> Exception:
    return problem(
        422, "PLAN_CONFLICT", detail, errors=[{"field": field, "code": code, "message": detail}]
    )


def _invalid(field: str, code: str, message: str, problem_code: str = "VALIDATION_FAILED"):
    return problem(
        422, problem_code, message, errors=[{"field": field, "code": code, "message": message}]
    )


def _required_text(value: str, field: str) -> str:
    text = value.strip()
    if not text:
        raise _invalid(field, "blank", "This field cannot be blank.")
    return text


def _check_session_against_classes(
    db: Session, student_id: str, plan_row: dict[str, Any], v: dict[str, Any]
) -> None:
    """A manual session may not overlap a class of the current timetable (PLAN_CONFLICT)."""
    classes = _classes(db, student_id, str(plan_row["academic_period_id"]))
    if _session_conflicts(v, classes):
        raise _plan_conflict(
            "The session overlaps a class in your timetable.", "body.start_time", "overlaps_class"
        )


def _normalised_parameters(params: dict[str, Any]) -> dict[str, Any]:
    return {
        "availability": params["availability"],
        "priorities": [
            {
                "course_record_id": str(p["course_record_id"]),
                "weight": p["weight"],
                "target_minutes_per_week": p.get("target_minutes_per_week"),
            }
            for p in params["priorities"]
        ],
        "session_minutes": params.get("session_minutes") or 60,
        "break_minutes": params["break_minutes"] if params.get("break_minutes") is not None else 15,
        "max_minutes_per_day": params.get("max_minutes_per_day") or 180,
        "excluded_dates": [str(d) for d in (params.get("excluded_dates") or [])],
    }


def _check_parameters(db: Session, student_id: str, params: dict[str, Any]) -> dict[str, str]:
    """Validate priorities (owned, unique) and windows; returns record id -> course code."""
    codes: dict[str, str] = {}
    for i, p in enumerate(params["priorities"]):
        rid = p["course_record_id"]
        if rid in codes:
            raise _invalid(
                f"body.parameters.priorities[{i}].course_record_id",
                "duplicate_course_priority",
                "Each course may appear only once in the priorities.",
            )
        record = get_owned_course_record(db, student_id, rid)
        if record is None:
            raise _invalid(
                f"body.parameters.priorities[{i}].course_record_id",
                "not_found",
                "The priority references a course record you do not have.",
            )
        codes[rid] = record["course_code"]
    for i, w in enumerate(params["availability"]):
        if _t(w["start_time"]) >= _t(w["end_time"]):
            raise _invalid(
                f"body.parameters.availability[{i}].end_time",
                "after_start",
                "An availability window must end after it starts.",
            )
    return codes


def _check_dates(db: Session, period_id: str, start: date, end: date) -> dict[str, Any]:
    period = get_academic_period(db, period_id)
    if period is None:
        raise _invalid("body.academic_period_id", "not_found", "Unknown academic period.")
    if period["start_date"] is None or period["end_date"] is None:
        raise _invalid(
            "body.academic_period_id",
            "period_dates_required",
            "The academic period has no dates yet, so a dated plan cannot be made.",
            "PERIOD_DATES_REQUIRED",
        )
    if start > end:
        raise _invalid("body.end_date", "before_start", "end_date must not be before start_date.")
    if (end - start).days + 1 > MAX_PLAN_DAYS:
        raise _invalid("body.end_date", "too_long", "A plan covers at most 56 days.")
    if start < period["start_date"] or end > period["end_date"]:
        raise _invalid(
            "body.start_date",
            "outside_period",
            "The plan dates must lie inside the academic period.",
        )
    return period


# --- views and on-read revalidation ------------------------------------------------------


def _classes(db: Session, student_id: str, period_id: str) -> list[Window]:
    return [
        Window(c["day_of_week"], c["start_time"], c["end_time"])
        for c in weekly_classes(db, student_id, period_id)
    ]


def _session_conflicts(s: dict[str, Any], classes: list[Window]) -> bool:
    planned = PlannedSession(s["session_date"], s["start_time"], s["end_time"], "")
    return bool(revalidate([planned], classes))


def _issues(
    plan_row: dict[str, Any],
    sessions: list[dict[str, Any]],
    classes: list[Window],
    codes: dict[str, str],
) -> list[dict[str, Any]]:
    params = plan_row["parameters"]
    issues: list[dict[str, Any]] = []
    for s in sessions:
        if _session_conflicts(s, classes):
            issues.append(
                {
                    "code": "overlaps_class",
                    "severity": "error",
                    "session_id": s["id"],
                    "detail": f"The session on {s['session_date']} at {hhmm(s['start_time'])} "
                    "overlaps a class in your current timetable.",
                }
            )
        if not plan_row["start_date"] <= s["session_date"] <= plan_row["end_date"]:
            issues.append(
                {
                    "code": "outside_plan_dates",
                    "severity": "error",
                    "session_id": s["id"],
                    "detail": "The session is outside the plan dates.",
                }
            )
        if s["origin"] == "manual" and not _inside_availability(s, params["availability"]):
            issues.append(
                {
                    "code": "outside_availability",
                    "severity": "warning",
                    "session_id": s["id"],
                    "detail": "The session is outside your availability windows.",
                }
            )
    per_day: dict[date, int] = {}
    for s in sessions:
        per_day[s["session_date"]] = per_day.get(s["session_date"], 0) + (
            _minutes(s["end_time"]) - _minutes(s["start_time"])
        )
    for day, total in sorted(per_day.items()):
        if total > params["max_minutes_per_day"]:
            issues.append(
                {
                    "code": "exceeds_daily_limit",
                    "severity": "warning",
                    "session_id": None,
                    "detail": f"{day}: {total} minutes planned, above your daily maximum of "
                    f"{params['max_minutes_per_day']}.",
                }
            )
    if plan_row["generated_at"] is not None:
        days = (plan_row["end_date"] - plan_row["start_date"]).days + 1
        if not sessions:
            issues.append(
                {
                    "code": "insufficient_time",
                    "severity": "warning",
                    "session_id": None,
                    "detail": "No free time was found in your availability for these dates.",
                }
            )
        for p in params["priorities"]:
            target = p.get("target_minutes_per_week")
            if target is None:
                continue
            needed = math.ceil(target * days / 7 / params["session_minutes"])
            planned_minutes = sum(
                _minutes(s["end_time"]) - _minutes(s["start_time"])
                for s in sessions
                if s["course_record_id"] == p["course_record_id"]
            )
            shortfall = needed * params["session_minutes"] - planned_minutes
            if shortfall > 0:
                code = codes.get(p["course_record_id"], "course")
                issues.append(
                    {
                        "code": "unmet_target",
                        "severity": "warning",
                        "session_id": None,
                        "detail": f"{code}: {shortfall} minutes short of the weekly target.",
                    }
                )
    return issues


def _inside_availability(s: dict[str, Any], availability: list[dict[str, Any]]) -> bool:
    weekday = s["session_date"].isoweekday()
    merged = _merge(
        (_minutes(_t(w["start_time"])), _minutes(_t(w["end_time"])))
        for w in availability
        if w["day_of_week"] == weekday
    )
    a, b = _minutes(s["start_time"]), _minutes(s["end_time"])
    return any(start <= a and b <= end for start, end in merged)


def _session_view(s: dict[str, Any], classes: list[Window]) -> dict[str, Any]:
    return {
        "id": s["id"],
        "study_plan_id": s["study_plan_id"],
        "session_date": s["session_date"],
        "start_time": hhmm(s["start_time"]),
        "end_time": hhmm(s["end_time"]),
        "course_record_id": s["course_record_id"],
        "activity": s["activity"],
        "origin": s["origin"],
        "conflicts_with_timetable": _session_conflicts(s, classes),
    }


def _codes_for(db: Session, student_id: str, params: dict[str, Any]) -> dict[str, str]:
    out = {}
    for p in params["priorities"]:
        record = get_owned_course_record(db, student_id, p["course_record_id"])
        if record is not None:
            out[p["course_record_id"]] = record["course_code"]
    return out


def plan_view(db: Session, student_id: str, row: dict[str, Any]) -> dict[str, Any]:
    sessions = repo.sessions_of(db, [row["id"]])
    classes = _classes(db, student_id, row["academic_period_id"])
    views = [_session_view(s, classes) for s in sessions]
    conflicting = [v["id"] for v in views if v["conflicts_with_timetable"]]
    issues = _issues(row, sessions, classes, _codes_for(db, student_id, row["parameters"]))
    return {
        "id": row["id"],
        "academic_period_id": row["academic_period_id"],
        "title": row["title"],
        "start_date": row["start_date"],
        "end_date": row["end_date"],
        "status": row["status"],
        "parameters": row["parameters"],
        "sessions": views,
        "issues": issues,
        "revalidation": {
            "status": "conflicts_with_current_timetable" if conflicting else "valid",
            "checked_at": datetime.now(UTC),
            "conflicting_session_ids": conflicting,
        },
        "row_version": row["row_version"],
        "generated_at": row["generated_at"],
        "saved_at": row["saved_at"],
        "advisory": ADVISORY,
    }


def _owned_plan(db: Session, student_id: str, plan_id: str) -> dict[str, Any]:
    row = repo.get_plan(db, student_id, plan_id)
    if row is None:
        raise not_found()
    return row


def _reload(db: Session, student_id: str, plan_id: str) -> dict[str, Any]:
    return plan_view(db, student_id, _owned_plan(db, student_id, plan_id))


# --- operations ----------------------------------------------------------------------------


def list_plans(db: Session, student_id: str) -> list[dict[str, Any]]:
    rows = repo.list_plans(db, student_id)
    sessions = repo.sessions_of(db, [r["id"] for r in rows])
    out = []
    class_cache: dict[str, list[Window]] = {}
    for r in rows:
        if r["academic_period_id"] not in class_cache:
            class_cache[r["academic_period_id"]] = _classes(db, student_id, r["academic_period_id"])
        mine = [s for s in sessions if s["study_plan_id"] == r["id"]]
        stale = any(_session_conflicts(s, class_cache[r["academic_period_id"]]) for s in mine)
        out.append(
            {
                "id": r["id"],
                "title": r["title"],
                "start_date": r["start_date"],
                "end_date": r["end_date"],
                "status": r["status"],
                "session_count": len(mine),
                "revalidation_status": "conflicts_with_current_timetable" if stale else "valid",
            }
        )
    return out


def get_plan(db: Session, student_id: str, plan_id: str) -> dict[str, Any]:
    return _reload(db, student_id, plan_id)


def create_plan(db: Session, student_id: str, body: dict[str, Any]) -> dict[str, Any]:
    start, end = date.fromisoformat(body["start_date"]), date.fromisoformat(body["end_date"])
    period_id = str(body["academic_period_id"])
    with acquire_student_lock(db, student_id):
        _check_dates(db, period_id, start, end)
        params = _normalised_parameters(body["parameters"])
        _check_parameters(db, student_id, params)
        plan_id = repo.insert_plan(
            db,
            student_id,
            {
                "academic_period_id": period_id,
                "title": _required_text(body["title"], "body.title"),
                "start_date": start,
                "end_date": end,
                "parameters": params,
            },
        )
    return _reload(db, student_id, plan_id)


def _lock_draft(db: Session, student_id: str, plan_id: str, expected: int) -> dict[str, Any]:
    row = lock_for_write(
        db, "study_plan", plan_id, expected, owner_column="student_id", owner_id=student_id
    )
    if row["status"] != "draft":
        raise problem(
            409, "STATE_TRANSITION_INVALID", "A saved plan must be revised before it is changed."
        )
    return row


def update_plan(
    db: Session, student_id: str, plan_id: str, expected: int, body: dict[str, Any]
) -> dict[str, Any]:
    with acquire_student_lock(db, student_id):
        _lock_draft(db, student_id, plan_id, expected)
        row = _owned_plan(db, student_id, plan_id)
        title = (
            _required_text(body["title"], "body.title")
            if body.get("title") is not None
            else row["title"]
        )
        params = row["parameters"]
        if body.get("parameters") is not None:
            params = _normalised_parameters(body["parameters"])
            _check_parameters(db, student_id, params)
        repo.update_plan(db, plan_id, expected, title, params)
    return _reload(db, student_id, plan_id)


def delete_plan(db: Session, student_id: str, plan_id: str, expected: int) -> None:
    with acquire_student_lock(db, student_id):
        lock_for_write(
            db, "study_plan", plan_id, expected, owner_column="student_id", owner_id=student_id
        )
        repo.delete_plan(db, plan_id)


def generate(db: Session, student_id: str, plan_id: str, expected: int) -> dict[str, Any]:
    with acquire_student_lock(db, student_id):
        _lock_draft(db, student_id, plan_id, expected)
        row = _owned_plan(db, student_id, plan_id)
        _check_dates(db, row["academic_period_id"], row["start_date"], row["end_date"])
        params = row["parameters"]
        codes = _check_parameters(db, student_id, params)
        by_code = {code: rid for rid, code in codes.items()}
        repo.delete_generated_sessions(db, plan_id)
        manual = repo.sessions_of(db, [plan_id])
        busy = [
            PlannedSession(s["session_date"], s["start_time"], s["end_time"], "busy")
            for s in manual
            + repo.other_saved_sessions(db, student_id, plan_id, row["start_date"], row["end_date"])
        ]
        try:
            sessions, _warnings = plan(
                row["start_date"],
                row["end_date"],
                [
                    Priority(
                        codes[p["course_record_id"]], p["weight"], p["target_minutes_per_week"]
                    )
                    for p in params["priorities"]
                ],
                [
                    Window(w["day_of_week"], _t(w["start_time"]), _t(w["end_time"]))
                    for w in params["availability"]
                ],
                _classes(db, student_id, row["academic_period_id"]),
                busy,
                {date.fromisoformat(d) for d in params["excluded_dates"]},
                params["session_minutes"],
                params["break_minutes"],
                params["max_minutes_per_day"],
            )
        except ValueError as exc:  # duplicate_course_priority (already checked above)
            raise _invalid("body.parameters.priorities", str(exc), str(exc)) from exc
        for s in sessions:
            repo.insert_session(
                db,
                student_id,
                plan_id,
                {
                    "course_record_id": by_code[s.course],
                    "session_date": s.day,
                    "start_time": s.start,
                    "end_time": s.end,
                    "activity": f"Study {s.course}",
                    "origin": "generated",
                },
            )
        repo.mark_generated(db, plan_id)
    return _reload(db, student_id, plan_id)


def _session_values(
    db: Session, student_id: str, row: dict[str, Any], body: dict[str, Any]
) -> dict[str, Any]:
    day = date.fromisoformat(body["session_date"])
    start, end = _t(body["start_time"]), _t(body["end_time"])
    if start >= end:
        raise _invalid("body.end_time", "after_start", "end_time must be after start_time.")
    if not row["start_date"] <= day <= row["end_date"]:
        raise _plan_conflict(
            "The session date is outside the plan dates.",
            "body.session_date",
            "outside_plan_dates",
        )
    if day.isoformat() in row["parameters"]["excluded_dates"]:
        raise _plan_conflict(
            "That date is excluded in the plan parameters.",
            "body.session_date",
            "outside_plan_dates",
        )
    record_id = body.get("course_record_id")
    if record_id is not None:
        record_id = str(record_id)
        if get_owned_course_record(db, student_id, record_id) is None:
            raise _invalid("body.course_record_id", "not_found", "Unknown course record.")
    return {
        "course_record_id": record_id,
        "session_date": day,
        "start_time": start,
        "end_time": end,
        "activity": _required_text(body["activity"], "body.activity"),
    }


def _check_session_overlap(
    db: Session, plan_id: str, v: dict[str, Any], exclude: str | None = None
) -> None:
    for s in repo.sessions_of(db, [plan_id]):
        if s["id"] == exclude or s["session_date"] != v["session_date"]:
            continue
        if s["start_time"] < v["end_time"] and v["start_time"] < s["end_time"]:
            raise _plan_conflict(
                "The session overlaps another session of this plan.",
                "body.start_time",
                "overlaps_session",
            )


def _write_session(db: Session, action: Any) -> None:
    try:
        with db.begin_nested():
            action()
    except IntegrityError as exc:  # exclusion constraint: overlap inside the plan (CT-03)
        if not is_exclusion(exc):
            raise
        raise _plan_conflict(
            "The session overlaps another session of this plan.",
            "body.start_time",
            "overlaps_session",
        ) from exc


def add_session(
    db: Session, student_id: str, plan_id: str, expected: int, body: dict[str, Any]
) -> dict[str, Any]:
    with acquire_student_lock(db, student_id):
        _lock_draft(db, student_id, plan_id, expected)
        row = _owned_plan(db, student_id, plan_id)
        v = _session_values(db, student_id, row, body)
        _check_session_against_classes(db, student_id, row, v)
        _check_session_overlap(db, plan_id, v)
        _write_session(
            db, lambda: repo.insert_session(db, student_id, plan_id, {**v, "origin": "manual"})
        )
    return _reload(db, student_id, plan_id)


def update_session(
    db: Session,
    student_id: str,
    plan_id: str,
    session_id: str,
    expected: int,
    body: dict[str, Any],
) -> dict[str, Any]:
    with acquire_student_lock(db, student_id):
        _lock_draft(db, student_id, plan_id, expected)
        row = _owned_plan(db, student_id, plan_id)
        if repo.get_session(db, plan_id, session_id) is None:
            raise not_found()
        v = _session_values(db, student_id, row, body)
        _check_session_against_classes(db, student_id, row, v)
        _check_session_overlap(db, plan_id, v, exclude=session_id)
        _write_session(db, lambda: repo.update_session(db, session_id, v))
    return _reload(db, student_id, plan_id)


def delete_session(
    db: Session, student_id: str, plan_id: str, session_id: str, expected: int
) -> dict[str, Any]:
    with acquire_student_lock(db, student_id):
        _lock_draft(db, student_id, plan_id, expected)
        if repo.get_session(db, plan_id, session_id) is None:
            raise not_found()
        repo.delete_session(db, session_id)
    return _reload(db, student_id, plan_id)


def save(db: Session, student_id: str, plan_id: str, expected: int) -> dict[str, Any]:
    with acquire_student_lock(db, student_id):
        _lock_draft(db, student_id, plan_id, expected)
        row = _owned_plan(db, student_id, plan_id)
        view = plan_view(db, student_id, row)
        errors = [i for i in view["issues"] if i["severity"] == "error"]
        if errors:
            raise problem(
                422,
                "PLAN_CONFLICT",
                "Resolve the plan's error-level issues before saving.",
                errors=[
                    {
                        "field": f"sessions.{i['session_id']}",
                        "code": i["code"],
                        "message": i["detail"],
                    }
                    for i in errors
                ],
            )
        if repo.overlapping_saved_plan(db, student_id, plan_id, row["start_date"], row["end_date"]):
            raise conflict("Another saved plan covers some of these dates.", "PLAN_PERIOD_OVERLAP")
        try:
            with db.begin_nested():
                repo.set_status(db, plan_id, "saved")
        except IntegrityError as exc:  # exclusion constraint on saved plans (CT-02)
            if not is_exclusion(exc):
                raise
            raise conflict(
                "Another saved plan covers some of these dates.", "PLAN_PERIOD_OVERLAP"
            ) from exc
    return _reload(db, student_id, plan_id)


def revise(db: Session, student_id: str, plan_id: str, expected: int) -> dict[str, Any]:
    with acquire_student_lock(db, student_id):
        row = lock_for_write(
            db, "study_plan", plan_id, expected, owner_column="student_id", owner_id=student_id
        )
        if row["status"] != "saved":
            raise problem(409, "STATE_TRANSITION_INVALID", "Only a saved plan can be revised.")
        repo.set_status(db, plan_id, "draft")
    return _reload(db, student_id, plan_id)


# --- reads for W1 and M11 ------------------------------------------------------------------


def affected_saved_plan_ids(
    db: Session, student_id: str, period_id: str, windows: list[tuple[int, time, time]]
) -> list[str]:
    """Saved plans of the period with a session on a changed weekly window (old or new slot)."""
    affected = []
    plans = repo.saved_plans_in_period(db, student_id, period_id)
    sessions = repo.sessions_of(db, [p["id"] for p in plans])
    for p in plans:
        for s in sessions:
            if s["study_plan_id"] != p["id"]:
                continue
            day = s["session_date"].isoweekday()
            if any(
                d == day and s["start_time"] < end and start < s["end_time"]
                for d, start, end in windows
            ):
                affected.append(p["id"])
                break
    return sorted(affected)


def next_sessions(db: Session, student_id: str, today: date, n: int = 5) -> list[dict[str, Any]]:
    rows = repo.upcoming_saved_sessions(db, student_id, today, n)
    cache: dict[str, list[Window]] = {}
    out = []
    for s in rows:
        pid = s.pop("academic_period_id")
        if pid not in cache:
            cache[pid] = _classes(db, student_id, pid)
        out.append(_session_view(s, cache[pid]))
    return out
