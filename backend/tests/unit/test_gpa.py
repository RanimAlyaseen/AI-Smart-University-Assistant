"""Golden cases G-01..G-08 (Blueprint 6.1). Synthetic data. Coefficients from BA 38.1 (provisional in reality;
marked verified here only where the case tests the complete-GPA path)."""

from decimal import Decimal as D

from app.modules.calculation.domain.gpa import Attempt, GradeDef, Policy, compute_gpa, meets_minimum


def scheme(status="verified"):
    g = lambda c, k: GradeDef(c, D(k), status, "included", status)
    s = {
        c: g(c, k)
        for c, k in [
            ("AA", "4.0"),
            ("BA", "3.5"),
            ("BB", "3.0"),
            ("CB", "2.5"),
            ("CC", "2.0"),
            ("DC", "1.5"),
            ("DD", "1.0"),
            ("FF", "0"),
        ]
    }
    s["BI"] = GradeDef("BI", None, "not_applicable", "unresolved", "unresolved")
    s["MU"] = GradeDef(
        "MU",
        None,
        "not_applicable",
        "excluded",
        "verified",
        "exempt",
        "verified",
        "eligible",
        "verified",
    )
    return s


V = Policy()


def at(i, c, p, e, l):
    return Attempt(i, c, p, D(e), l)


G01 = [
    at("1", "A", 20261, 6, "AA"),
    at("2", "B", 20261, 5, "BB"),
    at("3", "C", 20261, 4, "CB"),
    at("4", "D", 20261, 5, "CC"),
]


def test_g01_available():
    r = compute_gpa(G01, scheme(), V)
    assert (
        r.status == "available"
        and r.gpa.value == D("2.9500000000")
        and r.gpa.display == "2.95"
        and r.partial_estimate is None
    )


def test_g02_repeat_latest_attempt():
    att = [
        at("a1", "A", 20261, 6, "BB"),
        at("a2", "A", 20262, 6, "CC"),
        at("b", "B", 20261, 5, "AA"),
        at("c", "C", 20261, 4, "BA"),
    ]
    r = compute_gpa(att, scheme(), V)
    assert r.gpa.value == D("3.0666666667") and r.gpa.display == "3.07"
    assert ("a1", "superseded_by_later_attempt") in r.excluded_attempts


def test_g02b_provisional_repeat_policy_gives_unavailable_with_labelled_estimate():
    att = [
        at("a1", "A", 20261, 6, "BB"),
        at("a2", "A", 20262, 6, "CC"),
        at("b", "B", 20261, 5, "AA"),
        at("c", "C", 20261, 4, "BA"),
    ]
    r = compute_gpa(att, scheme(), Policy(repeat_policy_status="provisional"))
    assert r.status == "unavailable" and r.gpa is None
    assert r.unavailable_reasons == ["unverified_repeat_policy_affects_gpa"]
    assert (
        r.partial_estimate["estimate"].value == D("3.0666666667")
        and "repeat_policy" in r.partial_estimate["provisional_facts_used"]
    )


def test_g02c_unresolved_repeat_policy_excludes_course_from_estimate():
    att = [
        at("a1", "A", 20261, 6, "BB"),
        at("a2", "A", 20262, 6, "CC"),
        at("b", "B", 20261, 5, "AA"),
        at("c", "C", 20261, 4, "BA"),
    ]
    r = compute_gpa(att, scheme(), Policy(repeat_policy_status="unresolved"))
    assert r.partial_estimate["estimate"].value == D("3.7777777778")  # 34 / 9, B and C only


def test_g03_unresolved_grade_blocks_complete_gpa():
    r = compute_gpa(G01 + [at("5", "E", 20261, 5, "BI")], scheme(), V)
    assert (
        r.status == "unavailable"
        and r.gpa is None
        and "unresolved_grade_affects_gpa" in r.unavailable_reasons
    )
    assert (
        r.partial_estimate["estimate"].value == D("2.9500000000")
        and ("5", "gpa_inclusion_unresolved") in r.excluded_attempts
    )


def test_g04_pending_does_not_block():
    r = compute_gpa(G01 + [at("5", "E", 20261, 5, None)], scheme(), V)
    assert r.status == "available" and ("5", "grade_pending") in r.excluded_attempts


def test_g05_only_excluded_grades():
    r = compute_gpa([at("1", "A", 20261, 6, "MU")], scheme(), V)
    assert (
        r.status == "unavailable"
        and r.unavailable_reasons == ["no_eligible_credits"]
        and r.partial_estimate is None
    )


def test_g06_failing_grade_counts():
    r = compute_gpa([at("1", "A", 20261, 6, "AA"), at("2", "B", 20261, 6, "FF")], scheme(), V)
    assert r.gpa.value == D("2.0000000000")


def test_g07_semester_scope_unresolved_semester_policy():
    att = [
        at("a1", "A", 20261, 6, "FF"),
        at("a2", "A", 20262, 6, "CC"),
        at("b", "B", 20262, 5, "AA"),
    ]
    sem = compute_gpa(
        att, scheme(), Policy(semester_repeat_policy_status="unresolved"), "semester", 20262
    )
    cum = compute_gpa(att, scheme(), Policy(semester_repeat_policy_status="unresolved"))
    assert sem.status == "unavailable" and cum.status == "available"


def test_g08_provisional_coefficients_never_give_complete_gpa():
    r = compute_gpa(G01, scheme("provisional"), V)
    assert r.status == "unavailable" and r.unavailable_reasons == [
        "unverified_grade_rule_affects_gpa"
    ]
    assert (
        r.partial_estimate["estimate"].value == D("2.9500000000")
        and "AA.coefficient" in r.partial_estimate["provisional_facts_used"]
    )


def test_threshold_exact_decimal_and_rounding_ambiguity():
    # 1.995 exactly: below 2.00 exactly, but 2.00 when displayed with half-up rounding
    att = [
        at("1", "A", 1, 1, "AA"),
        at("2", "B", 1, 1, "FF"),
        at("3", "C", 1, 2, "CC"),
    ]  # (4+0+4)/4 = 2.0
    r = compute_gpa(att, scheme(), V)
    assert meets_minimum(r, D("2.00"), V) == "satisfied"
    s = scheme()
    s["XX"] = GradeDef("XX", D("1.98"), "verified", "included", "verified")
    r2 = compute_gpa(
        [at("1", "A", 1, 1, "XX"), at("2", "B", 1, 1, "AA"), at("3", "C", 1, 2, "XX")], s, V
    )  # (1.98+4+3.96)/4 = 2.485
    assert (
        meets_minimum(r2, D("2.49"), Policy(rounding_status="provisional")) == "unresolved"
    )  # 2.485 < 2.49 but displays 2.49
    assert meets_minimum(r2, D("2.49"), V) == "outstanding"  # verified: exact value decides
    assert (
        meets_minimum(compute_gpa(G01 + [at("5", "E", 1, 5, "BI")], scheme(), V), D("2.00"), V)
        == "unresolved"
    )  # partial never satisfies
