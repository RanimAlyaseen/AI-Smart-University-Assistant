"""M12 rules: which events exist and what a detail code may contain (PR-12)."""

from __future__ import annotations

import re

EVENT_TYPES = frozenset(
    {
        "login_success",
        "login_failure",
        "logout",
        "session_expired",
        "account_locked",
        "access_denied",
        "reference_version_changed",
    }
)
OUTCOMES = frozenset({"success", "rejected"})
TARGET_TYPES = frozenset({"user_account", "reference_version", "resource"})
_DETAIL_CODE = re.compile(r"^[a-z0-9_.:-]{1,64}$")
RETENTION_DAYS = 30  # Blueprint 40.2, provisional


def check_event(event_type: str, outcome: str, target_type: str | None, detail: str | None) -> None:
    """Machine codes only: no passwords, tokens, e-mail addresses or AI text in the log."""
    if event_type not in EVENT_TYPES:
        raise ValueError(f"unknown security event {event_type}")
    if outcome not in OUTCOMES:
        raise ValueError(f"unknown outcome {outcome}")
    if target_type is not None and target_type not in TARGET_TYPES:
        raise ValueError(f"unknown target type {target_type}")
    if detail is not None and not _DETAIL_CODE.match(detail):
        raise ValueError("detail_code must be a short machine code")
