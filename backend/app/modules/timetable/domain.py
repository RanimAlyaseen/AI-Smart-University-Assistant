"""M4 rules without persistence: weekly slot overlap (FR-05/06). Overlaps are allowed but
flagged on read (Blueprint 13.2), so conflicts are computed, never prevented.

`SlotWindow` and `slots_overlap` are from PR #3 (Ahmad); `find_conflicts` was added for the
contract's `Conflict` list.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import time
from itertools import combinations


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


@dataclass(frozen=True)
class SlotConflict:
    slot_a_id: str
    slot_b_id: str
    day_of_week: int
    overlap_start: time
    overlap_end: time


def find_conflicts(slots: list[SlotWindow]) -> list[SlotConflict]:
    """Every overlapping pair once, ordered by day, start time and ids (deterministic)."""
    ordered = sorted(slots, key=lambda s: (s.day_of_week, s.start_time, s.slot_id))
    out = []
    for a, b in combinations(ordered, 2):
        if slots_overlap(a, b):
            out.append(
                SlotConflict(
                    a.slot_id,
                    b.slot_id,
                    a.day_of_week,
                    max(a.start_time, b.start_time),
                    min(a.end_time, b.end_time),
                )
            )
    return sorted(out, key=lambda c: (c.day_of_week, c.overlap_start, c.slot_a_id, c.slot_b_id))


def valid_interval(start: time, end: time) -> bool:
    return start < end
