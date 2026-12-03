from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.orm_base import Base
from app.modules.dashboard.service import compose_student_dashboard


def test_dashboard_composes_student_state():
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, future=True)

    with SessionLocal() as db:
        dashboard = compose_student_dashboard(db, "student-1")
        assert dashboard.profile.student_id == "student-1"
        assert dashboard.gpa.student_id == "student-1"
        assert dashboard.graduation.student_id == "student-1"
        assert dashboard.timetable.slots == []
        assert dashboard.study_plans == []


def test_dashboard_reflects_created_slots_and_study_plans():
    from datetime import date, time

    from app.modules.planner.schemas import StudyPlanCreateIn
    from app.modules.planner.service import create_study_plan
    from app.modules.records.schemas import CourseRecordCreateIn
    from app.modules.records.service import create_course_record
    from app.modules.reference.models import AcademicPeriod
    from app.modules.timetable.schemas import TimetableSlotCreateIn
    from app.modules.timetable.service import create_timetable_slot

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
                course_code="COMP301",
                course_title="Machine Learning",
                entry_source="catalogue",
            ),
        )
        create_timetable_slot(
            db,
            "student-1",
            TimetableSlotCreateIn(
                course_record_id=str(rec["id"]),
                academic_period_id=period.id,
                day_of_week=1,
                start_time=time(11, 20),
                end_time=time(13, 20),
            ),
        )
        create_study_plan(
            db,
            "student-1",
            StudyPlanCreateIn(
                academic_period_id=period.id,
                title="ML Revision",
                start_date=date(2026, 12, 7),
                end_date=date(2026, 12, 10),
            ),
        )

        dashboard = compose_student_dashboard(db, "student-1")
        assert len(dashboard.timetable.slots) == 1
        assert len(dashboard.study_plans) == 1
        assert dashboard.study_plans[0]["title"] == "ML Revision"
