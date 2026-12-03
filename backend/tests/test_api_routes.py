from __future__ import annotations

from datetime import date, time

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.modules.planner.models  # noqa: F401
import app.modules.profile.models  # noqa: F401
import app.modules.records.models  # noqa: F401
import app.modules.reference.models  # noqa: F401
import app.modules.timetable.models  # noqa: F401
from app.core.auth_deps import AuthenticatedActor, get_student_actor
from app.core.db import get_db
from app.core.http_contract import ProblemDetailError
from app.core.orm_base import Base
from app.modules.dashboard.api import router as dashboard_router
from app.modules.planner.api import router as planner_router
from app.modules.records.schemas import CourseRecordCreateIn
from app.modules.records.service import create_course_record
from app.modules.reference.models import AcademicPeriod
from app.modules.timetable.api import router as timetable_router


def _build_test_app() -> tuple[FastAPI, sessionmaker]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, future=True)

    app = FastAPI()
    app.include_router(timetable_router)
    app.include_router(planner_router)
    app.include_router(dashboard_router)

    @app.exception_handler(ProblemDetailError)
    async def _handle_problem_detail(_request: Request, exc: ProblemDetailError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status, content={"detail": exc.detail, "code": exc.code}
        )

    def override_get_db():
        with SessionLocal() as db:
            yield db
            db.commit()

    def override_get_student_actor() -> AuthenticatedActor:
        return AuthenticatedActor(user_id="student-1", role="student")

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_student_actor] = override_get_student_actor
    return app, SessionLocal


def test_timetable_planner_and_dashboard_http_routes():
    app, SessionLocal = _build_test_app()

    with SessionLocal() as seed_db:
        period = AcademicPeriod(academic_year="2026-2027", term="fall")
        seed_db.add(period)
        seed_db.commit()
        period_id = period.id
        record = create_course_record(
            seed_db,
            "student-1",
            CourseRecordCreateIn(
                course_code="COMP301",
                course_title="Machine Learning",
                entry_source="catalogue",
            ),
        )
        seed_db.commit()
        record_id = str(record["id"])

    with TestClient(app) as client:
        create_slot_resp = client.post(
            "/me/timetable/slots",
            json={
                "course_record_id": record_id,
                "academic_period_id": period_id,
                "day_of_week": 2,
                "start_time": time(11, 20).isoformat(),
                "end_time": time(13, 20).isoformat(),
            },
        )
        assert create_slot_resp.status_code == 201
        slot_data = create_slot_resp.json()
        assert slot_data["day_of_week"] == 2

        get_tt_resp = client.get("/me/timetable", params={"academic_period_id": period_id})
        assert get_tt_resp.status_code == 200
        assert len(get_tt_resp.json()["slots"]) == 1

        del_slot_resp = client.delete(f"/me/timetable/slots/{slot_data['id']}")
        assert del_slot_resp.status_code == 204

        create_plan_resp = client.post(
            "/me/study-plans",
            json={
                "academic_period_id": period_id,
                "title": "ML Finals Sprint",
                "start_date": date(2026, 12, 7).isoformat(),
                "end_date": date(2026, 12, 14).isoformat(),
            },
        )
        assert create_plan_resp.status_code == 201
        plan_id = create_plan_resp.json()["id"]

        add_session_resp = client.post(
            f"/me/study-plans/{plan_id}/sessions",
            json={
                "session_date": date(2026, 12, 8).isoformat(),
                "start_time": time(14, 0).isoformat(),
                "end_time": time(15, 30).isoformat(),
                "activity": "Gradient Boosting Lab",
                "course_record_id": record_id,
            },
        )
        assert add_session_resp.status_code == 201

        list_plans_resp = client.get("/me/study-plans")
        assert list_plans_resp.status_code == 200
        assert len(list_plans_resp.json()) == 1

        save_plan_resp = client.post(f"/me/study-plans/{plan_id}/save")
        assert save_plan_resp.status_code == 200
        assert save_plan_resp.json()["status"] == "saved"

        dash_resp = client.get("/me/dashboard")
        assert dash_resp.status_code == 200
        dash_data = dash_resp.json()
        assert dash_data["profile"]["student_id"] == "student-1"
        assert len(dash_data["study_plans"]) == 1

    app.dependency_overrides.clear()


def test_timetable_endpoint_rejects_invalid_time_window():
    app, _SessionLocal = _build_test_app()

    with TestClient(app) as client:
        resp = client.post(
            "/me/timetable/slots",
            json={
                "course_record_id": "rec-1",
                "academic_period_id": "period-1",
                "day_of_week": 1,
                "start_time": "15:00:00",
                "end_time": "13:00:00",
            },
        )
        assert resp.status_code in {400, 404, 422}

    app.dependency_overrides.clear()
