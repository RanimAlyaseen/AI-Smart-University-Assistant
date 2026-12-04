"""Contract checks: OpenAPI operation set, schema.sql = migration, no header identity."""

from __future__ import annotations

from pathlib import Path

import yaml

from app.main import create_app

ROOT = Path(__file__).resolve().parents[2]
SPEC = ROOT / "docs" / "architecture" / "openapi" / "openapi.yaml"
SCHEMA = ROOT / "docs" / "architecture" / "database" / "schema.sql"
BASELINE = ROOT / "backend" / "alembic" / "sql" / "0001_baseline.sql"
METHODS = ("get", "post", "put", "patch", "delete")


def _spec():
    return yaml.safe_load(SPEC.read_text(encoding="utf-8"))


def test_every_openapi_operation_is_served_and_nothing_else():
    spec = _spec()
    prefix = spec["servers"][0]["url"].split("localhost:8080")[1]
    assert prefix == "/api/v1"
    want = {(m, prefix + p) for p, item in spec["paths"].items() for m in item if m in METHODS}
    served = create_app().openapi()["paths"]
    have = {(m, p) for p, item in served.items() for m in item if m in METHODS}
    assert have == want
    assert len(want) == 56


def test_operation_parameters_match():
    """Query and path parameter names of every operation match the contract."""
    spec = _spec()
    served = create_app().openapi()["paths"]
    for path, item in spec["paths"].items():
        common = item.get("parameters", [])
        for method, op in item.items():
            if method not in METHODS:
                continue
            want = {
                (p["in"], p["name"])
                for p in common + op.get("parameters", [])
                if "$ref" not in p and p["in"] in ("query", "path")
            }
            got = {
                (p["in"], p["name"])
                for p in served["/api/v1" + path][method].get("parameters", [])
                if p["in"] in ("query", "path")
            }
            assert want <= got, (method, path, want - got)


def test_migration_baseline_is_schema_sql():
    assert BASELINE.read_bytes() == SCHEMA.read_bytes()


def test_no_header_based_identity_in_code():
    app_dir = ROOT / "backend" / "app"
    offenders = [
        str(p.relative_to(app_dir))
        for p in app_dir.rglob("*.py")
        if "x-actor-id" in p.read_text(encoding="utf-8").lower()
    ]
    assert offenders == []
