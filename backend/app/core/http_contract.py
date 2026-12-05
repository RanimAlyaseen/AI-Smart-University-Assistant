"""RFC 9457 problem responses in the shape of openapi.yaml 0.2.2 `Problem`.

Every error body carries type, title, status, code and trace_id; validation errors add
`errors[]`. Unexpected exceptions become 500 INTERNAL_ERROR without internal details.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("app.errors")

PROBLEM_BASE = "https://sua.example/problems/"

TITLES: dict[str, str] = {
    "VALIDATION_FAILED": "Request failed validation",
    "UNAUTHENTICATED": "Not signed in",
    "SESSION_EXPIRED": "Session expired",
    "CSRF_FAILED": "CSRF token missing or invalid",
    "FORBIDDEN": "Forbidden",
    "NOT_FOUND": "Not found",
    "CONFLICT": "Conflict",
    "STATE_TRANSITION_INVALID": "State transition not allowed",
    "REFERENCE_VERSION_NOT_EDITABLE": "Reference version is not editable",
    "PRECONDITION_FAILED": "Resource changed since it was read",
    "PRECONDITION_REQUIRED": "If-Match header required",
    "ORIGIN_REJECTED": "Origin not allowed",
    "INVALID_CREDENTIALS": "Invalid email or password",
    "RATE_LIMITED": "Too many requests",
    "PERIOD_DATES_REQUIRED": "Academic period dates required",
    "PLAN_CONFLICT": "Study plan conflict",
    "PLAN_PERIOD_OVERLAP": "Saved study plans overlap",
    "PERSONAL_DATA_DETECTED": "Personal data detected",
    "INTERNAL_ERROR": "Internal error",
    # Not in openapi.yaml 0.2.2. Kept from 0ef298f while the architect decides the 503 contract
    # (503_coordination_note.md, option 1 = 0.2.3 patch). Used only by POST /assistant/questions.
    "RETRIEVAL_UNAVAILABLE": "Assistant unavailable",
}


class ProblemDetailError(Exception):
    """A contract error raised by services and dependencies; rendered as problem+json."""

    def __init__(
        self,
        *,
        status: int,
        code: str,
        detail: str | None = None,
        title: str | None = None,
        errors: list[dict[str, str]] | None = None,
        headers: dict[str, str] | None = None,
        problem_type: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> None:
        if code not in TITLES:
            raise ValueError(f"unknown problem code {code}")
        super().__init__(detail or code)
        self.status = status
        self.code = code
        self.title = title or TITLES[code]
        self.detail = detail
        self.errors = errors
        self.headers = headers or {}
        self.problem_type = problem_type or PROBLEM_BASE + code.lower().replace("_", "-")
        self.extra = extra or {}

    def to_problem_json(self, trace_id: str) -> dict[str, Any]:
        body: dict[str, Any] = {
            "type": self.problem_type,
            "title": self.title,
            "status": self.status,
            "code": self.code,
        }
        if self.detail:
            body["detail"] = self.detail
        if self.errors:
            body["errors"] = self.errors
        body["trace_id"] = trace_id
        return body


def problem(status: int, code: str, detail: str | None = None, **kw: Any) -> ProblemDetailError:
    return ProblemDetailError(status=status, code=code, detail=detail, **kw)


def not_found(detail: str = "Not found or not owned by the current user.") -> ProblemDetailError:
    return problem(404, "NOT_FOUND", detail)


def conflict(detail: str, code: str = "CONFLICT") -> ProblemDetailError:
    return problem(409, code, detail)


def validation_failed(field: str, code: str, message: str) -> ProblemDetailError:
    return problem(
        422,
        "VALIDATION_FAILED",
        message,
        errors=[{"field": field, "code": code, "message": message}],
    )


def trace_id_of(request: Request) -> str:
    tid = getattr(request.state, "trace_id", None)
    if not tid:
        tid = uuid.uuid4().hex
        request.state.trace_id = tid
    return tid


def _response(request: Request, exc: ProblemDetailError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status,
        content=exc.to_problem_json(trace_id_of(request)),
        media_type="application/problem+json",
        headers=exc.headers or None,
    )


def _field_errors(exc: RequestValidationError) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    for err in exc.errors():
        loc = [str(p) for p in err.get("loc", ())]
        out.append(
            {
                "field": ".".join(loc) or "body",
                "code": str(err.get("type", "invalid")),
                "message": str(err.get("msg", "Invalid value")),
            }
        )
    return out


_STATUS_CODES = {
    400: "VALIDATION_FAILED",
    422: "VALIDATION_FAILED",
    401: "UNAUTHENTICATED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "NOT_FOUND",
    409: "CONFLICT",
    412: "PRECONDITION_FAILED",
    428: "PRECONDITION_REQUIRED",
    429: "RATE_LIMITED",
}


def register_problem_exception_handlers(app: FastAPI) -> None:
    @app.middleware("http")
    async def assign_trace_id(request: Request, call_next):  # type: ignore[no-untyped-def]
        request.state.trace_id = uuid.uuid4().hex
        response = await call_next(request)
        response.headers.setdefault("X-Trace-Id", request.state.trace_id)
        return response

    @app.exception_handler(ProblemDetailError)
    async def handle_problem(request: Request, exc: ProblemDetailError) -> JSONResponse:
        return _response(request, exc)

    @app.exception_handler(RequestValidationError)
    async def handle_validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        err = problem(422, "VALIDATION_FAILED", "The request failed validation.")
        err.errors = _field_errors(exc)
        return _response(request, err)

    @app.exception_handler(StarletteHTTPException)
    async def handle_http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = _STATUS_CODES.get(exc.status_code, "INTERNAL_ERROR")
        status = exc.status_code if code != "INTERNAL_ERROR" else 500
        detail = exc.detail if isinstance(exc.detail, str) else None
        return _response(request, problem(status, code, detail))

    @app.exception_handler(Exception)
    async def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
        tid = trace_id_of(request)
        # No traceback or message: exception text can carry request data (questions, e-mails,
        # SQL parameters). The trace id links the response to this line.
        chain, cur = [], exc
        while cur is not None and len(chain) < 5:
            chain.append(type(cur).__name__)
            cur = cur.__cause__ or cur.__context__
        logger.error(
            "unhandled error trace_id=%s path=%s error_types=%s",
            tid,
            request.url.path,
            ">".join(chain),
        )
        return _response(request, problem(500, "INTERNAL_ERROR", "An unexpected error occurred."))
