from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.http_contract import register_problem_exception_handlers
from app.modules.ai_gateway.public import get_provider, llm_health, start_warm_up_in_background
from app.modules.assistant.api import router as assistant_router
from app.modules.calculation.api import router as calculation_router
from app.modules.dashboard.api import router as dashboard_router
from app.modules.planner.api import router as planner_router
from app.modules.profile.api import router as profile_router
from app.modules.records.api import router as records_router
from app.modules.reference.api import router as reference_router
from app.modules.timetable.api import router as timetable_router


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    # Load the local model in the background so the first question does not pay the
    # cold-start time (Blueprint 7.6.2 step 5). Startup is not blocked.
    if get_provider().name == "ollama":
        start_warm_up_in_background()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="AI Smart University Assistant API",
        version="0.2.2",
        lifespan=lifespan,
    )
    register_problem_exception_handlers(app)
    app.include_router(reference_router)
    app.include_router(profile_router)
    app.include_router(records_router)
    app.include_router(calculation_router)
    app.include_router(timetable_router)
    app.include_router(planner_router)
    app.include_router(dashboard_router)
    app.include_router(assistant_router)

    @app.get("/health", tags=["system"])
    def health() -> dict[str, str | None]:
        # `database` is added when the DB session is wired (openapi.yaml 0.2.2 Health).
        llm = llm_health()
        return {
            "status": "ok" if llm["llm_provider"] in ("ok", "not_checked") else "degraded",
            **llm,
            "version": "0.2.2",
        }

    return app


app = create_app()
