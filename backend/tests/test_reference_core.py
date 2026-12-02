from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.orm_base import Base
from app.core.student_lock import student_lock_key
from app.modules.reference.models import AcademicPeriod
from app.modules.reference.schemas import ReferenceVersionCreateIn
from app.modules.reference.service import (
    create_draft_version,
    list_academic_periods,
    transition_version_status,
)


def test_reference_lifecycle_and_student_lock_key():
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, future=True)

    with SessionLocal() as db:
        db.add(AcademicPeriod(academic_year="2026-2027", term="fall"))
        db.commit()

        periods = list_academic_periods(db)
        assert len(periods) == 1
        assert periods[0].academic_year == "2026-2027"

        draft = create_draft_version(
            db,
            ReferenceVersionCreateIn(
                kind="curriculum",
                reference_key="SE-0911001",
                version_label="v1.0",
            ),
            actor_id="admin-1",
        )
        assert draft.status == "draft"

        verified = transition_version_status(db, draft.id, "verified", actor_id="admin-1")
        assert verified.status == "verified"

        published = transition_version_status(db, draft.id, "published", actor_id="admin-1")
        assert published.status == "published"

    assert student_lock_key("student-123") == student_lock_key("student-123")
