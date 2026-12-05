"""Regression tests for the approved M3 -> M2.public edge (V0.2.3, ADR-022; closes review BE-05).

M3 reads the pinned curriculum only through `app.modules.profile.public`, never M2's tables
or internals; M2 does not depend on M3 (no cycle); the generated import-linter contracts keep
every other restriction.
"""

from __future__ import annotations

import ast
import configparser
import json
import re
from pathlib import Path

import pytest

from tests.conftest import login

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "backend" / "app"
ARCH = ROOT / "docs" / "architecture"
RECORDS = APP / "modules" / "records"
PROFILE = APP / "modules" / "profile"


def _imports(pkg: Path) -> set[str]:
    found: set[str] = set()
    for f in pkg.glob("*.py"):
        for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom) and node.module:
                # "from a.b import c" targets a.b.c (a module or a name inside a.b)
                found.update(f"{node.module}.{a.name}" for a in node.names)
            elif isinstance(node, ast.Import):
                found.update(a.name for a in node.names)
    return found


# --- static: boundary, no table access, no cycle --------------------------------------------


def test_m3_has_no_sql_access_to_m2_tables():
    offenders = [
        f.name
        for f in RECORDS.glob("*.py")
        if re.search(r"\bstudent_profile\b", f.read_text(encoding="utf-8"))
    ]
    assert offenders == []


def test_m3_uses_only_m2_public():
    m2 = {m for m in _imports(RECORDS) if m.startswith("app.modules.profile")}
    assert m2 and all(
        m == "app.modules.profile.public" or m.startswith("app.modules.profile.public.") for m in m2
    ), m2


def test_m2_does_not_depend_on_m3():
    assert not {m for m in _imports(PROFILE) if m.startswith("app.modules.records")}


def test_generated_graph_is_acyclic_with_the_new_edge():
    check = json.loads((ARCH / "gen" / "dependency_check.json").read_text(encoding="utf-8"))
    assert check["acyclic"] is True and check["edges"] == 20
    order = check["build_order"]
    assert order.index("M2") < order.index("M3")


def _contracts() -> configparser.ConfigParser:
    cfg = configparser.ConfigParser()
    cfg.read(ARCH / "contracts" / "importlinter.ini", encoding="utf-8")
    return cfg


def _forbidden(cfg: configparser.ConfigParser, name: str) -> set[str]:
    return set(cfg[f"importlinter:contract:{name}"]["forbidden_modules"].split())


def test_m3_contract_allows_m2_public_only():
    forbidden = _forbidden(_contracts(), "m3-boundary")
    assert "app.modules.profile.public" not in forbidden
    assert "app.modules.profile" not in forbidden
    for internal in ("api", "service", "repository", "models", "schemas", "domain"):
        assert f"app.modules.profile.{internal}" in forbidden
    # M3 still may not use anything it was denied before the change
    for other in ("timetable", "calculation", "retrieval", "assistant", "planner", "dashboard"):
        assert f"app.modules.{other}" in forbidden
    assert "app.workflows" in forbidden


def test_m2_contract_still_forbids_m3():
    assert "app.modules.records" in _forbidden(_contracts(), "m2-boundary")


# --- behaviour: pin changes and completion records ------------------------------------------


@pytest.fixture
def second_curriculum(seeded, db_engine):
    """A second published SYNTHETIC curriculum version to re-pin to."""
    from sqlalchemy.orm import Session

    from app import cli

    doc = json.loads(
        (ARCH / "database" / "import-formats" / "curriculum.synthetic-demo.json").read_text(
            encoding="utf-8"
        )
    )
    doc["metadata"]["reference_key"] = "SYN-SE-DEMO-B"
    doc["metadata"]["version_label"] = "synthetic-demo-b"
    with Session(db_engine) as db, db.begin():
        return str(cli._load_reference(db, doc)["id"])


@pytest.mark.pg
def test_repin_changes_applies_to_pinned_curriculum(client, seeded, second_curriculum):
    s1 = login(client, "demo.student1@example.test")
    old = str(seeded["published"]["curriculum"]["id"])
    before = s1.get("/api/v1/me/completion-records").json()
    assert before and all(c["applies_to_pinned_curriculum"] for c in before)
    assert {c["curriculum_version_id"] for c in before} == {old}

    profile = s1.get("/api/v1/me/profile")
    r = s1.patch(
        "/api/v1/me/profile",
        json={"curriculum_version_id": second_curriculum},
        headers={"If-Match": profile.headers["ETag"]},
    )
    assert r.status_code == 200, r.text

    after = s1.get("/api/v1/me/completion-records").json()
    assert after and not any(c["applies_to_pinned_curriculum"] for c in after)

    r = s1.post(
        "/api/v1/me/completion-records",
        json={
            "requirement_code": "INTERNSHIP-1",
            "requirement_type": "internship",
            "status": "completed",
            "completed_on": "2026-09-01",
        },
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["curriculum_version_id"] == second_curriculum
    assert body["applies_to_pinned_curriculum"] is True

    # updating the old-version record reports it against the current pin
    stale = next(c for c in after if c["curriculum_version_id"] == old)
    r = s1.patch(
        f"/api/v1/me/completion-records/{stale['id']}",
        json={
            "requirement_code": "INTERNSHIP-1",
            "requirement_type": "internship",
            "status": "in_progress",
        },
        headers={"If-Match": f'"{stale["row_version"]}"'},
    )
    assert r.status_code == 200, r.text
    assert r.json()["applies_to_pinned_curriculum"] is False


@pytest.mark.pg
def test_completion_without_pinned_curriculum_is_rejected(user_client, seeded):
    s = user_client("nopin@example.edu")
    r = s.post(
        "/api/v1/me/completion-records",
        json={
            "requirement_code": "INTERNSHIP-1",
            "requirement_type": "internship",
            "status": "in_progress",
        },
    )
    assert r.status_code == 422
    assert r.json()["errors"][0]["code"] == "no_curriculum"
