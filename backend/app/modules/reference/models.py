"""M5 tables (academic_period, reference_version and the content tables) are created by
migration 0001_baseline from schema.sql. Persistence uses SQL in repository.py.

The SQLAlchemy ORM mappings of PR #3 (String(36) ids, partial columns) were removed in the
integration branch because they no longer matched the authoritative schema.
"""
