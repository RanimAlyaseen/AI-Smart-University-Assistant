"""Planner golden and edge cases P-01..P-10 (PA-05). Synthetic data."""

from datetime import date, time

import pytest

from app.modules.planner.domain import Priority, Session, Window, candidates, plan, revalidate

MON = date(2026, 11, 30)  # a Monday
WEEK = (MON, date(2026, 12, 6))


def test_p01_free_time_after_class():
    s, w = plan(
        MON,
        MON,
        [Priority("A", 1)],
        [Window(1, time(18), time(21))],
        [Window(1, time(18), time(19))],
    )
    assert [(x.start, x.end) for x in s] == [(time(19), time(20))]


def test_p02_weights_two_to_one():
    s, _ = plan(
        *WEEK,
        [Priority("A", 2), Priority("B", 1)],
        [Window(1, time(9), time(12, 30))],
        [],
        max_per_day=180,
    )  # 3 candidates
    counts = {c: sum(1 for x in s if x.course == c) for c in "AB"}
    assert counts == {"A": 2, "B": 1}


def test_p05_duplicate_priorities_rejected():
    with pytest.raises(ValueError, match="duplicate_course_priority"):
        plan(*WEEK, [Priority("A", 1), Priority("A", 3)], [Window(1, time(9), time(12))], [])


def test_p06_insufficient_time_reports_shortfall():
    s, w = plan(
        *WEEK, [Priority("A", 1, target_minutes_per_week=300)], [Window(1, time(9), time(11))], []
    )
    assert len(s) == 1 and ("unmet_target", "A", 240) in w  # 09:00-11:00 holds one 60+15 block


def test_p07_mixed_explicit_targets_first_then_weights():
    av = [
        Window(d, time(9), time(12)) for d in (1, 2)
    ]  # 2 days x 3 blocks of 60/15 -> 2 per day => 4 candidates
    s, w = plan(
        *WEEK,
        [Priority("A", 1, target_minutes_per_week=120), Priority("B", 3), Priority("C", 1)],
        av,
        [],
        max_per_day=120,
    )
    counts = {c: sum(1 for x in s if x.course == c) for c in "ABC"}
    assert (
        counts["A"] == 2 and counts["B"] + counts["C"] == 2 and counts["B"] >= counts["C"] and not w
    )


def test_p08_no_free_time():
    s, w = plan(
        MON, MON, [Priority("A", 1)], [Window(1, time(9), time(10))], [Window(1, time(9), time(10))]
    )
    assert s == [] and w == [("insufficient_time", None, 0)]


def test_p09_deterministic_and_never_overlaps_classes():
    av = [Window(d, time(8), time(20)) for d in range(1, 8)]
    cls = [Window(1, time(9), time(11)), Window(3, time(13), time(15))]
    pr = [Priority("A", 2), Priority("B", 1, target_minutes_per_week=180)]
    s1, _ = plan(*WEEK, pr, av, cls)
    s2, _ = plan(*WEEK, pr, av, cls)
    assert s1 == s2 and revalidate(s1, cls) == []


def test_p10_saved_plan_revalidated_after_timetable_change():
    s, _ = plan(MON, MON, [Priority("A", 1)], [Window(1, time(18), time(21))], [])
    new_classes = [Window(1, time(18), time(19, 30))]  # timetable changed after saving
    issues = revalidate(s, new_classes)
    assert issues and all(code == "overlaps_class" for code, _ in issues)


def test_other_saved_sessions_are_busy_time():
    other = [Session(MON, time(18), time(19), "Z")]
    c = candidates(MON, MON, [Window(1, time(18), time(20))], [], other, set())
    assert c == [(MON, 19 * 60)]
