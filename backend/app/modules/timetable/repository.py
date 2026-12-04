"""M4 persistence: `timetable_slot` (schema.sql M4)."""

from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

_COLS = (
    "s.id::text AS id, s.course_record_id::text AS course_record_id, r.course_code, "
    "s.academic_period_id::text AS academic_period_id, s.day_of_week, s.start_time, s.end_time, "
    "s.location, s.row_version"
)


def list_slots(db: Session, student_id: str, period_id: str) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in db.execute(
            text(
                f"SELECT {_COLS} FROM timetable_slot s JOIN course_record r "
                "ON r.id = s.course_record_id WHERE s.student_id = :sid "
                "AND s.academic_period_id = CAST(:pid AS uuid) "
                "ORDER BY s.day_of_week, s.start_time, r.course_code"
            ),
            {"sid": student_id, "pid": period_id},
        )
        .mappings()
        .all()
    ]


def get_slot(db: Session, student_id: str, slot_id: str) -> dict[str, Any] | None:
    row = (
        db.execute(
            text(
                f"SELECT {_COLS} FROM timetable_slot s JOIN course_record r "
                "ON r.id = s.course_record_id WHERE s.id = :id AND s.student_id = :sid"
            ),
            {"id": slot_id, "sid": student_id},
        )
        .mappings()
        .first()
    )
    return dict(row) if row else None


def duplicate_exists(
    db: Session, student_id: str, v: dict[str, Any], exclude: str | None = None
) -> bool:
    sql = (
        "SELECT 1 FROM timetable_slot WHERE student_id = :sid "
        "AND course_record_id = CAST(:course_record_id AS uuid) "
        "AND academic_period_id = CAST(:academic_period_id AS uuid) "
        "AND day_of_week = :day_of_week AND start_time = :start_time"
    )
    params = {**v, "sid": student_id}
    if exclude:
        sql += " AND id <> CAST(:x AS uuid)"
        params["x"] = exclude
    return db.execute(text(sql), params).first() is not None


def insert_slot(db: Session, student_id: str, v: dict[str, Any]) -> str:
    return str(
        db.execute(
            text(
                "INSERT INTO timetable_slot (student_id, course_record_id, academic_period_id, "
                "day_of_week, start_time, end_time, location) VALUES (:sid, "
                "CAST(:course_record_id AS uuid), CAST(:academic_period_id AS uuid), "
                ":day_of_week, :start_time, :end_time, :location) RETURNING id::text"
            ),
            {**v, "sid": student_id},
        ).scalar_one()
    )


def update_slot(db: Session, slot_id: str, expected: int, v: dict[str, Any]) -> None:
    db.execute(
        text(
            "UPDATE timetable_slot SET course_record_id = CAST(:course_record_id AS uuid), "
            "academic_period_id = CAST(:academic_period_id AS uuid), day_of_week = :day_of_week, "
            "start_time = :start_time, end_time = :end_time, location = :location "
            "WHERE id = :id AND row_version = :v"
        ),
        {**v, "id": slot_id, "v": expected},
    )


def delete_slot(db: Session, slot_id: str) -> None:
    db.execute(text("DELETE FROM timetable_slot WHERE id = :id"), {"id": slot_id})
