"""M1 routes: POST /auth/login, POST /auth/logout, GET /auth/session (openapi.yaml 0.2.2)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from app.core.config import Settings, get_settings
from app.core.db import DbSession
from app.core.http_contract import problem
from app.core.rate_limit import RateLimiter
from app.modules.identity import service
from app.modules.identity.domain import origin_allowed
from app.modules.identity.public import (
    CSRF_COOKIE,
    CSRF_HEADER,
    SESSION_COOKIE,
    current_principal,
)
from app.modules.identity.schemas import LoginRequest, Principal, SessionInfo

router = APIRouter(prefix="/auth", tags=["M1 Identity and Access"])

_settings = get_settings
login_limiter = RateLimiter(20, 15 * 60, "Too many sign-in attempts. Try again later.")


def _client_ip(request: Request, settings: Settings) -> str:
    if settings.trust_proxy_headers:
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",", 1)[0].strip()
    return request.client.host if request.client else "unknown"


def _set_cookies(response: Response, session_token: str, csrf: str, settings: Settings) -> None:
    max_age = int(settings.session_absolute.total_seconds())
    response.set_cookie(
        SESSION_COOKIE,
        session_token,
        max_age=max_age,
        path="/",
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )
    _set_csrf_cookie(response, csrf, settings)


def _set_csrf_cookie(response: Response, csrf: str, settings: Settings) -> None:
    response.set_cookie(
        CSRF_COOKIE,
        csrf,
        max_age=int(settings.session_absolute.total_seconds()),
        path="/",
        httponly=False,
        secure=settings.cookie_secure,
        samesite="lax",
    )


def _clear_cookies(response: Response, settings: Settings) -> None:
    for name, http_only in ((SESSION_COOKIE, True), (CSRF_COOKIE, False)):
        response.delete_cookie(
            name, path="/", secure=settings.cookie_secure, httponly=http_only, samesite="lax"
        )


def _session_info(principal: Principal, csrf: str) -> SessionInfo:
    return SessionInfo.model_validate(
        {
            "user": {
                "id": principal.user_id,
                "email": principal.email,
                "role": principal.role,
                "is_synthetic": principal.is_synthetic,
            },
            "csrf_token": csrf,
            "idle_expires_at": principal.idle_expires_at,
            "absolute_expires_at": principal.absolute_expires_at,
        }
    )


@router.post("/login", response_model=SessionInfo)
def login(body: LoginRequest, request: Request, response: Response, db: DbSession) -> SessionInfo:
    settings = _settings()
    if not origin_allowed(
        request.headers.get("Origin"),
        request.headers.get("Sec-Fetch-Site"),
        request.headers.get("Content-Type"),
        settings.app_origin,
    ):
        raise problem(403, "ORIGIN_REJECTED", "Sign-in requests must come from the application.")
    login_limiter.check(_client_ip(request, settings))
    service.revoke_session_token(db, request.cookies.get(SESSION_COOKIE))
    issued = service.login(db, body.email, body.password, settings)
    _set_cookies(response, issued.session_token, issued.csrf_token, settings)
    response.headers["Cache-Control"] = "no-store"
    return _session_info(issued.principal, issued.csrf_token)


@router.post("/logout", status_code=204, response_class=Response)
def logout(request: Request, db: DbSession) -> Response:
    """Valid session + wrong/missing CSRF token -> 403; no valid session -> 204 (idempotent)."""
    settings = _settings()
    resolution = service.resolve_session(db, request.cookies.get(SESSION_COOKIE), settings)
    response = Response(status_code=204)
    if resolution.state == "active" and resolution.principal is not None:
        if not service.csrf_valid(resolution.principal, request.headers.get(CSRF_HEADER)):
            raise problem(403, "CSRF_FAILED", "The CSRF token is missing or does not match.")
        service.logout(db, resolution.principal)
    _clear_cookies(response, settings)
    return response


@router.get("/session", response_model=SessionInfo)
def get_session(
    request: Request,
    response: Response,
    db: DbSession,
    principal: Annotated[Principal, Depends(current_principal)],
) -> SessionInfo:
    csrf = request.cookies.get(CSRF_COOKIE)
    if not service.csrf_valid(principal, csrf):
        csrf = service.rotate_csrf(db, principal)
        _set_csrf_cookie(response, csrf, _settings())
    response.headers["Cache-Control"] = "no-store"
    return _session_info(principal, csrf or "")
