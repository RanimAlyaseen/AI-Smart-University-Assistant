"""Baseline: the physical design V0.2 exactly as docs/architecture/database/schema.sql.

alembic/sql/0001_baseline.sql is a byte-for-byte copy of schema.sql (checked by
tests/test_migrations.py), executed with op.execute so that triggers, generated columns and
both exclusion constraints (btree_gist) are created as designed (Blueprint 11.1).

Revision ID: 0001_baseline
Revises:
Create Date: 2026-12-05
"""

from __future__ import annotations

from pathlib import Path

from alembic import op

revision = "0001_baseline"
down_revision = None
branch_labels = None
depends_on = None

SQL_FILE = Path(__file__).resolve().parents[1] / "sql" / "0001_baseline.sql"

_TABLES = [
    "security_event", "study_session", "study_plan", "timetable_slot", "completion_record",
    "course_attempt", "course_record", "student_profile", "regulation_section",
    "regulation_document", "course_equivalency", "curriculum_requirement",
    "elective_group_course", "elective_group", "curriculum_course", "curriculum",
    "grade_definition", "grading_policy", "reference_version", "academic_period",
    "auth_session", "user_account",
]
_FUNCTIONS = [
    "forbid_non_draft_content_change()", "bump_parent_row_version()",
    "touch_versioned_row()", "set_updated_at()",
]


def execute_script(bind, sql: str) -> None:  # noqa: ANN001 - SQLAlchemy Connection
    """Run a multi-statement script through the DBAPI cursor without parameters, so that
    format('%I') in the plpgsql bodies is not parsed as a driver placeholder."""
    cursor = bind.connection.dbapi_connection.cursor()
    try:
        cursor.execute(sql)
    finally:
        cursor.close()


def upgrade() -> None:
    execute_script(op.get_bind(), SQL_FILE.read_text(encoding="utf-8"))


def downgrade() -> None:
    bind = op.get_bind()
    for table in _TABLES:
        bind.exec_driver_sql(f"DROP TABLE IF EXISTS {table} CASCADE")
    for fn in _FUNCTIONS:
        bind.exec_driver_sql(f"DROP FUNCTION IF EXISTS {fn}")
