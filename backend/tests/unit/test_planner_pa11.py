"""PA-11 regression tests: availability normalisation, breaks, daily limits, and the global no-overlap invariant."""

import itertools
import random
from datetime import date, time

from app.modules.planner.domain import Priority, Window, _merge, candidates, plan

MON = date(2026, 11, 30)
WEEK = (MON, date(2026, 12, 6))


def _overlaps(sessions):
    for a, b in itertools.combinations(sessions, 2):
        if a.day == b.day and a.start < b.end and b.start < a.end:
            return True
    return False


def test_p11_reviewer_case_overlapping_windows_never_give_overlapping_sessions():
    av = [
        Window(1, time(9), time(11)),
        Window(1, time(9, 30), time(11, 30)),
    ]  # the reviewer's failing input
    s, _ = plan(MON, MON, [Priority("A", 1)], av, [], max_per_day=600)
    assert not _overlaps(s)
    # merged window 09:00-11:30 holds 09:00-10:00 and 10:15-11:15
    assert [(x.start, x.end) for x in s] == [(time(9), time(10)), (time(10, 15), time(11, 15))]


def test_p12_adjacent_windows_are_merged():
    assert _merge([(540, 600), (600, 660)]) == [(540, 660)]
    s, _ = plan(
        MON,
        MON,
        [Priority("A", 1)],
        [Window(1, time(9), time(10)), Window(1, time(10), time(11))],
        [],
        session_minutes=60,
        break_minutes=0,
        max_per_day=600,
    )
    assert [(x.start, x.end) for x in s] == [(time(9), time(10)), (time(10), time(11))]


def test_p13_contained_and_duplicate_windows():
    assert _merge([(540, 720), (600, 660), (540, 720)]) == [(540, 720)]
    assert _merge([(600, 600), (700, 650)]) == []  # empty or inverted windows are ignored


def test_p14_break_duration_respected():
    c = candidates(
        MON,
        MON,
        [Window(1, time(9), time(13))],
        [],
        [],
        set(),
        session_minutes=50,
        break_minutes=20,
        max_per_day=600,
    )
    starts = [t for _, t in c]
    assert starts == [540, 610, 680] and all(b - a >= 70 for a, b in zip(starts, starts[1:]))


def test_p15_daily_limit_across_several_windows():
    av = [
        Window(1, time(8), time(10)),
        Window(1, time(9, 30), time(12)),
        Window(1, time(14), time(18)),
    ]
    c = candidates(
        MON, MON, av, [], [], set(), session_minutes=60, break_minutes=15, max_per_day=180
    )
    assert len(c) == 3


def test_p16_randomised_no_overlap_invariant():
    rnd = random.Random(307)
    for _ in range(300):
        av = []
        for _ in range(rnd.randint(1, 6)):
            wd = rnd.randint(1, 7)
            s = rnd.randrange(6 * 60, 20 * 60, 15)
            e = s + rnd.randrange(15, 300, 15)
            av.append(
                Window(
                    wd,
                    time(s // 60, s % 60),
                    time(min(e, 23 * 60 + 45) // 60, min(e, 23 * 60 + 45) % 60),
                )
            )
        cls = [Window(rnd.randint(1, 7), time(h), time(h + 1)) for h in rnd.sample(range(8, 20), 3)]
        pr = [
            Priority("A", rnd.randint(1, 3)),
            Priority("B", 1, target_minutes_per_week=rnd.choice([None, 120])),
        ]
        s, _ = plan(
            *WEEK,
            pr,
            av,
            cls,
            session_minutes=rnd.choice([30, 45, 60]),
            break_minutes=rnd.choice([0, 10, 15]),
            max_per_day=rnd.choice([60, 120, 240]),
        )
        assert not _overlaps(s)
        for x in s:
            for c in cls:
                assert not (c.weekday == x.day.isoweekday() and x.start < c.end and c.start < x.end)
