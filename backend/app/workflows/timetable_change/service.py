"""W1 Timetable change workflow (PA-13): one transaction under the per-student lock.

createSlot / updateSlot / deleteSlot always succeed when valid (the timetable is the source of
truth) and report the saved study plans whose sessions now need attention. Calls only
M4 timetable.public and M10 planner.public. Rewritten from the PR #3 version, which handled
only creation and returned a non-contract shape.
"""

from __future__ import annotations

from datetime import time
from typing import Any

from sqlalchemy.orm import Session

from app.core.student_lock import acquire_student_lock
from app.modules.planner.public import affected_saved_plan_ids
from app.modules.timetable.public import delete_slot, save_slot


def _t(value: str) -> time:
    h, m = value.split(":")
    return time(int(h), int(m))


def _affected(
    db: Session, student_id: str, windows: list[tuple[str, int, time, time]]
) -> list[str]:
    ids: set[str] = set()
    for period_id in {w[0] for w in windows}:
        mine = [(d, s, e) for p, d, s, e in windows if p == period_id]
        ids.update(affected_saved_plan_ids(db, student_id, period_id, mine))
    return sorted(ids)


def create_slot(db: Session, student_id: str, body: dict[str, Any]) -> dict[str, Any]:
    with acquire_student_lock(db, student_id):
        result, _ = save_slot(db, student_id, body)
        slot = result["slot"]
        windows = [
            (
                slot["academic_period_id"],
                slot["day_of_week"],
                _t(slot["start_time"]),
                _t(slot["end_time"]),
            )
        ]
        return {**result, "affected_saved_plan_ids": _affected(db, student_id, windows)}


def update_slot(
    db: Session, student_id: str, slot_id: str, expected: int, body: dict[str, Any]
) -> dict[str, Any]:
    with acquire_student_lock(db, student_id):
        result, previous = save_slot(db, student_id, body, slot_id, expected)
        slot = result["slot"]
        windows = [
            (
                slot["academic_period_id"],
                slot["day_of_week"],
                _t(slot["start_time"]),
                _t(slot["end_time"]),
            )
        ]
        if previous is not None:
            windows.append(
                (
                    previous["academic_period_id"],
                    previous["day_of_week"],
                    previous["start_time"],
                    previous["end_time"],
                )
            )
        return {**result, "affected_saved_plan_ids": _affected(db, student_id, windows)}


def remove_slot(db: Session, student_id: str, slot_id: str, expected: int) -> list[str]:
    with acquire_student_lock(db, student_id):
        previous = delete_slot(db, student_id, slot_id, expected)
        return _affected(
            db,
            student_id,
            [
                (
                    previous["academic_period_id"],
                    previous["day_of_week"],
                    previous["start_time"],
                    previous["end_time"],
                )
            ],
        )
