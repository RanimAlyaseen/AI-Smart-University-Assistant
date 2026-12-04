"""Local calendar time. Class times and study sessions are Europe/Istanbul local times."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo

    LOCAL_TZ = ZoneInfo("Europe/Istanbul")
except Exception:  # noqa: BLE001 - no tz database: Istanbul has used fixed UTC+3 since 2016
    LOCAL_TZ = timezone(timedelta(hours=3), "Europe/Istanbul")


def local_today() -> date:
    return datetime.now(LOCAL_TZ).date()
