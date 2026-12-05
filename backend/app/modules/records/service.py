"""M3 Academic Records service (Blueprint 4, BDE-03/04/14, PA-02, PA-04).

A course record holds all attempts of one course; its ETag covers the embedded attempts
(child changes bump the record's row_version). A new attempt is created with the record's
ETag; an attempt is changed or deleted with its own ETag.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.core.concurrency import lock_for_write
from app.core.db_errors import unique_or_conflict
from app.core.http_contract import conflict, not_found, problem
from app.core.student_lock import acquire_student_lock
from app.modules.profile import public as profile_public
from app.modules.records import repository as repo
from app.modules.records.domain import (
    COURSE_REQUIREMENT_TYPES,
    completion_consistent,
    grade_consistent,
)
from app.modules.reference.public import (
    curriculum_course_codes,
    find_requirement,
    get_curriculum,
)


def _required_text(value: str, field: str) -> str:
    text = value.strip()
    if not text:
        raise _invalid(field, "blank", "This field cannot be blank.")
    return text


def _invalid(field: str, code: str, message: str) -> Exception:
    return problem(
        422,
        "VALIDATION_FAILED",
        message,
        errors=[{"field": field, "code": code, "message": message}],
    )


def _attempt_view(a: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": a["id"],
        "course_record_id": a["course_record_id"],
        "academic_period_id": a["academic_period_id"],
        "attempt_no": a["attempt_no"],
        "ects": float(a["ects"]),
        "grade_state": a["grade_state"],
        "letter_grade": a["letter_grade"],
        "data_origin": a["data_origin"],
        "updated_at": a["updated_at"],
        "row_version": a["row_version"],
    }


def _record_views(db: Session, student_id: str, rows: list[dict[str, Any]]) -> list[dict]:
    pinned = profile_public.get_pinned_curriculum_version_id(db, student_id)
    catalogue = curriculum_course_codes(db, pinned) if pinned else set()
    attempts = repo.attempts_for_records(db, [r["id"] for r in rows])
    by_record: dict[str, list[dict[str, Any]]] = {}
    for a in attempts:
        by_record.setdefault(a["course_record_id"], []).append(_attempt_view(a))
    return [
        {
            "id": r["id"],
            "course_code": r["course_code"],
            "course_title": r["course_title"],
            "entry_source": r["entry_source"],
            "matches_curriculum": r["course_code"] in catalogue,
            "attempts": by_record.get(r["id"], []),
            "updated_at": r["updated_at"],
            "row_version": r["row_version"],
        }
        for r in rows
    ]


def list_records(db: Session, student_id: str, period_id: str | None) -> list[dict[str, Any]]:
    return _record_views(db, student_id, repo.list_records(db, student_id, period_id))


def get_record(db: Session, student_id: str, record_id: str) -> dict[str, Any]:
    row = repo.get_record(db, student_id, record_id)
    if row is None:
        raise not_found()
    return _record_views(db, student_id, [row])[0]


def _attempt_values(db: Session, body: dict[str, Any], field: str) -> dict[str, Any]:
    if not grade_consistent(body["grade_state"], body.get("letter_grade")):
        raise _invalid(
            f"{field}.letter_grade",
            "grade_state_mismatch",
            "A graded attempt needs a letter grade; a pending attempt has none.",
        )
    if not repo.period_exists(db, str(body["academic_period_id"])):
        raise _invalid(f"{field}.academic_period_id", "not_found", "Unknown academic period.")
    return {
        "academic_period_id": str(body["academic_period_id"]),
        "ects": body["ects"],
        "grade_state": body["grade_state"],
        "letter_grade": body.get("letter_grade"),
    }


def create_record(db: Session, student_id: str, body: dict[str, Any]) -> dict[str, Any]:
    with acquire_student_lock(db, student_id):
        if body["entry_source"] == "catalogue":
            pinned = profile_public.get_pinned_curriculum_version_id(db, student_id)
            if not pinned or body["course_code"] not in curriculum_course_codes(db, pinned):
                raise _invalid(
                    "body.course_code",
                    "not_in_catalogue",
                    "The course is not in your curriculum; enter it manually.",
                )
        duplicate = "You already have a record for this course; add an attempt to it."
        if repo.record_code_exists(db, student_id, body["course_code"]):
            raise conflict(duplicate)
        first = body.get("first_attempt")
        attempt = _attempt_values(db, first, "body.first_attempt") if first else None
        values = {
            "course_code": body["course_code"],
            "course_title": _required_text(body["course_title"], "body.course_title"),
            "entry_source": body["entry_source"],
        }
        record_id = unique_or_conflict(
            db, lambda: repo.insert_record(db, student_id, values), duplicate
        )
        if attempt is not None:
            repo.insert_attempt(db, student_id, record_id, {**attempt, "attempt_no": 1})
    return get_record(db, student_id, record_id)


def update_record(
    db: Session, student_id: str, record_id: str, expected: int, body: dict[str, Any]
) -> dict[str, Any]:
    with acquire_student_lock(db, student_id):
        lock_for_write(
            db,
            "course_record",
            record_id,
            expected,
            owner_column="student_id",
            owner_id=student_id,
        )
        if body.get("course_title") is not None:
            title = _required_text(body["course_title"], "body.course_title")
            repo.update_record_title(db, record_id, expected, title)
    return get_record(db, student_id, record_id)


def delete_record(db: Session, student_id: str, record_id: str, expected: int) -> None:
    with acquire_student_lock(db, student_id):
        lock_for_write(
            db,
            "course_record",
            record_id,
            expected,
            owner_column="student_id",
            owner_id=student_id,
        )
        repo.delete_record(db, record_id)


def create_attempt(
    db: Session, student_id: str, record_id: str, expected: int, body: dict[str, Any]
) -> dict[str, Any]:
    with acquire_student_lock(db, student_id):
        lock_for_write(
            db,
            "course_record",
            record_id,
            expected,
            owner_column="student_id",
            owner_id=student_id,
        )
        values = _attempt_values(db, body, "body")
        if repo.period_used(db, record_id, values["academic_period_id"]):
            raise conflict("This course already has an attempt in that academic period.")
        attempt_no = repo.next_attempt_no(db, record_id)
        if attempt_no > 10:
            raise conflict("A course can have at most 10 attempts.")
        attempt_id = repo.insert_attempt(
            db, student_id, record_id, {**values, "attempt_no": attempt_no}
        )
    created = repo.get_attempt(db, student_id, attempt_id)
    assert created is not None
    return _attempt_view(created)


def update_attempt(
    db: Session, student_id: str, attempt_id: str, expected: int, body: dict[str, Any]
) -> dict[str, Any]:
    with acquire_student_lock(db, student_id):
        row = lock_for_write(
            db,
            "course_attempt",
            attempt_id,
            expected,
            owner_column="student_id",
            owner_id=student_id,
        )
        values = _attempt_values(db, body, "body")
        if repo.period_used(
            db, str(row["course_record_id"]), values["academic_period_id"], attempt_id
        ):
            raise conflict("This course already has an attempt in that academic period.")
        repo.update_attempt(db, attempt_id, expected, values)
    updated = repo.get_attempt(db, student_id, attempt_id)
    assert updated is not None
    return _attempt_view(updated)


def delete_attempt(db: Session, student_id: str, attempt_id: str, expected: int) -> None:
    with acquire_student_lock(db, student_id):
        lock_for_write(
            db,
            "course_attempt",
            attempt_id,
            expected,
            owner_column="student_id",
            owner_id=student_id,
        )
        repo.delete_attempt(db, attempt_id)


# --- completion records (PA-04) ------------------------------------------------------------


def _completion_view(row: dict[str, Any], pinned: str | None) -> dict[str, Any]:
    return {**row, "applies_to_pinned_curriculum": row["curriculum_version_id"] == pinned}


def list_completions(db: Session, student_id: str) -> list[dict[str, Any]]:
    pinned = profile_public.get_pinned_curriculum_version_id(db, student_id)
    return [_completion_view(r, pinned) for r in repo.list_completions(db, student_id)]


def _completion_values(db: Session, version_id: str, body: dict[str, Any]) -> dict[str, Any]:
    requirement = find_requirement(db, version_id, body["requirement_code"])
    if requirement is None or requirement["requirement_type"] in COURSE_REQUIREMENT_TYPES:
        raise _invalid(
            "body.requirement_code",
            "unknown_requirement",
            "The curriculum has no internship, capstone, practical or other requirement with "
            "this code. Course requirements are completed by course attempts.",
        )
    if requirement["requirement_type"] != body["requirement_type"]:
        raise _invalid(
            "body.requirement_type",
            "type_mismatch",
            f"This requirement is of type {requirement['requirement_type']}.",
        )
    if not completion_consistent(body["status"], body.get("completed_on")):
        raise _invalid("body.completed_on", "required", "A completed requirement needs a date.")
    return {
        "requirement_code": body["requirement_code"],
        "requirement_type": body["requirement_type"],
        "status": body["status"],
        "completed_on": body.get("completed_on"),
        "note": body.get("note"),
    }


def create_completion(db: Session, student_id: str, body: dict[str, Any]) -> dict[str, Any]:
    with acquire_student_lock(db, student_id):
        pinned = profile_public.get_pinned_curriculum_version_id(db, student_id)
        if not pinned or get_curriculum(db, pinned) is None:
            raise _invalid(
                "body.requirement_code",
                "no_curriculum",
                "Choose your curriculum in the profile before declaring requirements.",
            )
        values = _completion_values(db, pinned, body)
        if repo.completion_exists(db, student_id, pinned, values["requirement_code"]):
            raise conflict("This requirement is already declared for your curriculum.")
        completion_id = repo.insert_completion(db, student_id, pinned, values)
        row = repo.get_completion(db, student_id, completion_id)
    assert row is not None
    return _completion_view(row, pinned)


def update_completion(
    db: Session, student_id: str, completion_id: str, expected: int, body: dict[str, Any]
) -> dict[str, Any]:
    with acquire_student_lock(db, student_id):
        row = lock_for_write(
            db,
            "completion_record",
            completion_id,
            expected,
            owner_column="student_id",
            owner_id=student_id,
        )
        version_id = str(row["curriculum_version_id"])
        values = _completion_values(db, version_id, body)
        if repo.completion_exists(
            db, student_id, version_id, values["requirement_code"], exclude=completion_id
        ):
            raise conflict("This requirement is already declared for that curriculum.")
        repo.update_completion(db, completion_id, expected, values)
        updated = repo.get_completion(db, student_id, completion_id)
        pinned = profile_public.get_pinned_curriculum_version_id(db, student_id)
    assert updated is not None
    return _completion_view(updated, pinned)


def delete_completion(db: Session, student_id: str, completion_id: str, expected: int) -> None:
    with acquire_student_lock(db, student_id):
        lock_for_write(
            db,
            "completion_record",
            completion_id,
            expected,
            owner_column="student_id",
            owner_id=student_id,
        )
        repo.delete_completion(db, completion_id)


# --- reads for other modules (M3.public) ----------------------------------------------------


def attempts_for_calculation(db: Session, student_id: str) -> list[dict[str, Any]]:
    return repo.all_attempts(db, student_id)


def owned_record(db: Session, student_id: str, record_id: str) -> dict[str, Any] | None:
    return repo.get_record(db, student_id, record_id)
