"""Application settings read from the environment (Blueprint 9, 12).

Only non-secret defaults live here. DATABASE_URL has no default: the app cannot reach a database
it was not told about, and the error says so.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta
from functools import lru_cache

APP_VERSION = "0.2.2"
_LOCAL_HTTP_ORIGIN = re.compile(r"^http://(localhost|127\.0\.0\.1)(:\d{1,5})?$")


class ConfigurationError(RuntimeError):
    """Raised at startup when the environment is unsafe or incomplete."""


@dataclass(frozen=True)
class Settings:
    app_env: str
    database_url: str | None
    app_origin: str
    cookie_secure: bool
    session_idle: timedelta
    session_absolute: timedelta
    login_rate_limit: int
    login_rate_window: timedelta
    lockout_threshold: int
    lockout_window: timedelta
    lockout_duration: timedelta
    trust_proxy_headers: bool

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"


def _bool(value: str | None, default: bool) -> bool:
    if value is None or value == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def settings_from_env(env: Mapping[str, str] | None = None) -> Settings:
    env = os.environ if env is None else env
    app_env = env.get("APP_ENV", "production").strip().lower()
    origin = env.get("APP_ORIGIN", "http://localhost:5173").rstrip("/")
    cookie_secure = _bool(env.get("COOKIE_SECURE"), default=True)
    settings = Settings(
        app_env=app_env,
        database_url=env.get("DATABASE_URL") or None,
        app_origin=origin,
        cookie_secure=cookie_secure,
        session_idle=timedelta(minutes=int(env.get("SESSION_IDLE_MINUTES", "30"))),
        session_absolute=timedelta(hours=int(env.get("SESSION_ABSOLUTE_HOURS", "8"))),
        login_rate_limit=int(env.get("LOGIN_RATE_LIMIT", "20")),
        login_rate_window=timedelta(minutes=int(env.get("LOGIN_RATE_WINDOW_MINUTES", "15"))),
        lockout_threshold=int(env.get("LOCKOUT_THRESHOLD", "5")),
        lockout_window=timedelta(minutes=int(env.get("LOCKOUT_WINDOW_MINUTES", "15"))),
        lockout_duration=timedelta(minutes=int(env.get("LOCKOUT_MINUTES", "15"))),
        trust_proxy_headers=_bool(env.get("TRUST_PROXY_HEADERS"), default=False),
    )
    validate(settings)
    return settings


def validate(settings: Settings) -> None:
    """Refuse unsafe combinations (Blueprint 9.1: Secure cookies except local HTTP development)."""
    if settings.app_env not in {"development", "test", "production"}:
        raise ConfigurationError(
            f"APP_ENV must be development, test or production, not {settings.app_env!r}"
        )
    if not settings.cookie_secure:
        local = _LOCAL_HTTP_ORIGIN.match(settings.app_origin) is not None
        if settings.app_env not in {"development", "test"} or not local:
            raise ConfigurationError(
                "COOKIE_SECURE=false is allowed only with APP_ENV=development (or test) and an "
                "APP_ORIGIN of http://localhost:<port>"
            )
    if settings.app_env == "production" and not settings.app_origin.startswith("https://"):
        raise ConfigurationError("APP_ORIGIN must use https in production")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return settings_from_env()


def reset_settings_cache() -> None:
    get_settings.cache_clear()
