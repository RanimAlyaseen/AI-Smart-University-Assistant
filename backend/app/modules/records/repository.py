"""M3 persistence: course_record, course_attempt, completion_record (schema.sql M3)."""

from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

_RECORD = (
    "r.id::text AS id, r.course_code, r.course_title, r.entry_source, r.updated_at, r.row_version"
)
_ATTEMPT = (
    "a.id::text AS id, a.course_record_id::text AS course_record_id, "
    "a.academic_period_id::text AS academic_period_id, a.attempt_no, a.ects, a.grade_state, "
    "a.letter_grade, a.data_origin, a.updated_at, a.row_version"
)
_COMPLETION = (
    "id::text AS id, curriculum_version_id::text AS curriculum_version_id, requirement_code, "
    "requirement_type, status, completed_on, evidence_origin, note, updated_at, row_version"
)


def _rows(db: Session, sql: str, params: dict[str, Any]) -> list[dict[str, Any]]:
    return [dict(r) for r in db.execute(text(sql), params).mappings().all()]


def _row(db: Session, sql: str, params: dict[str, Any]) -> dict[str, Any] | None:
    r = db.execute(text(sql), params).mappings().first()
    return dict(r) if r else None


def pinned_curriculum_version_id(db: Session, student_id: str) -> str | None:
    """Read of M2's pin. M3 may not import M2 (importlinter m3-boundary), so the pinned id is
    read by SQL here. Recorded as an integration note for the architect."""
    row = _row(
        db,
        "SELECT curriculum_version_id::text AS v FROM student_profile WHERE student_id = :sid",
        {"sid": student_id},
    )
    return row["v"] if row else None


def list_records(db: Session, student_id: str, period_id: str | None) -> list[dict[str, Any]]:
    sql = f"SELECT {_RECORD} FROM course_record r WHERE r.student_id = :sid"
    params: dict[str, Any] = {"sid": student_id}
    if period_id:
        sql += (
            " AND EXISTS (SELECT 1 FROM course_attempt a WHERE a.course_record_id = r.id "
            "AND a.academic_period_id = CAST(:pid AS uuid))"
        )
        params["pid"] = period_id
    return _rows(db, sql + " ORDER BY r.course_code", params)


def get_record(db: Session, student_id: str, record_id: str) -> dict[str, Any] | None:
    return _row(
        db,
        f"SELECT {_RECORD} FROM course_record r WHERE r.id = :id AND r.student_id = :sid",
        {"id": record_id, "sid": student_id},
    )


def record_code_exists(db: Session, student_id: str, course_code: str) -> bool:
    return (
        _row(
            db,
            "SELECT 1 AS x FROM course_record WHERE student_id = :sid AND course_code = :c",
            {"sid": student_id, "c": course_code},
        )
        is not None
    )


def insert_record(db: Session, student_id: str, v: dict[str, Any]) -> str:
    return str(
        db.execute(
            text(
                "INSERT INTO course_record (student_id, course_code, course_title, entry_source) "
                "VALUES (:sid, :course_code, :course_title, :entry_source) RETURNING id::text"
            ),
            {**v, "sid": student_id},
        ).scalar_one()
    )


def update_record_title(db: Session, record_id: str, expected: int, title: str) -> None:
    db.execute(
        text("UPDATE course_record SET course_title = :t WHERE id = :id AND row_version = :v"),
        {"t": title, "id": record_id, "v": expected},
    )


def delete_record(db: Session, record_id: str) -> None:
    db.execute(text("DELETE FROM course_record WHERE id = :id"), {"id": record_id})


def attempts_for_records(db: Session, record_ids: list[str]) -> list[dict[str, Any]]:
    if not record_ids:
        return []
    return _rows(
        db,
        f"SELECT {_ATTEMPT} FROM course_attempt a "
        "JOIN academic_period p ON p.id = a.academic_period_id "
        "WHERE a.course_record_id = ANY(CAST(:ids AS uuid[])) "
        "ORDER BY p.start_year, p.term_order, a.attempt_no",
        {"ids": record_ids},
    )


def all_attempts(db: Session, student_id: str) -> list[dict[str, Any]]:
    return _rows(
        db,
        f"SELECT {_ATTEMPT}, r.course_code, r.course_title, p.start_year, p.term_order "
        "FROM course_attempt a JOIN course_record r ON r.id = a.course_record_id "
        "JOIN academic_period p ON p.id = a.academic_period_id "
        "WHERE a.student_id = :sid ORDER BY r.course_code, p.start_year, p.term_order",
        {"sid": student_id},
    )


def get_attempt(db: Session, student_id: str, attempt_id: str) -> dict[str, Any] | None:
    return _row(
        db,
        f"SELECT {_ATTEMPT} FROM course_attempt a WHERE a.id = :id AND a.student_id = :sid",
        {"id": attempt_id, "sid": student_id},
    )


def period_used(
    db: Session, record_id: str, period_id: str, exclude_attempt: str | None = None
) -> bool:
    sql = (
        "SELECT 1 AS x FROM course_attempt WHERE course_record_id = :r "
        "AND academic_period_id = CAST(:p AS uuid)"
    )
    params: dict[str, Any] = {"r": record_id, "p": period_id}
    if exclude_attempt:
        sql += " AND id <> CAST(:a AS uuid)"
        params["a"] = exclude_attempt
    return _row(db, sql, params) is not None


def next_attempt_no(db: Session, record_id: str) -> int:
    return int(
        db.execute(
            text(
                "SELECT COALESCE(max(attempt_no), 0) + 1 FROM course_attempt "
                "WHERE course_record_id = :r"
            ),
            {"r": record_id},
        ).scalar_one()
    )


def insert_attempt(db: Session, student_id: str, record_id: str, v: dict[str, Any]) -> str:
    return str(
        db.execute(
            text(
                "INSERT INTO course_attempt (student_id, course_record_id, academic_period_id, "
                "attempt_no, ects, grade_state, letter_grade) VALUES (:sid, :rid, "
                "CAST(:academic_period_id AS uuid), :attempt_no, :ects, :grade_state, "
                ":letter_grade) RETURNING id::text"
            ),
            {**v, "sid": student_id, "rid": record_id},
        ).scalar_one()
    )


def update_attempt(db: Session, attempt_id: str, expected: int, v: dict[str, Any]) -> None:
    db.execute(
        text(
            "UPDATE course_attempt SET academic_period_id = CAST(:academic_period_id AS uuid), "
            "ects = :ects, grade_state = :grade_state, letter_grade = :letter_grade "
            "WHERE id = :id AND row_version = :v"
        ),
        {**v, "id": attempt_id, "v": expected},
    )


def delete_attempt(db: Session, attempt_id: str) -> None:
    db.execute(text("DELETE FROM course_attempt WHERE id = :id"), {"id": attempt_id})


def period_exists(db: Session, period_id: str) -> bool:
    return (
        _row(db, "SELECT 1 AS x FROM academic_period WHERE id = CAST(:p AS uuid)", {"p": period_id})
        is not None
    )


def list_completions(db: Session, student_id: str) -> list[dict[str, Any]]:
    return _rows(
        db,
        f"SELECT {_COMPLETION} FROM completion_record WHERE student_id = :sid "
        "ORDER BY requirement_code, created_at",
        {"sid": student_id},
    )


def get_completion(db: Session, student_id: str, completion_id: str) -> dict[str, Any] | None:
    return _row(
        db,
        f"SELECT {_COMPLETION} FROM completion_record WHERE id = :id AND student_id = :sid",
        {"id": completion_id, "sid": student_id},
    )


def completion_exists(
    db: Session, student_id: str, version_id: str, code: str, exclude: str | None = None
) -> bool:
    sql = (
        "SELECT 1 AS x FROM completion_record WHERE student_id = :sid "
        "AND curriculum_version_id = CAST(:v AS uuid) AND requirement_code = :c"
    )
    params: dict[str, Any] = {"sid": student_id, "v": version_id, "c": code}
    if exclude:
        sql += " AND id <> CAST(:x AS uuid)"
        params["x"] = exclude
    return _row(db, sql, params) is not None


def insert_completion(db: Session, student_id: str, version_id: str, v: dict[str, Any]) -> str:
    return str(
        db.execute(
            text(
                "INSERT INTO completion_record (student_id, curriculum_version_id, "
                "requirement_code, requirement_type, status, completed_on, note) VALUES (:sid, "
                "CAST(:cv AS uuid), :requirement_code, :requirement_type, :status, "
                ":completed_on, :note) RETURNING id::text"
            ),
            {**v, "sid": student_id, "cv": version_id},
        ).scalar_one()
    )


def update_completion(db: Session, completion_id: str, expected: int, v: dict[str, Any]) -> None:
    db.execute(
        text(
            "UPDATE completion_record SET requirement_code = :requirement_code, "
            "requirement_type = :requirement_type, status = :status, "
            "completed_on = :completed_on, note = :note WHERE id = :id AND row_version = :v"
        ),
        {**v, "id": completion_id, "v": expected},
    )


def delete_completion(db: Session, completion_id: str) -> None:
    db.execute(text("DELETE FROM completion_record WHERE id = :id"), {"id": completion_id})
