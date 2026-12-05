"""Administrator command line (Blueprint 6.4, 11; ADR-021).

    python -m app.cli create-user --email E --role student|admin  (password: SUA_PASSWORD or prompt)
    python -m app.cli reset-password --email E                     (unlocks and revokes sessions)
    python -m app.cli disable-user --email E
    python -m app.cli seed --profile dev [--root PATH]             (APP_ENV=development only)
    python -m app.cli purge-events                                  (30-day retention, NFR-07)

Accounts are created only here: there is no self-registration endpoint. Passwords are never
taken from command-line arguments (they would end up in shell history).

The dev seed follows docs/architecture/tools/seed_dev.py: every reference import document is
loaded as a draft through M5, marked verified with the label "DEV SEED - NOT HUMAN VERIFIED"
and published; then the SYNTHETIC demo students are loaded. Real verification is a human
action through the admin API, so the seed refuses to run unless APP_ENV=development.
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import sys
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_engine

DEV_LABEL = "DEV SEED - NOT HUMAN VERIFIED"
DEFAULT_ROOT = Path(__file__).resolve().parents[2] / "docs" / "architecture"


def _password(confirm: bool = True) -> str:
    value = os.environ.get("SUA_PASSWORD")
    if value:
        return value
    first = getpass.getpass("Password: ")
    if confirm and getpass.getpass("Repeat password: ") != first:
        raise SystemExit("passwords do not match")
    return first


def _session() -> Session:
    return Session(get_engine())


def create_user(email: str, role: str, real: bool) -> None:
    from app.modules.identity.service import create_user as create

    with _session() as db, db.begin():
        user_id = create(db, email, _password(), role, is_synthetic=not real)
    print(f"created {role} {user_id}")


def reset_password(email: str) -> None:
    from app.modules.identity.service import reset_password as reset

    with _session() as db, db.begin():
        revoked = reset(db, email, _password())
    print(f"password reset; {revoked} session(s) revoked")


def disable_user(email: str) -> None:
    from app.modules.identity.service import disable_user as disable

    with _session() as db, db.begin():
        revoked = disable(db, email)
    print(f"account disabled; {revoked} session(s) revoked")


def purge_events() -> None:
    from app.modules.audit.service import purge_old_events

    with _session() as db, db.begin():
        print(f"deleted {purge_old_events(db)} security event(s) older than the retention period")


# --- dev seed ----------------------------------------------------------------------------


def _load_reference(db: Session, doc: dict[str, Any]) -> dict[str, Any]:
    from app.modules.reference import service as m5

    version = m5.create_version(db, None, doc["metadata"], doc["content"])  # type: ignore[arg-type]
    version = m5.transition(
        db,
        None,  # type: ignore[arg-type]
        str(version["id"]),
        version["row_version"],
        "verify",
        {
            "verified_by_name": DEV_LABEL,
            "verification_evidence": "dev seed",
            "source_citation": doc["metadata"].get("source_citation") or "dev seed",
        },
    )
    version = m5.transition(
        db,
        None,
        str(version["id"]),
        version["row_version"],
        "publish",  # type: ignore[arg-type]
    )
    return version


def _students(db: Session, seed: dict[str, Any], password: str | None) -> dict[str, int]:
    from app.modules.identity.service import create_user as create

    q = lambda sql, **p: db.execute(text(sql), p)  # noqa: E731
    periods: dict[str, str] = {}
    for p in seed["academic_periods"]:
        periods[p["key"]] = q(
            "INSERT INTO academic_period (academic_year, term, start_date, end_date, "
            "dates_are_synthetic) VALUES (:y, :t, :s, :e, :syn) ON CONFLICT (academic_year, term) "
            "DO UPDATE SET start_date = EXCLUDED.start_date RETURNING id::text",
            y=p["academic_year"],
            t=p["term"],
            s=p["start_date"],
            e=p["end_date"],
            syn=p["dates_are_synthetic"],
        ).scalar_one()
    order = {k: i for i, k in enumerate(periods)}
    n = {"students": 0, "courses": 0, "attempts": 0, "slots": 0, "completions": 0}
    for s in seed["students"]:
        if password:
            sid = create(db, s["email"], password, "student", is_synthetic=True)
        else:  # no password: the account cannot log in until reset-password sets one
            sid = q(
                "INSERT INTO user_account (email, password_hash, role, is_synthetic) VALUES "
                "(:e, '!disabled-until-cli-sets-password', 'student', true) RETURNING id::text",
                e=s["email"],
            ).scalar_one()
        cv = q(
            "SELECT id::text FROM reference_version WHERE kind = 'curriculum' AND "
            "reference_key = :k AND status = 'published'",
            k=s["curriculum_reference_key"],
        ).scalar_one()
        q(
            "INSERT INTO student_profile (student_id, display_name, curriculum_version_id) "
            "VALUES (:s, :d, :c)",
            s=sid,
            d=s["display_name"],
            c=cv,
        )
        n["students"] += 1
        for c in s["courses"]:
            rid = q(
                "INSERT INTO course_record (student_id, course_code, course_title, entry_source) "
                "VALUES (:s, :c, :t, 'catalogue') RETURNING id::text",
                s=sid,
                c=c["course_code"],
                t=c["title"],
            ).scalar_one()
            n["courses"] += 1
            attempts = sorted(c["attempts"], key=lambda a: order[a["period"]])
            for i, a in enumerate(attempts, 1):
                q(
                    "INSERT INTO course_attempt (student_id, course_record_id, academic_period_id, "
                    "attempt_no, ects, grade_state, letter_grade) VALUES "
                    "(:s, :r, :p, :i, :e, :g, :l)",
                    s=sid,
                    r=rid,
                    p=periods[a["period"]],
                    i=i,
                    e=a["ects"],
                    g="graded" if a["letter"] else "pending",
                    l=a["letter"],
                )
                n["attempts"] += 1
            for sl in c.get("slots", []):
                q(
                    "INSERT INTO timetable_slot (student_id, course_record_id, academic_period_id, "
                    "day_of_week, start_time, end_time) VALUES (:s, :r, :p, :d, :a, :b)",
                    s=sid,
                    r=rid,
                    p=periods[sl["period"]],
                    d=sl["day_of_week"],
                    a=sl["start_time"],
                    b=sl["end_time"],
                )
                n["slots"] += 1
        for cr in s["completion_records"]:
            q(
                "INSERT INTO completion_record (student_id, curriculum_version_id, "
                "requirement_code, requirement_type, status) VALUES (:s, :c, :rc, :rt, :st)",
                s=sid,
                c=cv,
                rc=cr["requirement_code"],
                rt=cr["requirement_type"],
                st=cr["status"],
            )
            n["completions"] += 1
    return n


def seed(profile: str, root: Path) -> dict[str, Any]:
    if get_settings().app_env != "development":
        raise SystemExit("refusing: the dev seed runs only with APP_ENV=development")
    if profile != "dev":
        raise SystemExit("only --profile dev is defined")
    password = os.environ.get("SUA_SEED_STUDENT_PASSWORD") or None
    out: dict[str, Any] = {"published": [], "loaded": {}}
    for f in sorted((root / "database" / "import-formats").glob("*.json")):
        with _session() as db, db.begin():  # one transaction per document, as seed_dev.py
            v = _load_reference(db, json.loads(f.read_text(encoding="utf-8")))
            out["published"].append([v["kind"], v["reference_key"], v["version_label"]])
    students = json.loads((root / "seed" / "synthetic" / "demo-students.json").read_text("utf-8"))
    with _session() as db, db.begin():
        out["loaded"] = _students(db, students, password)
    out["verified_by_name"] = DEV_LABEL
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("create-user")
    p.add_argument("--email", required=True)
    p.add_argument("--role", choices=("student", "admin"), required=True)
    p.add_argument("--real", action="store_true", help="mark the account as not synthetic")
    sub.add_parser("reset-password").add_argument("--email", required=True)
    sub.add_parser("disable-user").add_argument("--email", required=True)
    p = sub.add_parser("seed")
    p.add_argument("--profile", choices=("dev",), required=True)
    p.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    sub.add_parser("purge-events")
    a = parser.parse_args(argv)
    try:
        if a.command == "create-user":
            create_user(a.email, a.role, a.real)
        elif a.command == "reset-password":
            reset_password(a.email)
        elif a.command == "disable-user":
            disable_user(a.email)
        elif a.command == "seed":
            print(json.dumps(seed(a.profile, a.root), indent=1))
        else:
            purge_events()
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
