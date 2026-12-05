"""M12 service: record security events in the caller's transaction or in their own."""

from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from app.core.db import autonomous_session
from app.modules.audit.domain import RETENTION_DAYS, check_event
from app.modules.audit.repository import delete_older_than, insert_event

logger = logging.getLogger("app.audit")


def record_event(
    db: Session,
    event_type: str,
    outcome: str,
    *,
    actor_user_id: str | None = None,
    target_type: str | None = None,
    target_id: str | None = None,
    detail_code: str | None = None,
) -> None:
    """Write in the caller's transaction (it commits or rolls back with the change it records)."""
    check_event(event_type, outcome, target_type, detail_code)
    insert_event(
        db,
        event_type=event_type,
        outcome=outcome,
        actor_user_id=actor_user_id,
        target_type=target_type,
        target_id=target_id,
        detail_code=detail_code,
    )


def record_event_autonomous(
    event_type: str,
    outcome: str,
    *,
    actor_user_id: str | None = None,
    target_type: str | None = None,
    target_id: str | None = None,
    detail_code: str | None = None,
) -> None:
    """Write in a separate transaction, for events about requests that are being rejected."""
    try:
        with autonomous_session() as db:
            record_event(
                db,
                event_type,
                outcome,
                actor_user_id=actor_user_id,
                target_type=target_type,
                target_id=target_id,
                detail_code=detail_code,
            )
    except Exception as exc:  # noqa: BLE001 - a lost audit row must not turn a 401/403 into a 500
        logger.error(
            "security_event write failed event_type=%s error_type=%s",
            event_type,
            type(exc).__name__,
        )


def purge_old_events(db: Session, days: int = RETENTION_DAYS) -> int:
    return delete_older_than(db, days)
