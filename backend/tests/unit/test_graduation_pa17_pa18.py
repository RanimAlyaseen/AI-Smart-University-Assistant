"""PA-17 (credit eligibility) and PA-18 (allocation witness) regression tests. Synthetic data only."""

import itertools
import random
from decimal import Decimal as D

import pytest

from app.modules.calculation.domain.graduation import (
    CourseOutcome,
    Curriculum,
    Requirement,
    Unit,
    _allocate_witness,
    _amount,
    _eligible,
    _need,
    assess,
)


def C(code, comp="completed", e=5, credit="eligible"):
    return CourseOutcome(code, comp, D(e), credit)


def cur(reqs, courses=None, eq=(), total=10):
    courses = courses or {c: D(5) for c in ["X", "Y", "Z", "SYN101"]}
    return Curriculum("v1", courses, tuple(reqs), tuple(eq), D(total))


RX = Requirement("C-X", "compulsory_course", course_code="X")
GA = Requirement("GRP-A", "elective_group", group_courses=("X", "Y"), required_count=1, order=1)
GB = Requirement("GRP-B", "elective_group", group_courses=("X",), required_count=1, order=2)
REQ_ST = {"satisfied", "outstanding", "unresolved"}
OVERALL = {"estimated_satisfied", "outstanding", "unresolved", "unavailable"}

# ---------------- PA-17: eligible, unresolved and definitely ineligible credit ----------------


def test_eligible_credit_counts():
    a = assess(cur([RX], total=5), [C("X")], [], "satisfied")
    assert (
        a.requirements["C-X"][0] == "satisfied"
        and a.eligible_completed_ects == 5
        and a.unresolved_ects == 0
    )


def test_unresolved_credit_is_unresolved():
    a = assess(cur([RX], total=5), [C("X", credit="unresolved")], [], "satisfied")
    assert (
        a.requirements["C-X"][0] == "unresolved"
        and a.unresolved_ects == 5
        and a.ineligible_ects == 0
    )
    assert a.requirements["TOTAL_ECTS"][0] == "unresolved"


def test_not_eligible_credit_in_curriculum_is_outstanding_not_unresolved():
    a = assess(cur([RX], total=5), [C("X", credit="not_eligible")], [], "satisfied")
    assert a.requirements["C-X"] == ("outstanding", None)
    assert a.unresolved_ects == 0 and a.eligible_completed_ects == 0 and a.ineligible_ects == 5
    assert a.requirements["TOTAL_ECTS"][0] == "outstanding" and a.status == "outstanding"
    assert ("credit_not_eligible_ignored", "X") in a.notes and a.allocated_course_codes["C-X"] == []


def test_not_eligible_with_unresolved_completion_is_still_ineligible():
    a = assess(
        cur([RX], total=5), [C("X", comp="unresolved", credit="not_eligible")], [], "satisfied"
    )
    assert (
        a.requirements["C-X"][0] == "outstanding"
        and a.unresolved_ects == 0
        and a.ineligible_ects == 5
    )


def test_course_outside_curriculum_eligible_vs_not_eligible():
    a = assess(
        cur([], total=10), [C("OUT101"), C("OUT102", credit="not_eligible")], [], "satisfied"
    )
    assert a.unresolved_ects == 5 and a.ineligible_ects == 5  # only OUT101 may count
    assert ("course_not_in_curriculum", "OUT101") in a.notes and (
        "credit_not_eligible_ignored",
        "OUT102",
    ) in a.notes
    assert a.requirements["TOTAL_ECTS"][0] == "outstanding"  # 0 certain + 5 possible < 10


def test_not_eligible_course_cannot_satisfy_count_or_ects_group():
    g = Requirement("G", "elective_group", group_courses=("X", "Y"), required_ects=D(10))
    a = assess(cur([g], total=10), [C("X"), C("Y", credit="not_eligible")], [], "satisfied")
    assert a.requirements["G"][0] == "outstanding" and a.allocated_course_codes["G"] == ["X"]


def test_not_eligible_duplicate_does_not_block_eligible_equivalent():
    r = Requirement("C-SYN101", "compulsory_course", course_code="SYN101")
    a = assess(
        cur([r], total=5, eq=[("SYN099", "SYN101", "verified")]),
        [C("SYN101", credit="not_eligible"), C("SYN099")],
        [],
        "satisfied",
    )
    assert a.requirements["C-SYN101"][0] == "satisfied" and a.allocated_course_codes[
        "C-SYN101"
    ] == ["SYN099"]
    assert not any(n[0] == "duplicate_credit_ignored" for n in a.notes)


# ---------------- PA-18: deterministic allocation witness ----------------


def test_pa04_witness_assigns_each_course_once():
    a = assess(cur([GA, GB]), [C("X"), C("Y")], [], "satisfied")
    assert a.allocated_course_codes == {"GRP-A": ["Y"], "GRP-B": ["X"]}


def test_witness_is_minimal_for_met_requirements():
    a = assess(cur([GA], total=5), [C("X"), C("Y")], [], "satisfied")
    assert a.allocated_course_codes["GRP-A"] == ["X"]  # one course is enough


def test_ects_group_uses_as_many_courses_as_needed():
    g = Requirement("G", "elective_group", group_courses=("X", "Y", "Z"), required_ects=D(10))
    a = assess(cur([g], total=10), [C("X", e=6), C("Y", e=6), C("Z", e=6)], [], "satisfied")
    assert a.requirements["G"][0] == "satisfied" and a.allocated_course_codes["G"] == ["X", "Y"]


def test_alternative_allocation_is_explained():
    a = assess(cur([GA, GB], total=5), [C("X")], [], "satisfied")
    sts = {k: a.requirements[k] for k in ("GRP-A", "GRP-B")}
    assert sorted(s for s, _ in sts.values()) == ["outstanding", "satisfied"]
    out = [k for k, (s, _) in sts.items() if s == "outstanding"][0]
    assert sts[out][1] == "alternative_allocations_possible" and a.allocated_course_codes[out] == []


def test_certain_course_preferred_for_satisfied_status():
    # X certain, Y unresolved: X -> GRP-B (only option), Y -> GRP-A: B satisfied, A unresolved
    a = assess(cur([GA, GB]), [C("X"), C("Y", comp="unresolved")], [], "satisfied")
    assert a.requirements["GRP-B"][0] == "satisfied" and a.allocated_course_codes["GRP-B"] == ["X"]
    assert a.requirements["GRP-A"][0] == "unresolved" and a.allocated_course_codes["GRP-A"] == ["Y"]
    assert a.status == "unresolved"


def test_budget_limited_component_has_no_witness(monkeypatch):
    import app.modules.calculation.domain.graduation as g

    monkeypatch.setattr(g, "ALLOCATION_NODE_BUDGET", 5)
    codes = [f"Q{i}" for i in range(8)]
    reqs = [
        Requirement(f"G{i}", "elective_group", group_courses=tuple(codes), required_count=2)
        for i in range(3)
    ]
    c = Curriculum("v1", {k: D(5) for k in codes}, tuple(reqs), (), D(40))
    a = assess(c, [C(k) for k in codes], [], "satisfied")
    assert all(
        a.requirements[f"G{i}"] == ("unresolved", "allocation_search_limit") for i in range(3)
    )
    assert all(a.allocated_course_codes[f"G{i}"] == [] for i in range(3))


def _brute(units, reqs):
    """All allocations; best (O, P)."""
    best = (-1, -1)
    choices = [[None] + [j for j, r in enumerate(reqs) if _eligible(u, r)] for u in units]
    for combo in itertools.product(*choices):
        O = P = 0
        for j, r in enumerate(reqs):
            n, k = _need(r)
            got = [u for u, x in zip(units, combo) if x == j]
            O += sum((_amount(u, k) for u in got), 0) >= n
            P += sum((_amount(u, k) for u in got if u.certain), 0) >= n
        best = max(best, (O, P))
    return best


def test_witness_properties_against_brute_force():
    rnd = random.Random(18)
    codes = ["A", "B", "C", "D", "E", "F"]
    for _ in range(300):
        reqs = []
        for i in range(rnd.randint(1, 3)):
            grp = tuple(sorted(rnd.sample(codes, rnd.randint(1, 4))))
            if rnd.random() < 0.3:
                reqs.append(Requirement(f"R{i}", "compulsory_course", course_code=grp[0], order=i))
            elif rnd.random() < 0.5:
                reqs.append(
                    Requirement(
                        f"R{i}",
                        "elective_group",
                        group_courses=grp,
                        required_count=rnd.randint(1, 2),
                        order=i,
                    )
                )
            else:
                reqs.append(
                    Requirement(
                        f"R{i}",
                        "elective_group",
                        group_courses=grp,
                        required_ects=D(rnd.choice([5, 10, 12])),
                        order=i,
                    )
                )
        units = [
            Unit(c, D(rnd.choice([5, 6])), rnd.random() < 0.6, c)
            for c in sorted(rnd.sample(codes, rnd.randint(1, 5)))
        ]
        w = _allocate_witness(units, reqs)
        used = [s for _, _, cs in w.values() for s in cs]
        assert len(used) == len(set(used))  # no course twice
        by = {u.source: u for u in units}
        O = P = 0
        for r in reqs:
            st, why, cs = w[r.code]
            assert st in REQ_ST
            assert all(_eligible(by[s], r) for s in cs)  # only eligible courses
            n, k = _need(r)
            cert = sum((_amount(by[s], k) for s in cs if by[s].certain), 0)
            tot = sum((_amount(by[s], k) for s in cs), 0)
            assert st == (
                "satisfied" if cert >= n else "unresolved" if tot >= n else "outstanding"
            )  # codes match status
            O += st != "outstanding"
            P += st == "satisfied"
        bO, bP = _brute(units, reqs)
        assert (O, P) == (bO, bP)  # optimal witness
        assert (P == len(reqs)) == (bP == len(reqs))  # all satisfied is exact
        assert (O < len(reqs)) == (bO < len(reqs))  # some outstanding is exact


@pytest.mark.parametrize(
    "outcomes",
    [[C("X"), C("Y")], [C("X")], [C("X", credit="not_eligible")], [C("Y", comp="unresolved")], []],
)
def test_statuses_are_within_the_openapi_enums(outcomes):
    a = assess(cur([GA, GB, RX], total=10), outcomes, [], "satisfied")
    assert a.status in OVERALL and all(s in REQ_ST for s, _ in a.requirements.values())
    assert set(a.allocated_course_codes) == {"GRP-A", "GRP-B", "C-X"}
