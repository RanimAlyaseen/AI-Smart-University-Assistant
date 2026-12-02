from __future__ import annotations

from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.http_contract import ProblemDetailError
from app.core.orm_base import Base
from app.modules.profile.schemas import StudentProfileUpdateIn
from app.modules.profile.service import get_or_create_profile, update_profile
from app.modules.records.schemas import AttemptCreateIn, CourseRecordCreateIn
from app.modules.records.service import (
    add_attempt_to_record,
    create_course_record,
    get_owned_course_record,
)
from app.modules.reference.models import AcademicPeriod
from app.modules.reference.schemas import ReferenceVersionCreateIn
from app.modules.reference.service import create_draft_version, transition_version_status


def test_profile_and_records_ownership_and_versioning():
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, future=True)

    with SessionLocal() as db:
        period = AcademicPeriod(academic_year="2026-2027", term="fall")
        db.add(period)
        draft = create_draft_version(
            db,
            ReferenceVersionCreateIn(
                kind="curriculum",
                reference_key="SE-0911001",
                version_label="v1.0",
            ),
            actor_id="admin-1",
        )
        transition_version_status(db, draft.id, "verified", actor_id="admin-1")
        published = transition_version_status(db, draft.id, "published", actor_id="admin-1")
        db.commit()

        profile = get_or_create_profile(db, "student-1")
        assert profile.row_version == 1

        updated = update_profile(
            db,
            "student-1",
            StudentProfileUpdateIn(
                display_name="Ahmad",
                curriculum_version_id=published.id,
                weekly_study_hours_target=20,
            ),
            if_match_version=1,
        )
        assert updated.row_version == 2
        assert updated.curriculum_version_id == published.id

        with pytest.raises(ProblemDetailError) as exc_info:
            update_profile(
                db,
                "student-1",
                StudentProfileUpdateIn(display_name="Conflict"),
                if_match_version=1,
            )
        assert exc_info.value.status == 409

        created = create_course_record(
            db,
            "student-1",
            CourseRecordCreateIn(
                course_code="COMP301",
                course_title="Machine Learning",
                entry_source="catalogue",
                first_attempt=AttemptCreateIn(
                    academic_period_id=period.id,
                    attempt_no=1,
                    ects=Decimal("6.0"),
                    grade_state="graded",
                    letter_grade="AA",
                ),
            ),
        )
        assert created["row_version"] == 2

        with pytest.raises(ProblemDetailError) as own_err:
            get_owned_course_record(db, "student-2", str(created["id"]))
        assert own_err.value.status == 403

        period_2 = AcademicPeriod(academic_year="2026-2027", term="spring")
        db.add(period_2)
        db.flush()
        attempt_2 = add_attempt_to_record(
            db,
            "student-1",
            str(created["id"]),
            AttemptCreateIn(
                academic_period_id=period_2.id,
                attempt_no=2,
                ects=Decimal("6.0"),
                grade_state="pending",
            ),
            expected_record_version=2,
        )
        assert attempt_2.attempt_no == 2
