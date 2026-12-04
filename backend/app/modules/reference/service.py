"""M5 Academic Reference service (Blueprint 10, ADR-009, FR-15).

Lifecycle draft -> verified -> published -> archived. Content is editable only in draft
(also enforced by the `forbid_non_draft_content_change` trigger). Publishing archives the
previously published version of the same key in the same transaction. Every lifecycle change
writes `reference_version_changed` in the same transaction.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.concurrency import lock_for_write
from app.core.db_errors import is_foreign_key, is_unique, unique_or_conflict
from app.core.http_contract import conflict, not_found, problem
from app.modules.audit.public import record_event
from app.modules.reference import repository as repo
from app.modules.reference.domain import (
    TRANSITIONS,
    allowed_actions,
    transition_allowed,
    validate_content,
)


def _audit(db: Session, actor: str, version_id: str, detail: str) -> None:
    record_event(
        db,
        "reference_version_changed",
        "success",
        actor_user_id=actor,
        target_type="reference_version",
        target_id=version_id,
        detail_code=detail,
    )


# --- academic periods ----------------------------------------------------------------------


def _period_values(body: dict[str, Any]) -> dict[str, Any]:
    start, end = body.get("start_date"), body.get("end_date")
    year = body["academic_year"]
    if int(year[5:9]) != int(year[0:4]) + 1:
        raise problem(
            422,
            "VALIDATION_FAILED",
            "The academic year must span two consecutive years, such as 2025-2026.",
            errors=[
                {
                    "field": "body.academic_year",
                    "code": "consecutive_years",
                    "message": "Use consecutive years.",
                }
            ],
        )
    if start is not None and end is not None and start >= end:
        raise problem(
            422,
            "VALIDATION_FAILED",
            "start_date must be before end_date.",
            errors=[
                {
                    "field": "body.end_date",
                    "code": "after_start",
                    "message": "end_date must be after start_date.",
                }
            ],
        )
    return {
        "academic_year": year,
        "term": body["term"],
        "start_date": start,
        "end_date": end,
        "dates_are_synthetic": body.get("dates_are_synthetic") is not False,
    }


_PERIOD_FIELDS = (
    "id",
    "academic_year",
    "term",
    "start_date",
    "end_date",
    "dates_are_synthetic",
    "row_version",
)


def period_view(row: dict[str, Any]) -> dict[str, Any]:
    return {k: row[k] for k in _PERIOD_FIELDS}


def list_periods(db: Session) -> list[dict[str, Any]]:
    return [period_view(r) for r in repo.list_periods(db)]


def create_period(db: Session, body: dict[str, Any]) -> dict[str, Any]:
    values = _period_values(body)
    if repo.find_period(db, values["academic_year"], values["term"]) is not None:
        raise conflict("This academic period already exists.")
    period_id = unique_or_conflict(
        db, lambda: repo.insert_period(db, values), "This academic period already exists."
    )
    return period_view(repo.get_period(db, period_id) or {})


def update_period(db: Session, period_id: str, expected: int, body: dict[str, Any]) -> dict:
    values = _period_values(body)
    lock_for_write(db, "academic_period", period_id, expected)
    other = repo.find_period(db, values["academic_year"], values["term"])
    if other is not None and other["id"] != period_id:
        raise conflict("Another academic period has this year and term.")
    unique_or_conflict(
        db,
        lambda: repo.update_period(db, period_id, expected, values),
        "Another academic period has this year and term.",
    )
    return period_view(repo.get_period(db, period_id) or {})


def current_period(db: Session, today: date) -> dict[str, Any] | None:
    return repo.current_period(db, today)


def get_period(db: Session, period_id: str) -> dict[str, Any] | None:
    return repo.get_period(db, period_id)


# --- reference versions --------------------------------------------------------------------


def version_view(db: Session, row: dict[str, Any]) -> dict[str, Any]:
    content = repo.read_content(db, row["id"], row["kind"])
    report = validate_content(row["kind"], content)
    view = {k: row[k] for k in row}
    view["content_summary"] = report.summary()
    view["allowed_actions"] = allowed_actions(row["status"])
    return view


def list_versions(db: Session, kind: str | None, status: str | None) -> list[dict[str, Any]]:
    return [version_view(db, r) for r in repo.list_versions(db, kind, status)]


def get_version(db: Session, version_id: str) -> dict[str, Any]:
    row = repo.get_version(db, version_id)
    if row is None:
        raise not_found()
    return version_view(db, row)


def _metadata(m: dict[str, Any]) -> dict[str, Any]:
    if (
        m.get("effective_from")
        and m.get("effective_to")
        and m["effective_from"] > m["effective_to"]
    ):
        raise problem(
            422,
            "VALIDATION_FAILED",
            "effective_from must not be after effective_to.",
            errors=[
                {
                    "field": "body.effective_to",
                    "code": "before_start",
                    "message": "effective_to is before effective_from.",
                }
            ],
        )
    return {
        "kind": m["kind"],
        "reference_key": m["reference_key"],
        "version_label": m["version_label"],
        "is_synthetic": bool(m.get("is_synthetic") or False),
        "effective_from": m.get("effective_from"),
        "effective_to": m.get("effective_to"),
        "source_url": m.get("source_url"),
        "source_citation": m.get("source_citation"),
    }


def create_version(
    db: Session, actor: str, metadata: dict[str, Any], content: dict[str, Any] | None = None
) -> dict[str, Any]:
    values = _metadata(metadata)
    if repo.version_exists(db, values["kind"], values["reference_key"], values["version_label"]):
        raise conflict("A version with this kind, key and label already exists.")
    copy_from = metadata.get("copy_from_version_id")
    if content is None and copy_from:
        source = repo.get_version(db, str(copy_from))
        if source is None:
            raise problem(
                422,
                "VALIDATION_FAILED",
                "copy_from_version_id does not exist.",
                errors=[
                    {
                        "field": "body.copy_from_version_id",
                        "code": "not_found",
                        "message": "No such version.",
                    }
                ],
            )
        if source["kind"] != values["kind"]:
            raise problem(
                422,
                "VALIDATION_FAILED",
                "The copied version must be of the same kind.",
                errors=[
                    {
                        "field": "body.copy_from_version_id",
                        "code": "kind_mismatch",
                        "message": "Different kind.",
                    }
                ],
            )
        content = repo.read_content(db, source["id"], source["kind"])
    if content is not None:
        _reject_invalid(values["kind"], content)
    version_id = unique_or_conflict(
        db,
        lambda: repo.insert_version(db, values, actor),
        "A version with this kind, key and label already exists.",
    )
    if content is not None:
        repo.insert_content(db, version_id, content)
    _audit(db, actor, version_id, "created" if not copy_from else "copied")
    return get_version(db, version_id)


def _reject_invalid(kind: str, content: dict[str, Any]) -> Any:
    report = validate_content(kind, content)
    if report.errors:
        raise problem(
            422, "VALIDATION_FAILED", "The content failed validation.", errors=report.errors
        )
    return report


def _require_draft(row: dict[str, Any]) -> None:
    if row["status"] != "draft":
        raise problem(
            409,
            "REFERENCE_VERSION_NOT_EDITABLE",
            f"The version is {row['status']}; only drafts can be changed.",
        )


def update_metadata(
    db: Session, actor: str, version_id: str, expected: int, body: dict[str, Any]
) -> dict[str, Any]:
    row = lock_for_write(db, "reference_version", version_id, expected)
    _require_draft(row)
    merged = {
        "kind": row["kind"],
        "reference_key": row["reference_key"],
        "version_label": row["version_label"],
        "is_synthetic": row["is_synthetic"],
        "effective_from": row["effective_from"],
        "effective_to": row["effective_to"],
        "source_url": row["source_url"],
        "source_citation": row["source_citation"],
    }
    merged.update(body)
    values = _metadata(merged)
    if values["version_label"] != row["version_label"] and repo.version_exists(
        db, row["kind"], row["reference_key"], values["version_label"]
    ):
        raise conflict("A version with this label already exists for the key.")
    unique_or_conflict(
        db,
        lambda: repo.update_metadata(db, version_id, expected, values),
        "A version with this label already exists for the key.",
    )
    _audit(db, actor, version_id, "metadata_updated")
    return get_version(db, version_id)


def delete_version(db: Session, actor: str, version_id: str, expected: int) -> None:
    row = lock_for_write(db, "reference_version", version_id, expected)
    if row["status"] != "draft":
        raise problem(409, "STATE_TRANSITION_INVALID", "Only a draft version can be deleted.")
    try:
        with db.begin_nested():
            repo.delete_version(db, version_id)
    except IntegrityError as exc:
        if not is_foreign_key(exc):
            raise
        raise conflict("The version is referenced by other data and cannot be deleted.") from exc
    _audit(db, actor, version_id, "deleted")


def get_content(db: Session, version_id: str) -> tuple[dict[str, Any], int]:
    row = repo.get_version(db, version_id)
    if row is None:
        raise not_found()
    content = repo.read_content(db, version_id, row["kind"])
    if content is None:
        raise not_found("This version has no content yet.")
    return content, row["row_version"]


def replace_content(
    db: Session, actor: str, version_id: str, expected: int, content: dict[str, Any]
) -> tuple[dict[str, Any], int]:
    row = lock_for_write(db, "reference_version", version_id, expected)
    _require_draft(row)
    if content["kind"] != row["kind"]:
        raise problem(
            422,
            "VALIDATION_FAILED",
            f"This version holds {row['kind']} content.",
            errors=[{"field": "body.kind", "code": "kind_mismatch", "message": "Wrong kind."}],
        )
    report = _reject_invalid(row["kind"], content)
    repo.delete_content(db, version_id)
    repo.insert_content(db, version_id, content)
    repo.bump_version(db, version_id)  # also covers a replacement with identical rows
    _audit(db, actor, version_id, "content_replaced")
    return report.as_dict(), repo.current_row_version(db, version_id)


def validate_version(db: Session, version_id: str) -> dict[str, Any]:
    row = repo.get_version(db, version_id)
    if row is None:
        raise not_found()
    return validate_content(row["kind"], repo.read_content(db, version_id, row["kind"])).as_dict()


def transition(
    db: Session,
    actor: str,
    version_id: str,
    expected: int,
    action: str,
    verify: dict[str, Any] | None = None,
) -> dict[str, Any]:
    row = lock_for_write(db, "reference_version", version_id, expected)
    if not transition_allowed(action, row["status"]):
        required = TRANSITIONS[action][0]
        raise problem(
            409,
            "STATE_TRANSITION_INVALID",
            f"Cannot {action.replace('_', ' ')} a {row['status']} version (needs {required}).",
        )
    if action == "verify":
        report = validate_content(row["kind"], repo.read_content(db, version_id, row["kind"]))
        if report.errors:
            raise problem(
                409,
                "STATE_TRANSITION_INVALID",
                "Fix the content validation errors before verifying.",
                errors=report.errors,
            )
        repo.set_verified(db, version_id, actor, verify or {})
    elif action == "return_to_draft":
        repo.set_draft(db, version_id)
    elif action == "publish":
        previous = repo.lock_published_of_key(db, row["kind"], row["reference_key"])
        if previous is not None:
            repo.set_archived(db, previous["id"])
            _audit(db, actor, previous["id"], "archived_by_publish")
        try:
            with db.begin_nested():
                repo.set_published(db, version_id, actor, previous["id"] if previous else None)
        except IntegrityError as exc:  # concurrent publish of the same key (CT-05)
            if not is_unique(exc):
                raise
            raise conflict("Another version of this key was published at the same time.") from exc
    else:
        repo.set_archived(db, version_id)
    _audit(db, actor, version_id, action)
    return get_version(db, version_id)


# --- consumer reads ----------------------------------------------------------------------


def stamp(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "reference_version_id": row["id"],
        "kind": row["kind"],
        "reference_key": row["reference_key"],
        "version_label": row["version_label"],
        "status": row["status"],
        "is_synthetic": row["is_synthetic"],
    }


def curriculum_summary_view(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "reference": stamp(row),
        "program_code": row["program_code"],
        "program_name": row["program_name"],
        "language": row["language"],
        "cohort_label": row["cohort_label"],
        "required_total_ects": float(row["required_total_ects"]),
        "min_graduation_gpa": float(row["min_graduation_gpa"]),
    }


def published_curricula(db: Session) -> list[dict[str, Any]]:
    return [curriculum_summary_view(r) for r in repo.published_curricula(db)]


def curriculum_courses(db: Session, version_id: str, q: str | None) -> list[dict[str, Any]]:
    summary = repo.curriculum_summary(db, version_id)
    if summary is None or summary["status"] not in ("published", "archived"):
        raise not_found("No published curriculum version with this id.")
    rows = repo.curriculum_courses(db, version_id, q)
    for r in rows:
        r["ects"] = float(r["ects"])
        r["elective_group_codes"] = list(r["elective_group_codes"])
    return rows


def current_grading_scheme(db: Session) -> dict[str, Any] | None:
    version_id = repo.published_grading_scheme_id(db)
    if version_id is None:
        return None
    row = repo.get_version(db, version_id)
    content = repo.read_content(db, version_id, "grading_scheme")
    if row is None or content is None:
        return None
    return {"reference": stamp(row), "policy": content["policy"], "grades": content["grades"]}
