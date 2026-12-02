from __future__ import annotations

import hashlib
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import text
from sqlalchemy.orm import Session


def student_lock_key(student_id: str) -> int:
    """Derive a deterministic signed 64-bit integer key for pg_advisory_xact_lock."""
    digest = hashlib.blake2b(student_id.encode("utf-8"), digest_size=8).digest()
    value = int.from_bytes(digest, byteorder="big", signed=False)
    if value >= 2**63:
        value -= 2**64
    return value


@contextmanager
def acquire_student_lock(db: Session, student_id: str) -> Iterator[None]:
    """Acquire a transaction-scoped per-student lock when running on PostgreSQL."""
    bind = db.get_bind()
    dialect_name = bind.dialect.name if bind is not None else ""
    if dialect_name == "postgresql":
        db.execute(
            text("SELECT pg_advisory_xact_lock(:lock_key)"),
            {"lock_key": student_lock_key(student_id)},
        )
    yield
