"""M10 persistence: study_plan and study_session (schema.sql M10)."""

from __future__ import annotations

import json
from datetime import date
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

_PLAN = (
    "id::text AS id, academic_period_id::text AS academic_period_id, title, start_date, "
    "end_date, status, parameters, generated_at, saved_at, row_version"
)
_SESSION = (
    "id::text AS id, study_plan_id::text AS study_plan_id, session_date, start_time, end_time, "
    "course_record_id::text AS course_record_id, activity, origin"
)


def _rows(db: Session, sql: str, params: dict[str, Any]) -> list[dict[str, Any]]:
    return [dict(r) for r in db.execute(text(sql), params).mappings().all()]


def list_plans(db: Session, student_id: str) -> list[dict[str, Any]]:
    return _rows(
        db,
        f"SELECT {_PLAN} FROM study_plan WHERE student_id = :sid ORDER BY start_date, created_at",
        {"sid": student_id},
    )


def get_plan(db: Session, student_id: str, plan_id: str) -> dict[str, Any] | None:
    rows = _rows(
        db,
        f"SELECT {_PLAN} FROM study_plan WHERE id = :id AND student_id = :sid",
        {"id": plan_id, "sid": student_id},
    )
    return rows[0] if rows else None


def insert_plan(db: Session, student_id: str, v: dict[str, Any]) -> str:
    return str(
        db.execute(
            text(
                "INSERT INTO study_plan (student_id, academic_period_id, title, start_date, "
                "end_date, parameters) VALUES (:sid, CAST(:academic_period_id AS uuid), :title, "
                ":start_date, :end_date, CAST(:parameters AS jsonb)) RETURNING id::text"
            ),
            {**v, "sid": student_id, "parameters": json.dumps(v["parameters"])},
        ).scalar_one()
    )


def update_plan(db: Session, plan_id: str, expected: int, title: str, parameters: dict) -> None:
    db.execute(
        text(
            "UPDATE study_plan SET title = :t, parameters = CAST(:p AS jsonb) "
            "WHERE id = :id AND row_version = :v"
        ),
        {"t": title, "p": json.dumps(parameters), "id": plan_id, "v": expected},
    )


def set_status(db: Session, plan_id: str, status: str) -> None:
    db.execute(
        text(
            "UPDATE study_plan SET status = :s, saved_at = CASE WHEN :s = 'saved' THEN now() "
            "ELSE saved_at END WHERE id = :id"
        ),
        {"s": status, "id": plan_id},
    )


def mark_generated(db: Session, plan_id: str) -> None:
    db.execute(text("UPDATE study_plan SET generated_at = now() WHERE id = :id"), {"id": plan_id})


def touch_plan(db: Session, plan_id: str) -> None:
    db.execute(
        text("UPDATE study_plan SET row_version = row_version WHERE id = :id"), {"id": plan_id}
    )


def delete_plan(db: Session, plan_id: str) -> None:
    db.execute(text("DELETE FROM study_plan WHERE id = :id"), {"id": plan_id})


def sessions_of(db: Session, plan_ids: list[str]) -> list[dict[str, Any]]:
    if not plan_ids:
        return []
    return _rows(
        db,
        f"SELECT {_SESSION} FROM study_session WHERE study_plan_id = ANY(CAST(:ids AS uuid[])) "
        "ORDER BY session_date, start_time",
        {"ids": plan_ids},
    )


def other_saved_sessions(
    db: Session, student_id: str, plan_id: str, start: date, end: date
) -> list[dict[str, Any]]:
    return _rows(
        db,
        f"SELECT {_SESSION.replace('id::text AS id,', 's.id::text AS id,', 1)} "
        "FROM study_session s JOIN study_plan p ON p.id = s.study_plan_id "
        "WHERE s.student_id = :sid AND p.status = 'saved' AND p.id <> CAST(:pid AS uuid) "
        "AND s.session_date BETWEEN :a AND :b",
        {"sid": student_id, "pid": plan_id, "a": start, "b": end},
    )


def overlapping_saved_plan(
    db: Session, student_id: str, plan_id: str, start: date, end: date
) -> bool:
    return (
        db.execute(
            text(
                "SELECT 1 FROM study_plan WHERE student_id = :sid AND status = 'saved' "
                "AND id <> CAST(:pid AS uuid) AND start_date <= :b AND end_date >= :a"
            ),
            {"sid": student_id, "pid": plan_id, "a": start, "b": end},
        ).first()
        is not None
    )


def get_session(db: Session, plan_id: str, session_id: str) -> dict[str, Any] | None:
    rows = _rows(
        db,
        f"SELECT {_SESSION} FROM study_session WHERE id = :id AND study_plan_id = :p",
        {"id": session_id, "p": plan_id},
    )
    return rows[0] if rows else None


def insert_session(db: Session, student_id: str, plan_id: str, v: dict[str, Any]) -> str:
    return str(
        db.execute(
            text(
                "INSERT INTO study_session (student_id, study_plan_id, course_record_id, "
                "session_date, start_time, end_time, activity, origin) VALUES (:sid, :pid, "
                "CAST(:course_record_id AS uuid), :session_date, :start_time, :end_time, "
                ":activity, :origin) RETURNING id::text"
            ),
            {**v, "sid": student_id, "pid": plan_id},
        ).scalar_one()
    )


def update_session(db: Session, session_id: str, v: dict[str, Any]) -> None:
    db.execute(
        text(
            "UPDATE study_session SET course_record_id = CAST(:course_record_id AS uuid), "
            "session_date = :session_date, start_time = :start_time, end_time = :end_time, "
            "activity = :activity, origin = 'manual' WHERE id = :id"
        ),
        {**v, "id": session_id},
    )


def delete_session(db: Session, session_id: str) -> None:
    db.execute(text("DELETE FROM study_session WHERE id = :id"), {"id": session_id})


def delete_generated_sessions(db: Session, plan_id: str) -> None:
    db.execute(
        text("DELETE FROM study_session WHERE study_plan_id = :p AND origin = 'generated'"),
        {"p": plan_id},
    )


def saved_plans_in_period(db: Session, student_id: str, period_id: str) -> list[dict[str, Any]]:
    return _rows(
        db,
        f"SELECT {_PLAN} FROM study_plan WHERE student_id = :sid AND status = 'saved' "
        "AND academic_period_id = CAST(:p AS uuid)",
        {"sid": student_id, "p": period_id},
    )


def upcoming_saved_sessions(db: Session, student_id: str, today: date, n: int) -> list[dict]:
    return _rows(
        db,
        f"SELECT {_SESSION.replace('id::text AS id,', 's.id::text AS id,', 1)}, "
        "p.academic_period_id::text AS academic_period_id FROM study_session s "
        "JOIN study_plan p ON p.id = s.study_plan_id WHERE s.student_id = :sid "
        "AND p.status = 'saved' AND s.session_date >= :d "
        "ORDER BY s.session_date, s.start_time LIMIT :n",
        {"sid": student_id, "d": today, "n": n},
    )
