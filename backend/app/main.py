from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from app.contract.models import Health
from app.core.config import APP_VERSION, get_settings
from app.core.db import database_health
from app.core.http_contract import register_problem_exception_handlers
from app.modules.ai_gateway.public import get_provider, llm_health, start_warm_up_in_background
from app.modules.assistant.api import router as assistant_router
from app.modules.calculation.api import router as calculation_router
from app.modules.dashboard.api import router as dashboard_router
from app.modules.identity.api import router as identity_router
from app.modules.planner.api import router as planner_router
from app.modules.profile.api import router as profile_router
from app.modules.records.api import router as records_router
from app.modules.reference.api import router as reference_router
from app.modules.timetable.api import router as timetable_router
from app.workflows.timetable_change.api import router as timetable_change_router

API_PREFIX = "/api/v1"  # openapi.yaml servers: http://localhost:8080/api/v1

logging.getLogger("app").setLevel(logging.INFO)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    get_settings()  # refuse to start with an unsafe configuration (Blueprint 9.1)
    # Load the local model in the background so the first question does not pay the
    # cold-start time (Blueprint 7.6.2 step 5). Startup is not blocked.
    if get_provider().name == "ollama":
        start_warm_up_in_background()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="AI Smart University Assistant API",
        version=APP_VERSION,
        lifespan=lifespan,
        docs_url=f"{API_PREFIX}/docs",
        openapi_url=f"{API_PREFIX}/openapi.json",
        redoc_url=None,
    )
    register_problem_exception_handlers(app)

    api = APIRouter(prefix=API_PREFIX)
    for router in (
        identity_router,
        profile_router,
        reference_router,
        records_router,
        timetable_router,
        timetable_change_router,
        calculation_router,
        assistant_router,
        planner_router,
        dashboard_router,
    ):
        api.include_router(router)

    @api.get("/health", tags=["Platform"], response_model=Health)
    def health() -> Health:
        database = database_health()
        llm = llm_health()
        ok = database == "ok" and llm["llm_provider"] in ("ok", "not_checked")
        return Health(
            status="ok" if ok else "degraded",
            database=database,
            llm_provider=llm["llm_provider"],
            llm_model=llm["llm_model"],
            version=APP_VERSION,
        )

    app.include_router(api)
    return app


app = create_app()
