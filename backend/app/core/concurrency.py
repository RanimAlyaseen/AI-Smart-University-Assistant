"""Compare step for optimistic concurrency (Blueprint 6.4, PA-02, CT-01).

`lock_for_write` locks the row (FOR UPDATE) inside the request transaction and compares its
row_version with the If-Match value: absent or not owned -> 404, different -> 412 with the
current ETag. The caller then updates `WHERE id = :id AND row_version = :expected`; the
`touch_versioned_row` trigger increments row_version. Two requests with the same If-Match
therefore cannot both succeed.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.etag import precondition_failed
from app.core.http_contract import not_found

_ALLOWED_TABLES = frozenset(
    {
        "academic_period",
        "reference_version",
        "student_profile",
        "course_record",
        "course_attempt",
        "completion_record",
        "timetable_slot",
        "study_plan",
    }
)


def lock_for_write(
    db: Session,
    table: str,
    row_id: str,
    expected_version: int,
    *,
    owner_column: str | None = None,
    owner_id: str | None = None,
    id_column: str = "id",
) -> dict[str, Any]:
    """Return the locked row as a mapping, or raise 404 / 412."""
    if table not in _ALLOWED_TABLES:
        raise ValueError(f"table {table} is not versioned")
    sql = f"SELECT * FROM {table} WHERE {id_column} = CAST(:id AS uuid)"
    params: dict[str, Any] = {"id": row_id}
    if owner_column is not None:
        sql += f" AND {owner_column} = CAST(:owner AS uuid)"
        params["owner"] = owner_id
    row = db.execute(text(sql + " FOR UPDATE"), params).mappings().first()
    if row is None:
        raise not_found()
    if int(row["row_version"]) != expected_version:
        raise precondition_failed(int(row["row_version"]))
    return dict(row)
