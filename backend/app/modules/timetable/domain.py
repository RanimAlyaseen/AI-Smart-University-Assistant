from __future__ import annotations

from dataclasses import dataclass
from datetime import time


@dataclass(frozen=True)
class SlotWindow:
    slot_id: str
    day_of_week: int
    start_time: time
    end_time: time


def slots_overlap(a: SlotWindow, b: SlotWindow) -> bool:
    if a.day_of_week != b.day_of_week:
        return False
    return a.start_time < b.end_time and b.start_time < a.end_time
