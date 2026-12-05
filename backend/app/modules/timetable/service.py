"""M4 Timetable service: weekly slots per academic period, conflicts flagged on read."""

from __future__ import annotations

from datetime import date, time
from typing import Any

from sqlalchemy.orm import Session

from app.core.clock import local_today
from app.core.concurrency import lock_for_write
from app.core.http_contract import not_found, problem
from app.modules.records.public import get_owned_course_record
from app.modules.reference.public import current_academic_period, get_academic_period
from app.modules.timetable import repository as repo
from app.modules.timetable.domain import SlotWindow, find_conflicts, valid_interval


def hhmm(value: time) -> str:
    return value.strftime("%H:%M")


def _parse(value: str) -> time:
    h, m = value.split(":")
    return time(int(h), int(m))


def _views(rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    windows = [SlotWindow(r["id"], r["day_of_week"], r["start_time"], r["end_time"]) for r in rows]
    conflicts = find_conflicts(windows)
    involved = {c.slot_a_id for c in conflicts} | {c.slot_b_id for c in conflicts}
    slots = [
        {
            "id": r["id"],
            "course_record_id": r["course_record_id"],
            "course_code": r["course_code"],
            "academic_period_id": r["academic_period_id"],
            "day_of_week": r["day_of_week"],
            "start_time": hhmm(r["start_time"]),
            "end_time": hhmm(r["end_time"]),
            "location": r["location"],
            "has_conflict": r["id"] in involved,
            "row_version": r["row_version"],
        }
        for r in rows
    ]
    conflict_views = [
        {
            "slot_a_id": c.slot_a_id,
            "slot_b_id": c.slot_b_id,
            "day_of_week": c.day_of_week,
            "overlap_start": hhmm(c.overlap_start),
            "overlap_end": hhmm(c.overlap_end),
        }
        for c in conflicts
    ]
    return slots, conflict_views


def get_timetable(db: Session, student_id: str, period_id: str | None) -> dict[str, Any]:
    if period_id is None:
        current = current_academic_period(db, local_today())
        if current is None:
            raise not_found("No academic period exists yet.")
        period_id = current["id"]
    elif get_academic_period(db, period_id) is None:
        raise not_found("Unknown academic period.")
    slots, conflicts = _views(repo.list_slots(db, student_id, period_id))
    return {"academic_period_id": period_id, "slots": slots, "conflicts": conflicts}


def _values(db: Session, student_id: str, body: dict[str, Any]) -> dict[str, Any]:
    record_id = str(body["course_record_id"])
    if get_owned_course_record(db, student_id, record_id) is None:
        raise not_found("Course record not found.")
    period_id = str(body["academic_period_id"])
    if get_academic_period(db, period_id) is None:
        raise not_found("Academic period not found.")
    start, end = _parse(body["start_time"]), _parse(body["end_time"])
    if not valid_interval(start, end):
        raise problem(
            422,
            "VALIDATION_FAILED",
            "The end time must be after the start time.",
            errors=[
                {
                    "field": "body.end_time",
                    "code": "after_start",
                    "message": "end_time must be after start_time.",
                }
            ],
        )
    return {
        "course_record_id": record_id,
        "academic_period_id": period_id,
        "day_of_week": body["day_of_week"],
        "start_time": start,
        "end_time": end,
        "location": (body.get("location") or None),
    }


def _duplicate() -> Exception:
    return problem(
        422,
        "VALIDATION_FAILED",
        "This course already has a slot starting at that time on that day.",
        errors=[
            {"field": "body.start_time", "code": "duplicate_slot", "message": "Duplicate slot."}
        ],
    )


def _result(db: Session, student_id: str, slot_id: str) -> dict[str, Any]:
    row = repo.get_slot(db, student_id, slot_id)
    assert row is not None
    slots, conflicts = _views(repo.list_slots(db, student_id, row["academic_period_id"]))
    slot = next(s for s in slots if s["id"] == slot_id)
    mine = [c for c in conflicts if slot_id in (c["slot_a_id"], c["slot_b_id"])]
    return {"slot": slot, "conflicts": mine}


def save_slot(
    db: Session,
    student_id: str,
    body: dict[str, Any],
    slot_id: str | None = None,
    expected: int | None = None,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """Create (slot_id None) or update a slot. Returns (result, previous slot row or None).
    The caller (W1) holds the per-student lock and owns the transaction."""
    previous = None
    if slot_id is not None:
        assert expected is not None
        lock_for_write(
            db, "timetable_slot", slot_id, expected, owner_column="student_id", owner_id=student_id
        )
        previous = repo.get_slot(db, student_id, slot_id)
    values = _values(db, student_id, body)
    if repo.duplicate_exists(db, student_id, values, exclude=slot_id):
        raise _duplicate()
    if slot_id is None:
        slot_id = repo.insert_slot(db, student_id, values)
    else:
        repo.update_slot(db, slot_id, expected or 0, values)
    return _result(db, student_id, slot_id), previous


def delete_slot(db: Session, student_id: str, slot_id: str, expected: int) -> dict[str, Any]:
    lock_for_write(
        db, "timetable_slot", slot_id, expected, owner_column="student_id", owner_id=student_id
    )
    previous = repo.get_slot(db, student_id, slot_id)
    assert previous is not None
    repo.delete_slot(db, slot_id)
    return previous


def weekly_classes(db: Session, student_id: str, period_id: str) -> list[dict[str, Any]]:
    return [
        {
            "id": r["id"],
            "day_of_week": r["day_of_week"],
            "start_time": r["start_time"],
            "end_time": r["end_time"],
            "course_record_id": r["course_record_id"],
        }
        for r in repo.list_slots(db, student_id, period_id)
    ]


def conflict_count(db: Session, student_id: str, period_id: str) -> int:
    return len(_views(repo.list_slots(db, student_id, period_id))[1])


def current_period(db: Session, today: date) -> dict[str, Any] | None:
    """The current academic period (M5) for M11, which may not read M5 directly."""
    return current_academic_period(db, today)
