"""M6 Academic Calculation (Blueprint 6.1, 6.3; ADR-011; PA-03, PA-04, PA-12, PA-17, PA-18).

Adapts stored data to the ported executable specifications in `domain/` and maps their results
to the OpenAPI shapes. No rule is decided here: GPA and graduation logic live in the domain
engines, which are verbatim ports of reference_impl. Reads only M2, M3 and M5 public interfaces.
Rewritten from the PR #3 version (simple average without fact statuses, contrary to PA-03).
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.core.http_contract import not_found, validation_failed
from app.modules.calculation.domain import gpa as G
from app.modules.calculation.domain import graduation as R
from app.modules.profile.public import get_pinned_curriculum_version_id
from app.modules.records.public import list_attempts_for_calculation, list_completion_records
from app.modules.reference.public import (
    current_grading_scheme,
    get_academic_period,
    get_curriculum,
    get_curriculum_content,
)

ADVISORY = {
    "is_advisory": True,
    "notice": "Advisory estimate. Not an official university record or decision.",
}
COURSE_TYPES = ("compulsory_course", "elective_group")


def _d(value: Any) -> Decimal:
    return Decimal(str(value))


def _order(row: dict[str, Any]) -> int:
    return int(row["start_year"]) * 10 + int(row["term_order"])


# --- adapters: stored data -> engine inputs ------------------------------------------------


def _scheme(view: dict[str, Any] | None) -> tuple[dict[str, G.GradeDef] | None, G.Policy | None]:
    if view is None:
        return None, None
    grades = {
        g["letter_code"]: G.GradeDef(
            code=g["letter_code"],
            coefficient=None if g["coefficient"] is None else _d(g["coefficient"]),
            coefficient_status=g["coefficient_status"],
            gpa_inclusion=g["gpa_inclusion"],
            gpa_inclusion_status=g["gpa_inclusion_status"],
            completion=g["completion_classification"],
            completion_status=g["completion_classification_status"],
            earned_credit=g["earned_credit"],
            earned_credit_status=g["earned_credit_status"],
        )
        for g in view["grades"]
    }
    p = view["policy"]
    policy = G.Policy(
        repeat_policy_status=p["repeat_policy_status"],
        semester_repeat_policy_status=p["semester_repeat_policy_status"],
        rounding_mode=p["rounding_mode"],
        rounding_decimals=int(p["rounding_decimals"]),
        rounding_status=p["rounding_status"],
    )
    return grades, policy


def _attempts(rows: list[dict[str, Any]]) -> list[G.Attempt]:
    return [
        G.Attempt(
            attempt_id=r["id"],
            course_code=r["course_code"],
            period_order=_order(r),
            ects=_d(r["ects"]),
            letter=r["letter_grade"] if r["grade_state"] == "graded" else None,
        )
        for r in rows
    ]


# --- GPA ----------------------------------------------------------------------------------


def _gpa_value(v: G.GpaValue) -> dict[str, Any]:
    return {
        "value": str(v.value),
        "display": v.display,
        "weighted_points": float(v.weighted_points),
        "gpa_ects": float(v.gpa_ects),
    }


def _excluded(pairs: list[tuple[str, str]], by_id: dict[str, dict[str, Any]]) -> list[dict]:
    out = []
    for attempt_id, reason in pairs:
        row = by_id[attempt_id]
        out.append(
            {
                "attempt_id": attempt_id,
                "course_code": row["course_code"],
                "letter_grade": row["letter_grade"],
                "reason": reason,
            }
        )
    return out


def _gpa_view(
    result: G.GpaResult,
    rows: list[dict[str, Any]],
    scope: str,
    period_id: str | None,
    stamp: dict[str, Any] | None,
) -> dict[str, Any]:
    by_id = {r["id"]: r for r in rows}
    provisional = list(result.provisional_policies)
    view: dict[str, Any] = {
        "scope": scope,
        "academic_period_id": period_id,
        "status": result.status,
        "gpa": _gpa_value(result.gpa) if result.gpa is not None else None,
        "unavailable_reasons": list(result.unavailable_reasons),
        "excluded_attempts": _excluded(result.excluded_attempts, by_id),
        "provisional_policies": provisional,
        "grading_scheme": stamp,
        "advisory": ADVISORY,
    }
    if result.partial_estimate is not None:
        pe = result.partial_estimate
        view["partial_estimate"] = {
            "estimate": _gpa_value(pe["estimate"]),
            "excluded_attempts": _excluded(pe["excluded_attempts"], by_id),
            "provisional_facts_used": list(pe["provisional_facts_used"]),
            "warning": pe["warning"],
            "is_complete": False,
        }
    return view


def _compute(
    db: Session, student_id: str, scope: str, period_order: int | None
) -> tuple[G.GpaResult, list[dict[str, Any]], dict[str, Any] | None, G.Policy | None]:
    view = current_grading_scheme(db)
    scheme, policy = _scheme(view)
    rows = list_attempts_for_calculation(db, student_id)
    result = G.compute_gpa(_attempts(rows), scheme, policy, scope, period_order)
    return result, rows, (view["reference"] if view else None), policy


def get_gpa(db: Session, student_id: str, scope: str, period_id: str | None) -> dict[str, Any]:
    period_order = None
    if scope == "semester":
        if period_id is None:
            raise validation_failed(
                "query.periodId", "required", "periodId is required when scope = semester."
            )
        period = get_academic_period(db, period_id)
        if period is None:
            raise not_found("No academic period with this id.")
        period_order = _order(period)
    else:
        period_id = None
    result, rows, stamp, _ = _compute(db, student_id, scope, period_order)
    return _gpa_view(result, rows, scope, period_id, stamp)


def cumulative_gpa(db: Session, student_id: str) -> dict[str, Any]:
    return get_gpa(db, student_id, "cumulative", None)


# --- graduation ----------------------------------------------------------------------------


def _fact(value: str, status: str, good: set[str], bad: set[str]) -> str:
    """certain-good / certain-bad / unresolved from a classified fact and its status."""
    if status != "verified" or value == "unresolved":
        return "unresolved"
    if value in good:
        return "good"
    if value in bad:
        return "bad"
    return "unresolved"


def _outcomes(
    attempts: list[G.Attempt], scheme: dict[str, G.GradeDef], policy: G.Policy
) -> tuple[list[R.CourseOutcome], dict[str, str]]:
    """Blueprint 6.3 step 2: one outcome per course from its counting (latest graded) attempt.
    Returns the outcomes and, per course, a short description of the evidence."""
    by_course: dict[str, list[G.Attempt]] = {}
    for a in attempts:
        if a.letter is not None:
            by_course.setdefault(a.course_code, []).append(a)
    outcomes, evidence = [], {}
    for code, atts in sorted(by_course.items()):
        atts.sort(key=lambda x: x.period_order)
        latest = atts[-1]
        ambiguous_repeat = len(atts) > 1 and policy.repeat_policy_status != G.VERIFIED
        g = scheme.get(latest.letter or "")
        if g is None:
            completion, credit = "unresolved", "unresolved"
        else:
            c = _fact(
                g.completion,
                g.completion_status,
                {"passed", "exempt"},
                {"failed", "withdrawn", "in_progress"},
            )
            completion = {"good": "completed", "bad": "not_completed"}.get(c, "unresolved")
            e = _fact(g.earned_credit, g.earned_credit_status, {"eligible"}, {"not_eligible"})
            credit = {"good": "eligible", "bad": "not_eligible"}.get(e, "unresolved")
        if ambiguous_repeat:  # which attempt counts is itself an open fact
            completion = "unresolved"
        outcomes.append(R.CourseOutcome(code, completion, latest.ects, credit))
        evidence[code] = f"{code} ({latest.letter})"
    return outcomes, evidence


def _curriculum(version_id: str, content: dict[str, Any]) -> R.Curriculum:
    groups = {g["group_code"]: g for g in content["elective_groups"]}
    reqs = []
    for r in content["requirements"]:
        group = groups.get(r.get("group_code") or "")
        reqs.append(
            R.Requirement(
                code=r["requirement_code"],
                type=r["requirement_type"],
                course_code=r.get("course_code"),
                group_courses=tuple(group["course_codes"]) if group else (),
                required_count=group["required_course_count"] if group else None,
                required_ects=(
                    _d(group["required_ects"])
                    if group and group["required_ects"] is not None
                    else None
                ),
                order=r["evaluation_order"] if r.get("evaluation_order") is not None else 100,
                interpretation_status=r["interpretation_status"],
            )
        )
    header = content["curriculum"]
    return R.Curriculum(
        version_id=version_id,
        courses={c["course_code"]: _d(c["ects"]) for c in content["courses"]},
        requirements=tuple(reqs),
        equivalencies=tuple(
            (e["from_course_code"], e["to_course_code"], e["interpretation_status"])
            for e in content.get("equivalencies") or []
        ),
        required_total_ects=_d(header["required_total_ects"]),
        total_ects_status=header["total_ects_status"],
    )


def _fmt(value: Decimal) -> str:
    return format(value.normalize(), "f")


def _unavailable(
    reason: str, gpa_status: str, curriculum: dict | None, scheme: dict | None
) -> dict[str, Any]:
    return {
        "status": "unavailable",
        "unavailable_reason": reason,
        "credit_progress": None,
        "cumulative_gpa_status": gpa_status,
        "requirements": [],
        "ignored_completion_records": [],
        "outstanding_count": 0,
        "unresolved_count": 0,
        "curriculum": curriculum,
        "grading_scheme": scheme,
        "advisory": ADVISORY,
    }


def _min_gpa(
    gpa: G.GpaResult, header: dict[str, Any], policy: G.Policy
) -> tuple[str, str | None, Decimal]:
    minimum = _d(header["min_graduation_gpa"])
    check = G.meets_minimum(gpa, minimum, policy)
    reason = None
    if check == "unresolved":
        reason = "complete_gpa_required" if gpa.gpa is None else "rounding_may_affect_threshold"
    if check == "satisfied" and header["min_gpa_status"] != "verified":
        check, reason = "unresolved", "requirement_not_verified"
    return check, reason, minimum


def graduation_assessment(db: Session, student_id: str) -> dict[str, Any]:
    scheme_view = current_grading_scheme(db)
    scheme_stamp = scheme_view["reference"] if scheme_view else None
    gpa, rows, _, policy = _compute(db, student_id, "cumulative", None)
    version_id = get_pinned_curriculum_version_id(db, student_id)
    if version_id is None:
        return _unavailable("no_curriculum_selected", gpa.status, None, scheme_stamp)
    summary = get_curriculum(db, version_id)
    content = get_curriculum_content(db, version_id) if summary else None
    if summary is None or content is None:
        return _unavailable("curriculum_not_available", gpa.status, None, scheme_stamp)
    cur_stamp = summary["reference"]
    scheme, _ = _scheme(scheme_view)
    if scheme is None or policy is None:
        return _unavailable("no_published_grading_scheme", gpa.status, cur_stamp, None)

    curriculum = _curriculum(version_id, content)
    outcomes, evidence = _outcomes(_attempts(rows), scheme, policy)
    requirement_codes = {r.code for r in curriculum.requirements}
    completions, ignored = [], []
    for c in list_completion_records(db, student_id):
        if c["curriculum_version_id"] != version_id:
            reason = "declared_for_other_curriculum_version"
        elif c["requirement_code"] not in requirement_codes:
            reason = "requirement_not_in_curriculum"
        else:
            completions.append(
                R.CompletionRecord(c["requirement_code"], c["curriculum_version_id"], c["status"])
            )
            continue
        ignored.append(
            {
                "completion_record_id": c["id"],
                "requirement_code": c["requirement_code"],
                "reason": reason,
            }
        )
    completion_status = {c.requirement_code: c.status for c in completions}

    gpa_check, gpa_reason, minimum = _min_gpa(gpa, content["curriculum"], policy)
    result = R.assess(curriculum, outcomes, completions, gpa_check)

    items: list[dict[str, Any]] = []
    eligible, unresolved = result.eligible_completed_ects, result.unresolved_ects
    required = curriculum.required_total_ects
    total_status, _ = result.requirements["TOTAL_ECTS"]
    achieved = f"{_fmt(eligible)} ECTS"
    if unresolved:
        achieved += f" ({_fmt(unresolved)} ECTS unresolved)"
    items.append(
        {
            "requirement_code": "TOTAL_ECTS",
            "requirement_type": "total_ects",
            "description": "Minimum total ECTS",
            "status": total_status,
            "required": f"{_fmt(required)} ECTS",
            "achieved": achieved,
            "evidence_origin": "derived",
            "reason": None,
            "allocated_course_codes": [],
        }
    )
    items.append(
        {
            "requirement_code": "MIN_GPA",
            "requirement_type": "min_gpa",
            "description": "Minimum cumulative GPA",
            "status": gpa_check,
            "required": f"{minimum:.2f}",
            "achieved": gpa.gpa.display if gpa.gpa is not None else None,
            "evidence_origin": "derived",
            "reason": gpa_reason,
            "allocated_course_codes": [],
        }
    )
    descriptions = {r["requirement_code"]: r["description"] for r in content["requirements"]}
    for req in sorted(curriculum.requirements, key=lambda r: (r.order, r.code)):
        status, reason = result.requirements[req.code]
        codes = list(result.allocated_course_codes.get(req.code, []))
        if req.type in COURSE_TYPES:
            if req.type == "compulsory_course":
                required_text = req.course_code
            elif req.required_count is not None:
                n = req.required_count
                required_text = f"{n} course" + ("" if n == 1 else "s")
            else:
                required_text = f"{_fmt(req.required_ects or Decimal(0))} ECTS"
            done = [evidence.get(c, c) for c in codes]
            items.append(
                {
                    "requirement_code": req.code,
                    "requirement_type": req.type,
                    "description": descriptions[req.code],
                    "status": status,
                    "required": required_text,
                    "achieved": ", ".join(done) if done else None,
                    "evidence_origin": "derived",
                    "reason": reason,
                    "allocated_course_codes": codes,
                }
            )
        else:
            recorded = completion_status.get(req.code)
            items.append(
                {
                    "requirement_code": req.code,
                    "requirement_type": req.type,
                    "description": descriptions[req.code],
                    "status": status,
                    "required": None,
                    "achieved": None,
                    "evidence_origin": "student_entered" if recorded else None,
                    "reason": reason
                    or (f"Recorded as {recorded.replace('_', ' ')}" if recorded else None),
                    "allocated_course_codes": [],
                }
            )
    percent = float(min(Decimal(100), eligible * 100 / required).quantize(Decimal("0.1")))
    return {
        "status": result.status,
        "unavailable_reason": None,
        "credit_progress": {
            "eligible_completed_ects": float(eligible),
            "unresolved_ects": float(unresolved),
            "required_ects": float(required),
            "percent": percent,
            "outstanding_ects": float(max(Decimal(0), required - eligible)),
        },
        "cumulative_gpa_status": gpa.status,
        "requirements": items,
        "ignored_completion_records": ignored,
        "outstanding_count": sum(1 for i in items if i["status"] == "outstanding"),
        "unresolved_count": sum(1 for i in items if i["status"] == "unresolved"),
        "curriculum": cur_stamp,
        "grading_scheme": scheme_stamp,
        "advisory": ADVISORY,
    }
