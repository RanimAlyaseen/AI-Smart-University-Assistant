"""Synthetic curriculum generator for PA-12 scalability tests. SYN codes only; no official data."""

from decimal import Decimal as D

from app.modules.calculation.domain.graduation import (
    CompletionRecord,
    CourseOutcome,
    Curriculum,
    Requirement,
)


def realistic(n_compulsory=40, n_elective_pool=16, seed=0):
    """A 0911001-shaped synthetic programme: n compulsory courses, a technical elective pool shared by two
    OVERLAPPING groups, a free-elective group, two equivalencies, internship and capstone."""
    courses = {f"SYN{100 + i}": D(6) for i in range(n_compulsory)}
    pool = [f"SYNE{300 + i}" for i in range(n_elective_pool)]
    courses.update({c: D(5) for c in pool})
    courses["SYN499"] = D(10)
    reqs = [
        Requirement(f"C-SYN{100 + i}", "compulsory_course", course_code=f"SYN{100 + i}", order=i)
        for i in range(n_compulsory)
    ]
    reqs += [
        Requirement(
            "TECH-ELECT", "elective_group", group_courses=tuple(pool), required_count=6, order=200
        ),
        Requirement(
            "AI-TRACK", "elective_group", group_courses=tuple(pool[:5]), required_count=2, order=201
        ),  # overlaps TECH-ELECT
        Requirement(
            "DATA-TRACK",
            "elective_group",
            group_courses=tuple(pool[3:8]),
            required_ects=D(10),
            order=202,
        ),  # overlaps both
        Requirement("C-SYN499", "compulsory_course", course_code="SYN499", order=300),
        Requirement("INTERNSHIP-1", "internship", order=400),
    ]
    eq = (("SYN090", "SYN100", "verified"), ("SYN091", "SYN101", "provisional"))
    total = sum(courses[f"SYN{100 + i}"] for i in range(n_compulsory)) + D(5) * 10 + D(10)
    return Curriculum("syn-real", courses, tuple(reqs), eq, total), pool


def student(
    cur_pool, n_compulsory, done_compulsory, electives, unresolved=(), use_eq=True, internship=True
):
    out = [
        CourseOutcome(f"SYN{100 + i}", "completed", D(6), "eligible")
        for i in range(done_compulsory)
        if not (use_eq and i in (0, 1))
    ]
    if use_eq:
        out += [
            CourseOutcome(
                "SYN090", "completed", D(6), "eligible"
            ),  # verified equivalency for SYN100
            CourseOutcome(
                "SYN100", "completed", D(6), "eligible"
            ),  # duplicate credit -> ignored once
            CourseOutcome("SYN091", "completed", D(6), "eligible"),
        ]  # provisional equivalency -> unresolved
    out += [CourseOutcome(c, "completed", D(5), "eligible") for c in electives]
    out += [CourseOutcome(c, "unresolved", D(5), "unresolved") for c in unresolved]
    out += [CourseOutcome("SYN499", "completed", D(10), "eligible")]
    recs = [CompletionRecord("INTERNSHIP-1", "syn-real", "completed")] if internship else []
    return out, recs
