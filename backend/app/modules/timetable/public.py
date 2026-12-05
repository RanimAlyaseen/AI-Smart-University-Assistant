"""M4 public interface for W1, M10 and M11 (Blueprint 4, PA-13)."""

from __future__ import annotations

from app.modules.timetable.service import (
    conflict_count,
    current_period,
    delete_slot,
    hhmm,
    save_slot,
    weekly_classes,
)

__all__ = [
    "conflict_count",
    "current_period",
    "delete_slot",
    "hhmm",
    "save_slot",
    "weekly_classes",
]
