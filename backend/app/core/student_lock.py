"""Per-student write serialisation (Blueprint 6.4, PA-05; PR #3, adapted to the blueprint key).

Every write transaction in M3, M4/W1 and M10 takes
`pg_advisory_xact_lock(hashtextextended('student:' || :student_id, 0))`. Requests of the same
student run one after another; other students are not affected (CT-04). The lock is released at
commit or rollback. Database constraints remain the final guarantee.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import text
from sqlalchemy.orm import Session


@contextmanager
def acquire_student_lock(db: Session, student_id: str) -> Iterator[None]:
    db.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended('student:' || :sid, 0))"),
        {"sid": str(student_id)},
    )
    yield


student_write_lock = acquire_student_lock
