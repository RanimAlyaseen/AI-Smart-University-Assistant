from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class ProblemDetailError(Exception):
    """RFC 9457 Problem Details error raised by domain/service layers."""

    def __init__(
        self,
        *,
        status: int,
        title: str,
        detail: str,
        problem_type: str = "about:blank",
        code: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(detail)
        self.status = status
        self.title = title
        self.detail = detail
        self.problem_type = problem_type
        self.code = code
        self.extra = extra or {}

    def to_problem_json(self, instance: str | None = None) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "type": self.problem_type,
            "title": self.title,
            "status": self.status,
            "detail": self.detail,
        }
        if instance:
            payload["instance"] = instance
        if self.code:
            payload["code"] = self.code
        payload.update(self.extra)
        return payload


def register_problem_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ProblemDetailError)
    async def handle_problem_detail(request: Request, exc: ProblemDetailError) -> JSONResponse:
        body = exc.to_problem_json(instance=str(request.url.path))
        return JSONResponse(
            status_code=exc.status,
            content=body,
            media_type="application/problem+json",
        )
