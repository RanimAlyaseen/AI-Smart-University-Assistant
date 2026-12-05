"""PA-12: allocation scalability with exactness preserved. Synthetic data only."""

import itertools
import random
import time
from decimal import Decimal as D

import pytest

import app.modules.calculation.domain.graduation as g
from app.modules.calculation.domain.graduation import (
    CourseOutcome,
    Curriculum,
    Requirement,
    Unit,
    _allocate,
    assess,
)
from tests.unit.synthetic_curricula import realistic, student


def C(code, comp="completed", e=5, credit="eligible"):
    return CourseOutcome(code, comp, D(e), credit)


@pytest.mark.parametrize("n", [16, 18, 20, 40, 60])
def test_reviewer_case_n_completed_compulsory_courses_is_satisfied(n):
    """Reviewer: 18 and 20 compulsory courses gave 'unresolved' in V0.2. Must be estimated_satisfied."""
    reqs = [Requirement(f"C{i}", "compulsory_course", course_code=f"K{i}") for i in range(n)]
    cur = Curriculum("v1", {f"K{i}": D(6) for i in range(n)}, tuple(reqs), (), D(6 * n))
    stats = {}
    a = assess(cur, [C(f"K{i}", e=6) for i in range(n)], [], "satisfied", stats=stats)
    assert a.status == "estimated_satisfied"
    assert all(a.requirements[f"C{i}"] == ("satisfied", None) for i in range(n))
    assert stats["nodes"] <= 2 * n  # resolved directly, no combinatorial search


def _brute(units, reqs):
    best = 0
    choices = [[None] + [j for j, r in enumerate(reqs) if g._eligible(u, r)] for u in units]
    for pick in itertools.product(*choices):
        cnt = [0] * len(reqs)
        ects = [D(0)] * len(reqs)
        for u, j in zip(units, pick):
            if j is not None:
                cnt[j] += 1
                ects[j] += u.ects
        sat = 0
        for j, r in enumerate(reqs):
            if r.type == "compulsory_course":
                sat += cnt[j] >= 1
            elif r.required_count:
                sat += cnt[j] >= r.required_count
            else:
                sat += ects[j] >= r.required_ects
        best = max(best, sat)
    return best


def test_exactness_against_brute_force_random_small_instances():
    rnd = random.Random(12)
    for _ in range(250):
        codes = [f"K{i}" for i in range(rnd.randint(2, 7))]
        reqs = []
        for j in range(rnd.randint(1, 4)):
            if rnd.random() < 0.4:
                reqs.append(
                    Requirement(f"R{j}", "compulsory_course", course_code=rnd.choice(codes))
                )
            else:
                grp = tuple(rnd.sample(codes, rnd.randint(1, len(codes))))
                if rnd.random() < 0.5:
                    reqs.append(
                        Requirement(
                            f"R{j}",
                            "elective_group",
                            group_courses=grp,
                            required_count=rnd.randint(1, 3),
                        )
                    )
                else:
                    reqs.append(
                        Requirement(
                            f"R{j}",
                            "elective_group",
                            group_courses=grp,
                            required_ects=D(rnd.choice([5, 10, 15])),
                        )
                    )
        units = [
            Unit(c, D(rnd.choice([5, 6, 10])), True, c)
            for c in rnd.sample(codes, rnd.randint(1, len(codes)))
        ]
        sat, lim = _allocate(units, reqs)
        assert not lim and len(sat) == _brute(units, reqs)


def test_realistic_40_and_60_course_programmes():
    for n in (40, 60):
        cur, pool = realistic(n_compulsory=n)
        # complete student: all compulsory, 10 electives covering the overlapping tracks
        outs, recs = student(pool, n, n, pool[:10])
        stats = {}
        t0 = time.perf_counter()
        a = assess(cur, outs, recs, "satisfied", stats=stats)
        dt = time.perf_counter() - t0
        assert a.requirements["TECH-ELECT"][0] == "satisfied"
        assert (
            a.requirements["AI-TRACK"][0] == "satisfied"
            and a.requirements["DATA-TRACK"][0] == "satisfied"
        )
        assert (
            a.requirements["C-SYN100"][0] == "satisfied"
        )  # via verified equivalency or own course
        assert a.requirements["C-SYN101"][0] == "unresolved"  # only a provisional equivalency
        assert ("duplicate_credit_ignored", "SYN090") in a.notes or (
            "duplicate_credit_ignored",
            "SYN100",
        ) in a.notes
        assert a.status == "unresolved"  # because of SYN101, never 'outstanding'
        assert not any(w == "allocation_search_limit" for _, w in a.requirements.values())
        assert dt < 2.0


def test_realistic_outstanding_and_unresolved_credits():
    cur, pool = realistic(n_compulsory=50)
    outs, recs = student(pool, 50, 45, pool[:4], unresolved=pool[4:7], internship=False)
    a = assess(cur, outs, recs, "satisfied")
    assert a.requirements["C-SYN149"][0] == "outstanding"
    assert a.requirements["INTERNSHIP-1"][0] == "outstanding"
    # 4 certain + 3 unresolved pool courses (7) cannot cover TECH (6) + AI (2) + DATA (2 x 5 ECTS) = 10 courses.
    # Even optimistically at most two of the three groups can be met, so at least one is 'outstanding'.
    tracks = [a.requirements[k][0] for k in ("TECH-ELECT", "AI-TRACK", "DATA-TRACK")]
    assert tracks.count("outstanding") >= 1 and "unresolved" in tracks
    assert a.unresolved_ects >= D(15)
    assert a.status == "unresolved"  # precedence: any unresolved wins


def test_budget_hit_in_one_component_leaves_other_requirements_exact():
    orig = g.ALLOCATION_NODE_BUDGET
    g.ALLOCATION_NODE_BUDGET = 50
    try:
        hard = [
            Requirement(
                f"G{i}",
                "elective_group",
                group_courses=tuple(f"K{j}" for j in range(14)),
                required_count=2,
            )
            for i in range(6)
        ]
        easy = [Requirement("C-X", "compulsory_course", course_code="X")]
        courses = {f"K{j}": D(5) for j in range(14)}
        courses["X"] = D(5)
        a = assess(
            Curriculum("v1", courses, tuple(hard + easy), (), D(5)),
            [C(f"K{j}") for j in range(14)] + [C("X")],
            [],
            "satisfied",
        )
    finally:
        g.ALLOCATION_NODE_BUDGET = orig
    assert a.requirements["C-X"] == ("satisfied", None)
    assert all(
        a.requirements[f"G{i}"] == ("unresolved", "allocation_search_limit") for i in range(6)
    )
