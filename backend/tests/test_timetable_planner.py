from __future__ import annotations

from datetime import date, time
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.http_contract import ProblemDetailError
from app.core.orm_base import Base
from app.modules.planner.schemas import StudyPlanCreateIn, StudySessionCreateIn
from app.modules.planner.service import add_study_session, create_study_plan, save_study_plan
from app.modules.records.schemas import AttemptCreateIn, CourseRecordCreateIn
from app.modules.records.service import create_course_record
from app.modules.reference.models import AcademicPeriod
from app.modules.timetable.schemas import TimetableSlotCreateIn
from app.modules.timetable.service import create_timetable_slot, get_student_timetable


def test_timetable_conflicts_and_planner_overlap_rules():
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, future=True)

    with SessionLocal() as db:
        period = AcademicPeriod(academic_year="2026-2027", term="fall")
        db.add(period)
        db.commit()

        rec_a = create_course_record(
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
                    grade_state="pending",
                ),
            ),
        )
        rec_b = create_course_record(
            db,
            "student-1",
            CourseRecordCreateIn(
                course_code="COMP302",
                course_title="Databases",
                entry_source="catalogue",
            ),
        )

        slot_1 = create_timetable_slot(
            db,
            "student-1",
            TimetableSlotCreateIn(
                course_record_id=str(rec_a["id"]),
                academic_period_id=period.id,
                day_of_week=2,
                start_time=time(10, 0),
                end_time=time(12, 0),
            ),
        )
        slot_2 = create_timetable_slot(
            db,
            "student-1",
            TimetableSlotCreateIn(
                course_record_id=str(rec_b["id"]),
                academic_period_id=period.id,
                day_of_week=2,
                start_time=time(11, 0),
                end_time=time(13, 0),
            ),
        )

        view = get_student_timetable(db, "student-1", academic_period_id=period.id)
        assert len(view.slots) == 2
        assert len(view.conflicts) == 1
        assert {view.conflicts[0].slot_a_id, view.conflicts[0].slot_b_id} == {slot_1.id, slot_2.id}

        plan = create_study_plan(
            db,
            "student-1",
            StudyPlanCreateIn(
                academic_period_id=period.id,
                title="Midterm Prep",
                start_date=date(2026, 12, 5),
                end_date=date(2026, 12, 12),
            ),
        )
        plan_id = str(plan["id"])

        add_study_session(
            db,
            "student-1",
            plan_id,
            StudySessionCreateIn(
                session_date=date(2026, 12, 6),
                start_time=time(14, 0),
                end_time=time(16, 0),
                activity="ML Review",
                course_record_id=str(rec_a["id"]),
            ),
        )
        with pytest.raises(ProblemDetailError) as overlap_err:
            add_study_session(
                db,
                "student-1",
                plan_id,
                StudySessionCreateIn(
                    session_date=date(2026, 12, 6),
                    start_time=time(15, 0),
                    end_time=time(17, 0),
                    activity="DB Review",
                ),
            )
        assert overlap_err.value.status == 409

        saved = save_study_plan(db, "student-1", plan_id)
        assert saved["status"] == "saved"


def test_timetable_adjacent_and_cross_day_slots_and_plan_date_overlap():
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, future=True)

    with SessionLocal() as db:
        period = AcademicPeriod(academic_year="2026-2027", term="fall")
        db.add(period)
        db.commit()

        rec_a = create_course_record(
            db,
            "student-1",
            CourseRecordCreateIn(
                course_code="COMP301",
                course_title="Machine Learning",
                entry_source="catalogue",
            ),
        )
        rec_b = create_course_record(
            db,
            "student-1",
            CourseRecordCreateIn(
                course_code="COMP302",
                course_title="Databases",
                entry_source="catalogue",
            ),
        )

        # Adjacent on day 2 (10:00-11:00 and 11:00-12:00) -> no conflict
        create_timetable_slot(
            db,
            "student-1",
            TimetableSlotCreateIn(
                course_record_id=str(rec_a["id"]),
                academic_period_id=period.id,
                day_of_week=2,
                start_time=time(10, 0),
                end_time=time(11, 0),
            ),
        )
        create_timetable_slot(
            db,
            "student-1",
            TimetableSlotCreateIn(
                course_record_id=str(rec_b["id"]),
                academic_period_id=period.id,
                day_of_week=2,
                start_time=time(11, 0),
                end_time=time(12, 0),
            ),
        )
        # Same hours on day 4 -> no conflict with day 2
        create_timetable_slot(
            db,
            "student-1",
            TimetableSlotCreateIn(
                course_record_id=str(rec_a["id"]),
                academic_period_id=period.id,
                day_of_week=4,
                start_time=time(10, 0),
                end_time=time(11, 0),
            ),
        )

        view = get_student_timetable(db, "student-1", academic_period_id=period.id)
        assert len(view.slots) == 3
        assert view.conflicts == []

        # Missing course record -> 404
        with pytest.raises(ProblemDetailError) as missing_err:
            create_timetable_slot(
                db,
                "student-1",
                TimetableSlotCreateIn(
                    course_record_id="non-existent-record",
                    academic_period_id=period.id,
                    day_of_week=1,
                    start_time=time(9, 0),
                    end_time=time(10, 0),
                ),
            )
        assert missing_err.value.status == 404

        # Adjacent study sessions on same date -> allowed
        plan_1 = create_study_plan(
            db,
            "student-1",
            StudyPlanCreateIn(
                academic_period_id=period.id,
                title="Finals Week 1",
                start_date=date(2026, 12, 14),
                end_date=date(2026, 12, 20),
            ),
        )
        plan_1_id = str(plan_1["id"])
        add_study_session(
            db,
            "student-1",
            plan_1_id,
            StudySessionCreateIn(
                session_date=date(2026, 12, 15),
                start_time=time(9, 0),
                end_time=time(10, 30),
                activity="Block 1",
            ),
        )
        add_study_session(
            db,
            "student-1",
            plan_1_id,
            StudySessionCreateIn(
                session_date=date(2026, 12, 15),
                start_time=time(10, 30),
                end_time=time(12, 0),
                activity="Block 2",
            ),
        )
        save_study_plan(db, "student-1", plan_1_id)

        # Overlapping saved plan dates -> 409
        plan_2 = create_study_plan(
            db,
            "student-1",
            StudyPlanCreateIn(
                academic_period_id=period.id,
                title="Finals Week 2",
                start_date=date(2026, 12, 18),
                end_date=date(2026, 12, 24),
            ),
        )
        with pytest.raises(ProblemDetailError) as plan_overlap_err:
            save_study_plan(db, "student-1", str(plan_2["id"]))
        assert plan_overlap_err.value.status == 409

        # Wrong student modifying plan -> 403
        with pytest.raises(ProblemDetailError) as owner_err:
            add_study_session(
                db,
                "student-2",
                plan_1_id,
                StudySessionCreateIn(
                    session_date=date(2026, 12, 16),
                    start_time=time(13, 0),
                    end_time=time(14, 0),
                    activity="Unauthorized",
                ),
            )
        assert owner_err.value.status == 403
