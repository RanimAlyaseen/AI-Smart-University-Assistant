"""M5 rules without persistence: lifecycle, allowed actions and content validation (Blueprint 10).

Content documents are the import = edit = export format (openapi.yaml `ReferenceContent`),
passed here as plain dicts (`model_dump(mode="json")`).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

STATUSES = ("draft", "verified", "published", "archived")

# action -> (required current status, resulting status)
TRANSITIONS: dict[str, tuple[str, str]] = {
    "verify": ("draft", "verified"),
    "return_to_draft": ("verified", "draft"),
    "publish": ("verified", "published"),
    "archive": ("published", "archived"),
}

_CODE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")


def allowed_actions(status: str) -> list[str]:
    actions = {
        "draft": ["edit", "verify", "delete", "copy"],
        "verified": ["return_to_draft", "publish", "copy"],
        "published": ["archive", "copy"],
        "archived": ["copy"],
    }
    return actions[status]


def transition_allowed(action: str, status: str) -> bool:
    required, _ = TRANSITIONS[action]
    return status == required


@dataclass
class Report:
    errors: list[dict[str, str]] = field(default_factory=list)
    warnings: list[dict[str, str]] = field(default_factory=list)
    item_count: int = 0
    unresolved_items: int = 0
    provisional_items: int = 0

    def error(self, path: str, code: str, message: str) -> None:
        self.errors.append({"field": path, "code": code, "message": message})

    def warn(self, path: str, code: str, message: str) -> None:
        self.warnings.append({"field": path, "code": code, "message": message})

    def count_status(self, status: str | None) -> None:
        if status == "unresolved":
            self.unresolved_items += 1
        elif status == "provisional":
            self.provisional_items += 1

    def as_dict(self) -> dict[str, Any]:
        return {
            "valid": not self.errors,
            "errors": self.errors,
            "warnings": self.warnings,
            "unresolved_items": self.unresolved_items,
            "provisional_items": self.provisional_items,
        }

    def summary(self) -> dict[str, int]:
        return {
            "item_count": self.item_count,
            "unresolved_items": self.unresolved_items,
            "provisional_items": self.provisional_items,
        }


def validate_content(kind: str, content: dict[str, Any] | None) -> Report:
    """Referential checks and verification counts. Schema checks are done by the API models."""
    report = Report()
    if content is None:
        report.error("content", "missing", "The version has no content yet.")
        return report
    if content.get("kind") != kind:
        report.error("content.kind", "kind_mismatch", f"Content kind must be {kind}.")
        return report
    if kind == "grading_scheme":
        _validate_grading(content, report)
    elif kind == "curriculum":
        _validate_curriculum(content, report)
    else:
        _validate_regulation(content, report)
    return report


def _validate_grading(c: dict[str, Any], r: Report) -> None:
    p = c["policy"]
    for key in ("repeat_policy_status", "semester_repeat_policy_status", "rounding_status"):
        r.count_status(p.get(key))
    seen: set[str] = set()
    for i, g in enumerate(c["grades"]):
        path = f"content.grades[{i}]"
        r.item_count += 1
        code = g["letter_code"]
        if code in seen:
            r.error(f"{path}.letter_code", "duplicate", f"Grade {code} appears twice.")
        seen.add(code)
        coefficient, cstatus = g.get("coefficient"), g["coefficient_status"]
        if (coefficient is None) != (cstatus == "not_applicable"):
            r.error(
                f"{path}.coefficient_status",
                "status_mismatch",
                "Use not_applicable exactly when the coefficient is empty.",
            )
        if g["gpa_inclusion"] == "included" and coefficient is None:
            r.error(f"{path}.coefficient", "required", "An included grade needs a coefficient.")
        for fact in ("gpa_inclusion", "completion_classification", "earned_credit"):
            if g[fact] == "unresolved" and g[f"{fact}_status"] != "unresolved":
                r.error(
                    f"{path}.{fact}_status",
                    "status_mismatch",
                    "An unresolved value must have status unresolved.",
                )
        for status_key in (
            "coefficient_status",
            "gpa_inclusion_status",
            "completion_classification_status",
            "earned_credit_status",
        ):
            r.count_status(g[status_key])


def _validate_curriculum(c: dict[str, Any], r: Report) -> None:
    h = c["curriculum"]
    r.count_status(h["total_ects_status"])
    r.count_status(h["min_gpa_status"])
    codes: set[str] = set()
    for i, course in enumerate(c["courses"]):
        r.item_count += 1
        if course["course_code"] in codes:
            r.error(f"content.courses[{i}].course_code", "duplicate", "Course code appears twice.")
        codes.add(course["course_code"])
    groups: set[str] = set()
    for i, g in enumerate(c["elective_groups"]):
        path = f"content.elective_groups[{i}]"
        r.item_count += 1
        if not _CODE.match(g["group_code"]):
            r.error(f"{path}.group_code", "pattern", "Group codes use letters, digits, _ and -.")
        if g["group_code"] in groups:
            r.error(f"{path}.group_code", "duplicate", "Group code appears twice.")
        groups.add(g["group_code"])
        if g.get("required_ects") is None and g.get("required_course_count") is None:
            r.error(path, "required", "A group needs required_ects or required_course_count.")
        for j, cc in enumerate(g["course_codes"]):
            if cc not in codes:
                r.error(f"{path}.course_codes[{j}]", "unknown_course", f"{cc} is not a course.")
    req_codes: set[str] = set()
    for i, req in enumerate(c["requirements"]):
        path = f"content.requirements[{i}]"
        r.item_count += 1
        r.count_status(req["interpretation_status"])
        if not _CODE.match(req["requirement_code"]):
            r.error(f"{path}.requirement_code", "pattern", "Use letters, digits, _ and -.")
        if req["requirement_code"] in req_codes:
            r.error(f"{path}.requirement_code", "duplicate", "Requirement code appears twice.")
        req_codes.add(req["requirement_code"])
        rtype, course, group = (
            req["requirement_type"],
            req.get("course_code"),
            req.get("group_code"),
        )
        if rtype == "compulsory_course":
            if course is None or course not in codes:
                r.error(f"{path}.course_code", "unknown_course", "Name a course of this version.")
            if group is not None:
                r.error(f"{path}.group_code", "not_allowed", "A course requirement has no group.")
        elif rtype == "elective_group":
            if group is None or group not in groups:
                r.error(f"{path}.group_code", "unknown_group", "Name a group of this version.")
            if course is not None:
                r.error(f"{path}.course_code", "not_allowed", "A group requirement has no course.")
        elif course is not None or group is not None:
            r.error(path, "not_allowed", f"A {rtype} requirement has no course or group.")
    seen_eq: set[tuple[str, str]] = set()
    for i, e in enumerate(c.get("equivalencies") or []):
        path = f"content.equivalencies[{i}]"
        r.item_count += 1
        r.count_status(e["interpretation_status"])
        if e["to_course_code"] not in codes:
            r.error(f"{path}.to_course_code", "unknown_course", "The target must be a course.")
        pair = (e["from_course_code"], e["to_course_code"])
        if pair in seen_eq:
            r.error(path, "duplicate", "Equivalency appears twice.")
        seen_eq.add(pair)
    if not c["courses"]:
        r.warn("content.courses", "empty", "The curriculum has no courses.")


def _validate_regulation(c: dict[str, Any], r: Report) -> None:
    keys: set[str] = set()
    for i, s in enumerate(c["sections"]):
        r.item_count += 1
        if s["section_key"] in keys:
            r.error(f"content.sections[{i}].section_key", "duplicate", "Section key appears twice.")
        keys.add(s["section_key"])
    if not c["document"].get("is_controlling_text"):
        r.warn(
            "content.document.is_controlling_text",
            "translation",
            "This text is not the controlling text; the Turkish text prevails (BD-13).",
        )
