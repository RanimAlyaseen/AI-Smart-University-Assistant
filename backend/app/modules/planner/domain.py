# Ported verbatim from docs/architecture/reference_impl/sua_domain/planner.py (architect's executable
# specification, golden tests in tests/unit). Only formatting was changed. Do not edit the rules
# here without changing the specification.
"""Study planner - executable specification V0.2.1 (Blueprint 6.4, PA-05, PA-11). Deterministic; no AI.

Allocation rules for mixed priorities
1. Duplicate course in priorities -> ValueError("duplicate_course_priority") (API: 422).
2. Availability windows of a weekday are first merged (overlapping or touching windows become one, PA-11).
   Candidate sessions = free time (merged availability minus classes minus other saved sessions minus excluded dates),
   cut into session_minutes blocks with break_minutes gaps, capped by max_minutes_per_day.
3. Courses WITH an explicit weekly target are served first: needed sessions = ceil(target * days / 7 / session_minutes).
   If candidates are insufficient, explicit courses share them by largest remaining deficit ratio (ties: weight desc,
   course code asc) and each gets an `unmet_target` warning with the shortfall.
4. Remaining candidates go to courses WITHOUT a target, proportionally to weight (largest-remainder method; ties:
   weight desc, course code asc). Courses with a met explicit target receive no extra sessions.
5. Sessions are placed chronologically: each candidate goes to the course with the largest remaining quota ratio.
6. Zero candidates -> warning `insufficient_time` and no sessions.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, time, timedelta


@dataclass(frozen=True)
class Window:
    weekday: int  # ISO 1..7
    start: time
    end: time


@dataclass(frozen=True)
class Priority:
    course: str
    weight: int
    target_minutes_per_week: int | None = None


@dataclass(frozen=True)
class Session:
    day: date
    start: time
    end: time
    course: str


def _m(t: time) -> int:
    return t.hour * 60 + t.minute


def _t(m: int) -> time:
    return time(m // 60, m % 60)


def _merge(intervals):
    """PA-11: normalise availability. Overlapping or touching windows become one window, so the same
    minutes can never be offered twice (09:00-11:00 + 09:30-11:30 -> 09:00-11:30; 09:00-10:00 + 10:00-11:00 -> 09:00-11:00)."""
    out = []
    for s, e in sorted(i for i in intervals if i[1] > i[0]):
        if out and s <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out


def _subtract(intervals, busy):
    out = []
    for s, e in intervals:
        cur = [(s, e)]
        for bs, be in busy:
            nxt = []
            for cs, ce in cur:
                if be <= cs or bs >= ce:
                    nxt.append((cs, ce))
                    continue
                if cs < bs:
                    nxt.append((cs, bs))
                if be < ce:
                    nxt.append((be, ce))
            cur = nxt
        out += cur
    return sorted(out)


def candidates(
    start: date,
    end: date,
    availability: list[Window],
    classes: list[Window],
    other_saved: list[Session],
    excluded: set[date],
    session_minutes=60,
    break_minutes=15,
    max_per_day=180,
):
    res = []
    d = start
    while d <= end:
        if d not in excluded:
            wd = d.isoweekday()
            free = _merge((_m(w.start), _m(w.end)) for w in availability if w.weekday == wd)
            busy = [(_m(c.start), _m(c.end)) for c in classes if c.weekday == wd] + [
                (_m(s.start), _m(s.end)) for s in other_saved if s.day == d
            ]
            used = 0
            for s, e in _subtract(free, busy):
                t = s
                while t + session_minutes <= e and used + session_minutes <= max_per_day:
                    res.append((d, t))
                    used += session_minutes
                    t += session_minutes + break_minutes
        d += timedelta(days=1)
    _assert_no_overlap(res, session_minutes)
    return res


def _assert_no_overlap(cands, session_minutes):
    """Invariant (BR-11, PA-11): candidate blocks never overlap each other."""
    by_day = {}
    for d, t in cands:
        by_day.setdefault(d, []).append(t)
    for ts in by_day.values():
        ts.sort()
        for a, b in zip(ts, ts[1:]):
            if b < a + session_minutes:
                raise AssertionError("planner produced overlapping candidate sessions")


def plan(
    start: date,
    end: date,
    priorities: list[Priority],
    availability,
    classes,
    other_saved=(),
    excluded=frozenset(),
    session_minutes=60,
    break_minutes=15,
    max_per_day=180,
):
    codes = [p.course for p in priorities]
    if len(codes) != len(set(codes)):
        raise ValueError("duplicate_course_priority")
    cands = candidates(
        start,
        end,
        availability,
        classes,
        list(other_saved),
        set(excluded),
        session_minutes,
        break_minutes,
        max_per_day,
    )
    warnings = []
    if not cands:
        return [], [("insufficient_time", None, 0)]
    days = (end - start).days + 1
    order = sorted(priorities, key=lambda p: (-p.weight, p.course))
    quota = {p.course: 0 for p in priorities}
    n = len(cands)
    explicit = [p for p in order if p.target_minutes_per_week is not None]
    need = {
        p.course: math.ceil(p.target_minutes_per_week * days / 7 / session_minutes)
        for p in explicit
    }
    # step 3: explicit targets first, by largest remaining deficit ratio
    remaining = n
    while remaining > 0:
        open_ = [p for p in explicit if quota[p.course] < need[p.course]]
        if not open_:
            break
        p = max(
            open_,
            key=lambda p: (
                (need[p.course] - quota[p.course]) / need[p.course],
                p.weight,
                [-ord(c) for c in p.course],
            ),
        )
        quota[p.course] += 1
        remaining -= 1
    for p in explicit:
        if quota[p.course] < need[p.course]:
            warnings.append(
                ("unmet_target", p.course, (need[p.course] - quota[p.course]) * session_minutes)
            )
    # step 4: weighted share of the rest (largest remainder)
    weighted = [p for p in order if p.target_minutes_per_week is None]
    if weighted and remaining > 0:
        W = sum(p.weight for p in weighted)
        exact = {p.course: remaining * p.weight / W for p in weighted}
        for p in weighted:
            quota[p.course] = math.floor(exact[p.course])
        left = remaining - sum(quota[p.course] for p in weighted)
        for p in sorted(
            weighted,
            key=lambda p: (-(exact[p.course] - math.floor(exact[p.course])), -p.weight, p.course),
        )[:left]:
            quota[p.course] += 1
    # step 5: chronological placement
    total = dict(quota)
    out = []
    for d, t in cands:
        open_ = [p for p in order if quota[p.course] > 0]
        if not open_:
            break
        p = max(
            open_,
            key=lambda p: (
                quota[p.course] / total[p.course],
                p.weight,
                [-ord(c) for c in p.course],
            ),
        )
        quota[p.course] -= 1
        out.append(Session(d, _t(t), _t(t + session_minutes), p.course))
    return out, warnings


def revalidate(sessions: list[Session], classes: list[Window]):
    """Saved plan vs CURRENT timetable (PA-05). Returns overlaps_class issues; computed on every read."""
    issues = []
    for s in sessions:
        for c in classes:
            if (
                c.weekday == s.day.isoweekday()
                and _m(s.start) < _m(c.end)
                and _m(c.start) < _m(s.end)
            ):
                issues.append(("overlaps_class", s))
    return issues
