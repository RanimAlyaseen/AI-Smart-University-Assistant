"""M2 rules: a profile is pseudonymous (no legal name, BDE-02, PR-01)."""

from __future__ import annotations

MAX_DISPLAY_NAME = 80


def normalise_display_name(value: str | None) -> str | None:
    if value is None:
        return None
    value = " ".join(value.split())
    return value or None
