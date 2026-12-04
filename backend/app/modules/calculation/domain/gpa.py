# Ported verbatim from docs/architecture/reference_impl/sua_domain/gpa.py (architect's executable
# specification, golden tests in tests/unit). Only formatting was changed. Do not edit the rules
# here without changing the specification.
"""GPA engine - executable specification V0.2 (Blueprint 6.1, ADR-011, PA-03).

Rules
* Each grade code has four facts, each with its own verification status: coefficient, GPA inclusion,
  completion classification, earned-credit eligibility. Only coefficient and GPA inclusion affect the GPA.
* COMPLETE GPA (status "available") only if every fact and policy that affects it is VERIFIED.
* Otherwise status "unavailable", gpa None, and a separate PARTIAL ESTIMATE may be returned. The estimate
  uses verified and provisional facts, never unresolved or unknown ones, lists every exclusion, and is never
  used for graduation.
* Exact Decimal arithmetic. `value` keeps 10 decimal places (ROUND_HALF_EVEN on the 10th place only to
  represent the quotient); `display` applies the configured rounding policy and is for display only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal

VERIFIED, PROVISIONAL, UNRESOLVED = "verified", "provisional", "unresolved"
Q10 = Decimal("0.0000000001")


@dataclass(frozen=True)
class GradeDef:
    code: str
    coefficient: Decimal | None
    coefficient_status: str  # verified | provisional | unresolved | not_applicable
    gpa_inclusion: str  # included | excluded | unresolved
    gpa_inclusion_status: str
    completion: str = "passed"  # completion classification (used by graduation)
    completion_status: str = VERIFIED
    earned_credit: str = "eligible"
    earned_credit_status: str = VERIFIED


@dataclass(frozen=True)
class Policy:
    repeat_policy_status: str = VERIFIED
    semester_repeat_policy_status: str = VERIFIED
    rounding_mode: str = "half_up"
    rounding_decimals: int = 2
    rounding_status: str = VERIFIED


@dataclass(frozen=True)
class Attempt:
    attempt_id: str
    course_code: str
    period_order: int  # (start_year*10 + term_order); later periods have larger values
    ects: Decimal
    letter: str | None  # None = pending


@dataclass
class GpaValue:
    value: Decimal
    display: str
    weighted_points: Decimal
    gpa_ects: Decimal


@dataclass
class GpaResult:
    status: str  # available | unavailable
    gpa: GpaValue | None
    unavailable_reasons: list[str]
    partial_estimate: (
        dict | None
    )  # {"estimate": GpaValue, "excluded_attempts": [...], "provisional_facts_used": [...]}
    excluded_attempts: list[tuple[str, str]]  # (attempt_id, reason)
    provisional_policies: list[str] = field(default_factory=list)


def _round(v: Decimal, p: Policy) -> str:
    mode = {"half_up": ROUND_HALF_UP, "half_even": ROUND_HALF_EVEN, "truncate": ROUND_DOWN}[
        p.rounding_mode
    ]
    return str(v.quantize(Decimal(1).scaleb(-p.rounding_decimals), rounding=mode))


def _value(points: Decimal, ects: Decimal, p: Policy) -> GpaValue:
    v = (points / ects).quantize(Q10, rounding=ROUND_HALF_EVEN)
    return GpaValue(v, _round(v, p), points, ects)


def compute_gpa(
    attempts: list[Attempt],
    scheme: dict[str, GradeDef] | None,
    policy: Policy | None,
    scope: str = "cumulative",
    period_order: int | None = None,
) -> GpaResult:
    if scheme is None or policy is None:
        return GpaResult("unavailable", None, ["no_published_grading_scheme"], None, [])
    excluded: list[tuple[str, str]] = []
    blocks: set[str] = set()
    # per attempt: (attempt, certainty) where certainty in {"verified", "provisional"} for estimate use
    counted: list[tuple[Attempt, GradeDef, str]] = []
    provisional_used: set[str] = set()

    by_course: dict[str, list[Attempt]] = {}
    for a in attempts:
        if a.letter is None:
            excluded.append((a.attempt_id, "grade_pending"))
            continue
        by_course.setdefault(a.course_code, []).append(a)

    for code, atts in sorted(by_course.items()):
        atts.sort(key=lambda x: x.period_order)
        if scope == "cumulative":
            chosen = [atts[-1]]
            for older in atts[:-1]:
                excluded.append((older.attempt_id, "superseded_by_later_attempt"))
            repeat_cert = VERIFIED if len(atts) == 1 else policy.repeat_policy_status
            if repeat_cert != VERIFIED:
                blocks.add("unverified_repeat_policy_affects_gpa")
                if repeat_cert == UNRESOLVED:  # cannot even estimate which attempt counts
                    for a in chosen:
                        excluded.append((a.attempt_id, "repeat_policy_unresolved"))
                    continue
                provisional_used.add("repeat_policy")
        else:  # semester: attempts of one period, each counted as received (AR-10)
            chosen = [a for a in atts if a.period_order == period_order]
            if not chosen:
                continue
            if any(a.period_order < period_order for a in atts):
                if policy.semester_repeat_policy_status != VERIFIED:
                    blocks.add("unverified_repeat_policy_affects_gpa")
                    if policy.semester_repeat_policy_status == UNRESOLVED:
                        for a in chosen:
                            excluded.append((a.attempt_id, "repeat_policy_unresolved"))
                        continue
                    provisional_used.add("semester_repeat_policy")
        for a in chosen:
            g = scheme.get(a.letter)
            if g is None:
                blocks.add("unresolved_grade_affects_gpa")
                excluded.append((a.attempt_id, "grade_code_unknown"))
                continue
            if g.gpa_inclusion == "unresolved" or g.gpa_inclusion_status == UNRESOLVED:
                blocks.add("unresolved_grade_affects_gpa")
                excluded.append((a.attempt_id, "gpa_inclusion_unresolved"))
                continue
            if g.gpa_inclusion_status == PROVISIONAL:
                blocks.add("unverified_grade_rule_affects_gpa")
                provisional_used.add(f"{g.code}.gpa_inclusion")
            if g.gpa_inclusion == "excluded":
                excluded.append((a.attempt_id, "excluded_by_rule"))
                continue
            if g.coefficient is None or g.coefficient_status == UNRESOLVED:
                blocks.add("unresolved_grade_affects_gpa")
                excluded.append((a.attempt_id, "coefficient_unresolved"))
                continue
            if g.coefficient_status == PROVISIONAL:
                blocks.add("unverified_grade_rule_affects_gpa")
                provisional_used.add(f"{g.code}.coefficient")
            counted.append((a, g, "x"))

    points = sum((a.ects * g.coefficient for a, g, _ in counted), Decimal(0))
    ects = sum((a.ects for a, _, _ in counted), Decimal(0))
    prov_policies = ["rounding"] if policy.rounding_status != VERIFIED else []
    if not blocks:
        if ects == 0:
            return GpaResult(
                "unavailable", None, ["no_eligible_credits"], None, excluded, prov_policies
            )
        return GpaResult(
            "available", _value(points, ects, policy), [], None, excluded, prov_policies
        )
    partial = None
    if ects > 0:
        partial = {
            "estimate": _value(points, ects, policy),
            "excluded_attempts": list(excluded),
            "provisional_facts_used": sorted(provisional_used),
            "warning": "Partial estimate only. Not a complete GPA and never used for graduation assessment.",
        }
    return GpaResult("unavailable", None, sorted(blocks), partial, excluded, prov_policies)


def meets_minimum(gpa: GpaResult, minimum: Decimal, policy: Policy) -> str:
    """Graduation threshold check (PA-03). Returns satisfied | outstanding | unresolved.
    Only a complete GPA can satisfy it. The exact value is compared; display rounding never decides,
    but if rounding is not verified and rounding could flip the outcome, the result is unresolved."""
    if gpa.status != "available" or gpa.gpa is None:
        return "unresolved"
    exact_ok = gpa.gpa.value >= minimum
    rounded_ok = Decimal(_round(gpa.gpa.value, policy)) >= minimum
    if exact_ok != rounded_ok and policy.rounding_status != VERIFIED:
        return "unresolved"
    return "satisfied" if exact_ok else "outstanding"
