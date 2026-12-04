"""M5 persistence: academic periods, reference versions and their content (schema.sql M5)."""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

_PERIOD_COLS = (
    "id::text AS id, academic_year, term, start_date, end_date, dates_are_synthetic, "
    "row_version, start_year, term_order"
)
_VERSION_COLS = (
    "id::text AS id, kind, reference_key, version_label, status, is_synthetic, effective_from, "
    "effective_to, source_url, source_citation, verified_by_name, verification_evidence, "
    "verified_at, published_at, archived_at, supersedes_id::text AS supersedes_id, row_version"
)


def _rows(db: Session, sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    return [dict(r) for r in db.execute(text(sql), params or {}).mappings().all()]


def _row(db: Session, sql: str, params: dict[str, Any] | None = None) -> dict[str, Any] | None:
    r = db.execute(text(sql), params or {}).mappings().first()
    return dict(r) if r else None


# --- academic periods ----------------------------------------------------------------------


def list_periods(db: Session) -> list[dict[str, Any]]:
    return _rows(db, f"SELECT {_PERIOD_COLS} FROM academic_period ORDER BY start_year, term_order")


def get_period(db: Session, period_id: str) -> dict[str, Any] | None:
    return _row(db, f"SELECT {_PERIOD_COLS} FROM academic_period WHERE id = :id", {"id": period_id})


def find_period(db: Session, academic_year: str, term: str) -> dict[str, Any] | None:
    return _row(
        db,
        f"SELECT {_PERIOD_COLS} FROM academic_period WHERE academic_year = :y AND term = :t",
        {"y": academic_year, "t": term},
    )


def insert_period(db: Session, v: dict[str, Any]) -> str:
    return str(
        db.execute(
            text(
                "INSERT INTO academic_period (academic_year, term, start_date, end_date, "
                "dates_are_synthetic) VALUES (:academic_year, :term, :start_date, :end_date, "
                ":dates_are_synthetic) RETURNING id::text"
            ),
            v,
        ).scalar_one()
    )


def update_period(db: Session, period_id: str, expected: int, v: dict[str, Any]) -> None:
    db.execute(
        text(
            "UPDATE academic_period SET academic_year = :academic_year, term = :term, "
            "start_date = :start_date, end_date = :end_date, "
            "dates_are_synthetic = :dates_are_synthetic WHERE id = :id AND row_version = :v"
        ),
        {**v, "id": period_id, "v": expected},
    )


def current_period(db: Session, today: date) -> dict[str, Any] | None:
    """The period whose dates contain today, else the latest period that has started."""
    row = _row(
        db,
        f"SELECT {_PERIOD_COLS} FROM academic_period WHERE start_date <= :d AND end_date >= :d "
        "ORDER BY start_year DESC, term_order DESC LIMIT 1",
        {"d": today},
    )
    if row:
        return row
    return _row(
        db,
        f"SELECT {_PERIOD_COLS} FROM academic_period WHERE start_date IS NULL OR start_date <= :d "
        "ORDER BY start_year DESC, term_order DESC LIMIT 1",
        {"d": today},
    )


# --- reference versions -------------------------------------------------------------------


def list_versions(db: Session, kind: str | None, status: str | None) -> list[dict[str, Any]]:
    sql = f"SELECT {_VERSION_COLS} FROM reference_version WHERE 1 = 1"
    params: dict[str, Any] = {}
    if kind:
        sql += " AND kind = :kind"
        params["kind"] = kind
    if status:
        sql += " AND status = :status"
        params["status"] = status
    return _rows(db, sql + " ORDER BY kind, reference_key, created_at", params)


def get_version(db: Session, version_id: str) -> dict[str, Any] | None:
    return _row(
        db, f"SELECT {_VERSION_COLS} FROM reference_version WHERE id = :id", {"id": version_id}
    )


def version_exists(db: Session, kind: str, key: str, label: str) -> bool:
    return (
        db.execute(
            text(
                "SELECT 1 FROM reference_version WHERE kind = :k AND reference_key = :r "
                "AND version_label = :l"
            ),
            {"k": kind, "r": key, "l": label},
        ).first()
        is not None
    )


def insert_version(db: Session, m: dict[str, Any], created_by: str | None) -> str:
    return str(
        db.execute(
            text(
                "INSERT INTO reference_version (kind, reference_key, version_label, is_synthetic, "
                "effective_from, effective_to, source_url, source_citation, created_by) VALUES "
                "(:kind, :reference_key, :version_label, :is_synthetic, :effective_from, "
                ":effective_to, :source_url, :source_citation, :created_by) RETURNING id::text"
            ),
            {**m, "created_by": created_by},
        ).scalar_one()
    )


def update_metadata(db: Session, version_id: str, expected: int, m: dict[str, Any]) -> None:
    db.execute(
        text(
            "UPDATE reference_version SET version_label = :version_label, "
            "is_synthetic = :is_synthetic, effective_from = :effective_from, "
            "effective_to = :effective_to, source_url = :source_url, "
            "source_citation = :source_citation WHERE id = :id AND row_version = :v"
        ),
        {**m, "id": version_id, "v": expected},
    )


def delete_version(db: Session, version_id: str) -> None:
    db.execute(text("DELETE FROM reference_version WHERE id = :id"), {"id": version_id})


def set_verified(db: Session, version_id: str, actor: str, v: dict[str, Any]) -> None:
    db.execute(
        text(
            "UPDATE reference_version SET status = 'verified', verified_at = now(), "
            "verified_by = :actor, verified_by_name = :verified_by_name, "
            "verification_evidence = :verification_evidence, source_citation = :source_citation "
            "WHERE id = :id"
        ),
        {**v, "actor": actor, "id": version_id},
    )


def set_draft(db: Session, version_id: str) -> None:
    db.execute(
        text(
            "UPDATE reference_version SET status = 'draft', verified_at = NULL, "
            "verified_by = NULL, "
            "verified_by_name = NULL, verification_evidence = NULL WHERE id = :id"
        ),
        {"id": version_id},
    )


def lock_published_of_key(db: Session, kind: str, key: str) -> dict[str, Any] | None:
    return _row(
        db,
        "SELECT id::text AS id FROM reference_version WHERE kind = :k AND reference_key = :r "
        "AND status = 'published' FOR UPDATE",
        {"k": kind, "r": key},
    )


def set_archived(db: Session, version_id: str) -> None:
    db.execute(
        text(
            "UPDATE reference_version SET status = 'archived', archived_at = now() WHERE id = :id"
        ),
        {"id": version_id},
    )


def set_published(db: Session, version_id: str, actor: str, supersedes: str | None) -> None:
    db.execute(
        text(
            "UPDATE reference_version SET status = 'published', published_at = now(), "
            "published_by = :actor, supersedes_id = COALESCE(:sup, supersedes_id) WHERE id = :id"
        ),
        {"actor": actor, "sup": supersedes, "id": version_id},
    )


def bump_version(db: Session, version_id: str) -> None:
    """Touch the header so the trigger increments row_version (content replaced)."""
    db.execute(
        text("UPDATE reference_version SET row_version = row_version WHERE id = :id"),
        {"id": version_id},
    )


def current_row_version(db: Session, version_id: str) -> int:
    return int(
        db.execute(
            text("SELECT row_version FROM reference_version WHERE id = :id"), {"id": version_id}
        ).scalar_one()
    )


# --- content --------------------------------------------------------------------------------

_CONTENT_TABLES = (
    "course_equivalency",
    "curriculum_requirement",
    "elective_group_course",
    "elective_group",
    "curriculum_course",
    "curriculum",
    "grade_definition",
    "grading_policy",
    "regulation_section",
    "regulation_document",
)


def delete_content(db: Session, version_id: str) -> None:
    for table in _CONTENT_TABLES:
        db.execute(text(f"DELETE FROM {table} WHERE reference_version_id = :v"), {"v": version_id})


def insert_content(db: Session, vid: str, c: dict[str, Any]) -> None:
    """Write a content document (same mapping as docs/architecture/tools/seed_dev.py)."""
    kind = c["kind"]
    if kind == "grading_scheme":
        p = c["policy"]
        db.execute(
            text(
                "INSERT INTO grading_policy (reference_version_id, repeat_policy, "
                "repeat_policy_status, semester_repeat_policy, semester_repeat_policy_status, "
                "rounding_mode, rounding_decimals, rounding_status, source_ref) VALUES (:v, "
                ":repeat_policy, :repeat_policy_status, :semester_repeat_policy, "
                ":semester_repeat_policy_status, :rounding_mode, :rounding_decimals, "
                ":rounding_status, :source_ref)"
            ),
            {**p, "v": vid},
        )
        for g in c["grades"]:
            db.execute(
                text(
                    "INSERT INTO grade_definition (reference_version_id, letter_code, description, "
                    "coefficient, coefficient_status, gpa_inclusion, gpa_inclusion_status, "
                    "completion_classification, completion_classification_status, earned_credit, "
                    "earned_credit_status, source_ref) VALUES (:v, :letter_code, :description, "
                    ":coefficient, :coefficient_status, :gpa_inclusion, :gpa_inclusion_status, "
                    ":completion_classification, :completion_classification_status, "
                    ":earned_credit, :earned_credit_status, :source_ref)"
                ),
                {"description": None, **g, "v": vid},
            )
    elif kind == "curriculum":
        h = c["curriculum"]
        db.execute(
            text(
                "INSERT INTO curriculum (reference_version_id, program_code, program_name, "
                "language, cohort_label, required_total_ects, min_graduation_gpa, "
                "total_ects_status, min_gpa_status) VALUES (:v, :program_code, :program_name, "
                ":language, :cohort_label, :required_total_ects, :min_graduation_gpa, "
                ":total_ects_status, :min_gpa_status)"
            ),
            {**h, "v": vid},
        )
        for x in c["courses"]:
            db.execute(
                text(
                    "INSERT INTO curriculum_course (reference_version_id, course_code, title, "
                    "ects, "
                    "recommended_semester, course_type) VALUES (:v, :course_code, :title, :ects, "
                    ":recommended_semester, :course_type)"
                ),
                {"recommended_semester": None, **x, "v": vid},
            )
        group_ids: dict[str, str] = {}
        for g in c["elective_groups"]:
            gid = str(uuid.uuid4())
            group_ids[g["group_code"]] = gid
            db.execute(
                text(
                    "INSERT INTO elective_group (id, reference_version_id, group_code, name, "
                    "required_ects, required_course_count) VALUES (:id, :v, :group_code, :name, "
                    ":required_ects, :required_course_count)"
                ),
                {
                    "required_ects": None,
                    "required_course_count": None,
                    **{k: g[k] for k in g if k != "course_codes"},
                    "id": gid,
                    "v": vid,
                },
            )
            for code in g["course_codes"]:
                db.execute(
                    text(
                        "INSERT INTO elective_group_course (reference_version_id, "
                        "elective_group_id, course_code) VALUES (:v, :g, :c)"
                    ),
                    {"v": vid, "g": gid, "c": code},
                )
        for r in c["requirements"]:
            db.execute(
                text(
                    "INSERT INTO curriculum_requirement (reference_version_id, requirement_code, "
                    "requirement_type, course_code, elective_group_id, description, "
                    "evaluation_order, interpretation_status, source_ref) VALUES (:v, "
                    ":requirement_code, :requirement_type, :course_code, :gid, :description, "
                    ":evaluation_order, :interpretation_status, :source_ref)"
                ),
                {
                    "v": vid,
                    "requirement_code": r["requirement_code"],
                    "requirement_type": r["requirement_type"],
                    "course_code": r.get("course_code"),
                    "gid": group_ids.get(r.get("group_code") or ""),
                    "description": r["description"],
                    "evaluation_order": r.get("evaluation_order") or 100,
                    "interpretation_status": r["interpretation_status"],
                    "source_ref": r["source_ref"],
                },
            )
        for e in c.get("equivalencies") or []:
            db.execute(
                text(
                    "INSERT INTO course_equivalency (reference_version_id, from_course_code, "
                    "to_course_code, interpretation_status, source_ref) VALUES (:v, "
                    ":from_course_code, :to_course_code, :interpretation_status, :source_ref)"
                ),
                {**e, "v": vid},
            )
    else:
        d = c["document"]
        language = d["language"]
        db.execute(
            text(
                "INSERT INTO regulation_document (reference_version_id, title, language, "
                "document_url, effective_date, retrieved_at, is_controlling_text) VALUES (:v, "
                ":title, :language, :document_url, :effective_date, :retrieved_at, "
                ":is_controlling_text)"
            ),
            {
                "document_url": None,
                "effective_date": None,
                "retrieved_at": None,
                **d,
                "v": vid,
            },
        )
        config = "turkish" if language == "tr" else "english"
        for s in c["sections"]:
            db.execute(
                text(
                    "INSERT INTO regulation_section (reference_version_id, section_key, "
                    "article_no, "
                    "heading, page_ref, body, display_order, search_config) VALUES (:v, "
                    ":section_key, :article_no, :heading, :page_ref, :body, :display_order, "
                    "CAST(:cfg AS regconfig))"
                ),
                {
                    "article_no": None,
                    "heading": None,
                    "page_ref": None,
                    **s,
                    "v": vid,
                    "cfg": config,
                },
            )


def _num(value: Any) -> float | None:
    return None if value is None else float(value)


def read_content(db: Session, vid: str, kind: str) -> dict[str, Any] | None:
    """Export the stored content document, or None when the draft has no content yet."""
    if kind == "grading_scheme":
        policy = _row(
            db,
            "SELECT repeat_policy, repeat_policy_status, semester_repeat_policy, "
            "semester_repeat_policy_status, rounding_mode, rounding_decimals, rounding_status, "
            "source_ref FROM grading_policy WHERE reference_version_id = :v",
            {"v": vid},
        )
        if policy is None:
            return None
        grades = _rows(
            db,
            "SELECT letter_code, description, coefficient, coefficient_status, gpa_inclusion, "
            "gpa_inclusion_status, completion_classification, completion_classification_status, "
            "earned_credit, earned_credit_status, source_ref FROM grade_definition "
            "WHERE reference_version_id = :v ORDER BY coefficient DESC NULLS LAST, letter_code",
            {"v": vid},
        )
        for g in grades:
            g["coefficient"] = _num(g["coefficient"])
        return {"kind": kind, "policy": policy, "grades": grades}
    if kind == "curriculum":
        header = _row(
            db,
            "SELECT program_code, program_name, language, cohort_label, required_total_ects, "
            "total_ects_status, min_graduation_gpa, min_gpa_status FROM curriculum "
            "WHERE reference_version_id = :v",
            {"v": vid},
        )
        if header is None:
            return None
        header["required_total_ects"] = _num(header["required_total_ects"])
        header["min_graduation_gpa"] = _num(header["min_graduation_gpa"])
        courses = _rows(
            db,
            "SELECT course_code, title, ects, recommended_semester, course_type "
            "FROM curriculum_course WHERE reference_version_id = :v "
            "ORDER BY recommended_semester NULLS LAST, course_code",
            {"v": vid},
        )
        for x in courses:
            x["ects"] = _num(x["ects"])
        groups = _rows(
            db,
            "SELECT g.group_code, g.name, g.required_ects, g.required_course_count, "
            "COALESCE(array_agg(gc.course_code ORDER BY gc.course_code) "
            "FILTER (WHERE gc.course_code IS NOT NULL), '{}') AS course_codes "
            "FROM elective_group g LEFT JOIN elective_group_course gc "
            "ON gc.elective_group_id = g.id WHERE g.reference_version_id = :v "
            "GROUP BY g.id ORDER BY g.group_code",
            {"v": vid},
        )
        for g in groups:
            g["required_ects"] = _num(g["required_ects"])
            g["course_codes"] = list(g["course_codes"])
        requirements = _rows(
            db,
            "SELECT r.requirement_code, r.requirement_type, r.course_code, g.group_code, "
            "r.description, r.evaluation_order, r.interpretation_status, r.source_ref "
            "FROM curriculum_requirement r LEFT JOIN elective_group g "
            "ON g.id = r.elective_group_id WHERE r.reference_version_id = :v "
            "ORDER BY r.evaluation_order, r.requirement_code",
            {"v": vid},
        )
        equivalencies = _rows(
            db,
            "SELECT from_course_code, to_course_code, interpretation_status, source_ref "
            "FROM course_equivalency WHERE reference_version_id = :v "
            "ORDER BY from_course_code, to_course_code",
            {"v": vid},
        )
        return {
            "kind": kind,
            "curriculum": header,
            "courses": courses,
            "elective_groups": groups,
            "requirements": requirements,
            "equivalencies": equivalencies,
        }
    document = _row(
        db,
        "SELECT title, language, document_url, effective_date, retrieved_at, is_controlling_text "
        "FROM regulation_document WHERE reference_version_id = :v",
        {"v": vid},
    )
    if document is None:
        return None
    sections = _rows(
        db,
        "SELECT section_key, article_no, heading, page_ref, body, display_order "
        "FROM regulation_section WHERE reference_version_id = :v "
        "ORDER BY display_order, section_key",
        {"v": vid},
    )
    return {"kind": kind, "document": document, "sections": sections}


# --- consumer reads (published data only) ------------------------------------------------


def published_curricula(db: Session) -> list[dict[str, Any]]:
    return _rows(
        db,
        f"SELECT {_VERSION_COLS.replace('id::text AS id', 'v.id::text AS id')}, c.program_code, "
        "c.program_name, c.language, c.cohort_label, c.required_total_ects, c.min_graduation_gpa "
        "FROM reference_version v JOIN curriculum c ON c.reference_version_id = v.id "
        "WHERE v.status = 'published' ORDER BY c.program_code, v.version_label",
    )


def curriculum_summary(db: Session, version_id: str) -> dict[str, Any] | None:
    return _row(
        db,
        "SELECT v.id::text AS id, v.kind, v.reference_key, v.version_label, v.status, "
        "v.is_synthetic, c.program_code, c.program_name, c.language, c.cohort_label, "
        "c.required_total_ects, c.min_graduation_gpa, c.total_ects_status, c.min_gpa_status "
        "FROM reference_version v JOIN curriculum c ON c.reference_version_id = v.id "
        "WHERE v.id = :id",
        {"id": version_id},
    )


def curriculum_courses(db: Session, version_id: str, q: str | None) -> list[dict[str, Any]]:
    sql = (
        "SELECT c.course_code, c.title, c.ects, c.recommended_semester, c.course_type, "
        "COALESCE(array_agg(g.group_code ORDER BY g.group_code) "
        "FILTER (WHERE g.group_code IS NOT NULL), '{}') AS elective_group_codes "
        "FROM curriculum_course c LEFT JOIN elective_group_course gc "
        "ON gc.reference_version_id = c.reference_version_id AND gc.course_code = c.course_code "
        "LEFT JOIN elective_group g ON g.id = gc.elective_group_id "
        "WHERE c.reference_version_id = :v"
    )
    params: dict[str, Any] = {"v": version_id}
    if q:
        sql += " AND (c.course_code ILIKE :q OR c.title ILIKE :q)"
        params["q"] = f"%{q}%"
    sql += " GROUP BY c.id ORDER BY c.recommended_semester NULLS LAST, c.course_code"
    return _rows(db, sql, params)


def published_grading_scheme_id(db: Session) -> str | None:
    row = _row(
        db,
        "SELECT id::text AS id FROM reference_version WHERE kind = 'grading_scheme' "
        "AND status = 'published' ORDER BY published_at DESC LIMIT 1",
    )
    return row["id"] if row else None


def applicable_regulations(db: Session, as_of: date, language: str) -> list[dict[str, Any]]:
    return _rows(
        db,
        "SELECT v.id::text AS reference_version_id, v.reference_key, v.version_label, v.status, "
        "v.is_synthetic, v.source_url, d.title AS document_title, d.language, d.document_url "
        "FROM reference_version v JOIN regulation_document d ON d.reference_version_id = v.id "
        "WHERE v.kind = 'regulation' AND v.status = 'published' AND d.language = :lang "
        "AND (v.effective_from IS NULL OR v.effective_from <= :d) "
        "AND (v.effective_to IS NULL OR v.effective_to >= :d) ORDER BY v.reference_key",
        {"lang": language, "d": as_of},
    )
