from __future__ import annotations

from fastapi import FastAPI

from app.core.http_contract import register_problem_exception_handlers
from app.modules.calculation.api import router as calculation_router
from app.modules.dashboard.api import router as dashboard_router
from app.modules.planner.api import router as planner_router
from app.modules.profile.api import router as profile_router
from app.modules.records.api import router as records_router
from app.modules.reference.api import router as reference_router
from app.modules.timetable.api import router as timetable_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="AI Smart University Assistant API",
        version="0.2.2",
    )
    register_problem_exception_handlers(app)
    app.include_router(reference_router)
    app.include_router(profile_router)
    app.include_router(records_router)
    app.include_router(calculation_router)
    app.include_router(timetable_router)
    app.include_router(planner_router)
    app.include_router(dashboard_router)

    @app.get("/health", tags=["system"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
