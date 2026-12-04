"""PostgreSQL engine and the per-request transaction (Blueprint 6.4, 12).

One request = one transaction: `get_db` commits when the endpoint returns normally and rolls
back when it raises. Services never commit on their own; the only exception is an audit or
login-failure write that must survive a rejected request, which uses `autonomous_session`.
"""

from __future__ import annotations

import threading
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

_lock = threading.Lock()
_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


class DatabaseNotConfigured(RuntimeError):
    pass


def configure_engine(url_or_engine: str | Engine | None) -> None:
    """Install an engine (startup, tests). None drops it so the next use reads DATABASE_URL."""
    global _engine, _session_factory
    with _lock:
        if url_or_engine is None:
            _engine, _session_factory = None, None
            return
        # hide_parameters: bound values (questions, e-mails, tokens) never appear in error text.
        engine = (
            url_or_engine
            if isinstance(url_or_engine, Engine)
            else create_engine(url_or_engine, pool_pre_ping=True, hide_parameters=True)
        )
        _engine = engine
        _session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_engine() -> Engine:
    if _engine is None:
        url = get_settings().database_url
        if not url:
            raise DatabaseNotConfigured("DATABASE_URL is not set")
        configure_engine(url)
    assert _engine is not None
    return _engine


def _factory() -> sessionmaker[Session]:
    get_engine()
    assert _session_factory is not None
    return _session_factory


def get_db() -> Iterator[Session]:
    """FastAPI dependency: a session whose transaction spans the request."""
    session = _factory()()
    try:
        yield session
        session.commit()
    except BaseException:
        session.rollback()
        raise
    finally:
        session.close()


# The transaction ends when the endpoint function returns, before the response is sent
# (scope="function"), so a failed commit becomes an error response, never a false 2xx.
DbSession = Annotated[Session, Depends(get_db, scope="function")]


@contextmanager
def autonomous_session() -> Iterator[Session]:
    """A separate short transaction that commits even if the caller's request rolls back."""
    session = _factory()()
    try:
        yield session
        session.commit()
    except BaseException:
        session.rollback()
        raise
    finally:
        session.close()


def database_health() -> str:
    """`ok` or `down` for GET /health. Never raises."""
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        return "ok"
    except Exception:  # noqa: BLE001 - health reports, it does not fail
        return "down"
