"""M12 persistence: append-only `security_event` rows (schema.sql M12)."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.orm import Session


def insert_event(
    db: Session,
    *,
    event_type: str,
    outcome: str,
    actor_user_id: str | None,
    target_type: str | None,
    target_id: str | None,
    detail_code: str | None,
) -> None:
    db.execute(
        text(
            "INSERT INTO security_event "
            "(event_type, outcome, actor_user_id, target_type, target_id, detail_code) "
            "VALUES (:event_type, :outcome, :actor, :target_type, :target_id, :detail_code)"
        ),
        {
            "event_type": event_type,
            "outcome": outcome,
            "actor": actor_user_id,
            "target_type": target_type,
            "target_id": target_id,
            "detail_code": detail_code,
        },
    )


def delete_older_than(db: Session, days: int) -> int:
    result = db.execute(
        text("DELETE FROM security_event WHERE occurred_at < now() - make_interval(days => :d)"),
        {"d": days},
    )
    return int(result.rowcount or 0)
