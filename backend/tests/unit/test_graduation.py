"""Graduation allocation tests (PA-04). Synthetic curriculum only."""

from decimal import Decimal as D

from app.modules.calculation.domain.graduation import (
    CompletionRecord,
    CourseOutcome,
    Curriculum,
    Requirement,
    assess,
)


def C(code, comp="completed", e=5, credit="eligible"):
    return CourseOutcome(code, comp, D(e), credit)


def cur(reqs, courses=None, eq=(), total=10):
    courses = courses or {c: D(5) for c in ["X", "Y", "Z", "SYN101", "SYN499"]}
    return Curriculum("v1", courses, tuple(reqs), tuple(eq), D(total))


GA = Requirement("GRP-A", "elective_group", group_courses=("X", "Y"), required_count=1, order=1)
GB = Requirement("GRP-B", "elective_group", group_courses=("X",), required_count=1, order=2)


def test_pa04_required_case_overlapping_groups():
    """Group A: one of X or Y. Group B: X only. Student completed X and Y. Both satisfied, no double counting.
    A greedy fixed-order allocation (A takes X first) would wrongly report B outstanding."""
    a = assess(cur([GA, GB]), [C("X"), C("Y")], [], "satisfied")
    assert a.requirements["GRP-A"][0] == "satisfied" and a.requirements["GRP-B"][0] == "satisfied"
    assert a.status == "estimated_satisfied"


def test_no_double_counting_single_course():
    a = assess(cur([GA, GB], total=5), [C("X")], [], "satisfied")
    sat = [k for k in ("GRP-A", "GRP-B") if a.requirements[k][0] == "satisfied"]
    assert len(sat) == 1 and a.status == "outstanding"


def test_unresolved_course_gives_unresolved_not_false_outstanding():
    a = assess(cur([GA, GB]), [C("X"), C("Y", comp="unresolved")], [], "satisfied")
    assert a.status == "unresolved"
    assert sorted(s for s, _ in (a.requirements["GRP-A"], a.requirements["GRP-B"])) == [
        "satisfied",
        "unresolved",
    ]


def test_equivalency_cannot_duplicate_credit():
    req = Requirement("C-SYN101", "compulsory_course", course_code="SYN101")
    a = assess(
        cur([req], total=10, eq=[("SYN099", "SYN101", "verified")]),
        [C("SYN099"), C("SYN101")],
        [],
        "satisfied",
    )
    assert a.eligible_completed_ects == D(5) and ("duplicate_credit_ignored", "SYN099") in a.notes


def test_unverified_equivalency_is_unresolved():
    req = Requirement("C-SYN101", "compulsory_course", course_code="SYN101")
    a = assess(
        cur([req], total=5, eq=[("SYN099", "SYN101", "provisional")]),
        [C("SYN099")],
        [],
        "satisfied",
    )
    assert (
        a.requirements["C-SYN101"][0] == "unresolved"
        and a.eligible_completed_ects == 0
        and a.unresolved_ects == 5
    )


def test_capstone_and_internship_not_counted_twice():
    """A capstone COURSE satisfies only its course requirement; an internship is satisfied only by a completion record,
    and completion records never add ECTS."""
    reqs = [
        Requirement("C-SYN499", "compulsory_course", course_code="SYN499"),
        Requirement("INTERNSHIP-1", "internship"),
    ]
    a = assess(
        cur(reqs, total=5),
        [C("SYN499")],
        [CompletionRecord("INTERNSHIP-1", "v1", "completed")],
        "satisfied",
    )
    assert (
        a.requirements["C-SYN499"][0] == "satisfied"
        and a.requirements["INTERNSHIP-1"][0] == "satisfied"
    )
    assert a.eligible_completed_ects == D(5)
    b = assess(cur(reqs, total=5), [C("SYN499")], [], "satisfied")
    assert (
        b.requirements["INTERNSHIP-1"][0] == "outstanding"
    )  # the course attempt does not satisfy the internship


def test_completion_record_for_other_curriculum_version_is_not_reused():
    reqs = [Requirement("INTERNSHIP-1", "internship")]
    a = assess(
        cur(reqs, total=0.5),
        [C("X")],
        [CompletionRecord("INTERNSHIP-1", "v0-old", "completed")],
        "satisfied",
    )
    assert a.requirements["INTERNSHIP-1"][0] == "outstanding"
    assert ("completion_record_for_other_curriculum_version_ignored", "INTERNSHIP-1") in a.notes


def test_credit_progress_counts_only_certain_credits():
    a = assess(
        cur([], total=15),
        [C("X"), C("Y", credit="unresolved"), C("Q-NOT-IN-CURRICULUM")],
        [],
        "satisfied",
    )
    assert (
        a.eligible_completed_ects == 5
        and a.unresolved_ects == 10
        and a.requirements["TOTAL_ECTS"][0] == "unresolved"
    )


def test_partial_gpa_never_satisfies_min_gpa():
    a = assess(cur([], total=5), [C("X")], [], "unresolved")
    assert a.requirements["MIN_GPA"][0] == "unresolved" and a.status == "unresolved"


def test_ects_group_exact_allocation():
    g1 = Requirement("G1", "elective_group", group_courses=("X", "Y", "Z"), required_ects=D(10))
    g2 = Requirement("G2", "elective_group", group_courses=("X",), required_ects=D(5))
    a = assess(cur([g1, g2], total=15), [C("X"), C("Y"), C("Z")], [], "satisfied")
    assert a.requirements["G1"][0] == "satisfied" and a.requirements["G2"][0] == "satisfied"


def test_search_budget_gives_unresolved_not_outstanding():
    import app.modules.calculation.domain.graduation as g

    reqs = [
        Requirement(
            f"G{i}",
            "elective_group",
            group_courses=tuple(f"K{j}" for j in range(14)),
            required_count=2,
        )
        for i in range(6)
    ]
    courses = {f"K{j}": D(5) for j in range(14)}
    orig = g.ALLOCATION_NODE_BUDGET
    g.ALLOCATION_NODE_BUDGET = 50
    try:
        a = assess(
            Curriculum("v1", courses, tuple(reqs), (), D(5)),
            [C(f"K{j}") for j in range(14)],
            [],
            "satisfied",
        )
    finally:
        g.ALLOCATION_NODE_BUDGET = orig
    assert all(
        a.requirements[f"G{i}"] == ("unresolved", "allocation_search_limit") for i in range(6)
    )
