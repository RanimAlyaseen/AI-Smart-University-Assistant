from __future__ import annotations

from fastapi import FastAPI

from app.core.http_contract import register_problem_exception_handlers
from app.modules.reference.api import router as reference_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="AI Smart University Assistant API",
        version="0.2.2",
    )
    register_problem_exception_handlers(app)
    app.include_router(reference_router)

    @app.get("/health", tags=["system"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
