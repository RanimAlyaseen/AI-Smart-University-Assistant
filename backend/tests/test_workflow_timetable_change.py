from __future__ import annotations

from datetime import date, time

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.orm_base import Base
from app.modules.planner.schemas import StudyPlanCreateIn, StudySessionCreateIn
from app.modules.planner.service import add_study_session, create_study_plan
from app.modules.records.schemas import CourseRecordCreateIn
from app.modules.records.service import create_course_record
from app.modules.reference.models import AcademicPeriod
from app.modules.timetable.schemas import TimetableSlotCreateIn
from app.workflows.timetable_change.service import apply_timetable_slot_change


def test_w1_timetable_change_workflow_detects_session_overlap():
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, future=True)

    with SessionLocal() as db:
        period = AcademicPeriod(academic_year="2026-2027", term="fall")
        db.add(period)
        db.commit()

        rec = create_course_record(
            db,
            "student-1",
            CourseRecordCreateIn(
                course_code="COMP305",
                course_title="Computer Vision",
                entry_source="catalogue",
            ),
        )
        plan = create_study_plan(
            db,
            "student-1",
            StudyPlanCreateIn(
                academic_period_id=period.id,
                title="Week 1 Plan",
                start_date=date(2026, 12, 7),
                end_date=date(2026, 12, 13),
            ),
        )
        # 2026-12-08 is a Tuesday (ISO weekday 2)
        add_study_session(
            db,
            "student-1",
            str(plan["id"]),
            StudySessionCreateIn(
                session_date=date(2026, 12, 8),
                start_time=time(10, 30),
                end_time=time(11, 30),
                activity="CV Lab Prep",
                course_record_id=str(rec["id"]),
            ),
        )

        outcome = apply_timetable_slot_change(
            db,
            "student-1",
            TimetableSlotCreateIn(
                course_record_id=str(rec["id"]),
                academic_period_id=period.id,
                day_of_week=2,
                start_time=time(10, 0),
                end_time=time(12, 0),
            ),
        )
        assert outcome["slot"].day_of_week == 2
        assert len(outcome["affected_study_sessions"]) == 1


def test_w1_ignores_other_period_and_other_weekday_sessions():
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, future=True)

    with SessionLocal() as db:
        fall = AcademicPeriod(academic_year="2026-2027", term="fall")
        spring = AcademicPeriod(academic_year="2026-2027", term="spring")
        db.add_all([fall, spring])
        db.commit()

        rec_fall = create_course_record(
            db,
            "student-1",
            CourseRecordCreateIn(
                course_code="COMP305",
                course_title="Computer Vision",
                entry_source="catalogue",
            ),
        )
        rec_spring = create_course_record(
            db,
            "student-1",
            CourseRecordCreateIn(
                course_code="COMP306",
                course_title="Distributed Systems",
                entry_source="catalogue",
            ),
        )

        fall_plan = create_study_plan(
            db,
            "student-1",
            StudyPlanCreateIn(
                academic_period_id=fall.id,
                title="Fall Plan",
                start_date=date(2026, 12, 7),
                end_date=date(2026, 12, 13),
            ),
        )
        spring_plan = create_study_plan(
            db,
            "student-1",
            StudyPlanCreateIn(
                academic_period_id=spring.id,
                title="Spring Plan",
                start_date=date(2026, 12, 7),
                end_date=date(2026, 12, 13),
            ),
        )

        # Tuesday (2) overlapping time in fall -> affected
        add_study_session(
            db,
            "student-1",
            str(fall_plan["id"]),
            StudySessionCreateIn(
                session_date=date(2026, 12, 8),
                start_time=time(14, 0),
                end_time=time(15, 0),
                activity="Matching Period & Day",
                course_record_id=str(rec_fall["id"]),
            ),
        )
        # Wednesday (3) overlapping time in fall -> not affected
        add_study_session(
            db,
            "student-1",
            str(fall_plan["id"]),
            StudySessionCreateIn(
                session_date=date(2026, 12, 9),
                start_time=time(14, 0),
                end_time=time(15, 0),
                activity="Different Weekday",
                course_record_id=str(rec_fall["id"]),
            ),
        )
        # Tuesday (2) overlapping time in spring -> not affected
        add_study_session(
            db,
            "student-1",
            str(spring_plan["id"]),
            StudySessionCreateIn(
                session_date=date(2026, 12, 8),
                start_time=time(14, 0),
                end_time=time(15, 0),
                activity="Different Period",
                course_record_id=str(rec_spring["id"]),
            ),
        )

        outcome = apply_timetable_slot_change(
            db,
            "student-1",
            TimetableSlotCreateIn(
                course_record_id=str(rec_fall["id"]),
                academic_period_id=fall.id,
                day_of_week=2,
                start_time=time(13, 30),
                end_time=time(15, 30),
            ),
        )
        assert len(outcome["affected_study_sessions"]) == 1
        assert outcome["affected_study_sessions"][0].activity == "Matching Period & Day"
