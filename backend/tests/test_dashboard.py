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
