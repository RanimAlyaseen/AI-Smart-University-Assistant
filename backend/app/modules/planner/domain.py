from __future__ import annotations

from dataclasses import dataclass
from datetime import date, time


@dataclass(frozen=True)
class TimeWindow:
    session_date: date
    start_time: time
    end_time: time


def windows_overlap(a: TimeWindow, b: TimeWindow) -> bool:
    if a.session_date != b.session_date:
        return False
    return a.start_time < b.end_time and b.start_time < a.end_time
