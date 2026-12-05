# Backend integration branch: what changed and who wrote it

Branch `integration/backend-complete` (local only, not pushed). Baseline: Architecture Release V0.2.2,
RAG commits 0ef298f, db412d8, a6d831a (all review corrections RAG-01..07 kept).

## Attribution

| Area | Origin | Status on this branch |
|---|---|---|
| Module layout (`app/modules/<m>/{api,service,repository,domain,public}`) | Ahmad (PR #3) | Kept |
| `core/student_lock.py` per-student advisory lock | Ahmad (PR #3) | Kept, key changed to the Blueprint `hashtextextended('student:'…)` |
| M4 `SlotWindow`, `slots_overlap` | Ahmad (PR #3) | Kept; `find_conflicts`, `valid_interval` added |
| `ProblemDetailError` concept | Ahmad (PR #3) | Kept, extended to the full problem+json contract |
| ORM models, SQLite services, header identity (`core/auth_deps.py`), GPA simple average, PR #3 tests | Ahmad (PR #3) | Replaced: they contradicted schema.sql, PA-02 (no caller identity), PA-03 (fact statuses) |
| GPA, graduation and planner engines | Architect (`reference_impl`) | Ported verbatim with their golden tests (`tests/unit`) |
| M7 retrieval, M8 gateway, M9 assistant | Ranim's RAG work (0ef298f, db412d8, a6d831a) | Kept; now wired to the real M5 interface, session auth and PostgreSQL |
| Everything else (config, PostgreSQL sessions, Alembic baseline, ETag/If-Match, M1 auth, M12 audit, M2, M3, M5, M6 adapters, M10 service/API, M11, W1, CLI and dev seed, CI, API tests) | New on this branch | Written for the 56-operation OpenAPI 0.2.2 contract |

## Decisions for the architect (item 1 resolved)

1. **Resolved (ADR-022, V0.2.3, approved by Ranim as Principal Architect on 5 Dec).** M3 used to
   read the pinned curriculum id with SQL on `student_profile` (review BE-05). The edge M3 -> M2
   is now in the architecture: M3 calls `profile.public.get_pinned_curriculum_version_id` only and
   has no SQL access to M2's tables; M2 does not depend on M3 (graph acyclic, 20 edges). The pin is
   read inside M3's per-student lock, which M2's profile update also takes. Regenerated
   `importlinter.ini` changes only the m3-boundary contract. Tests: `tests/test_m3_m2_edge.py`.
2. M11 gets the current academic period through `timetable.public.current_period` (M11 may not use M5).
3. `RETRIEVAL_UNAVAILABLE` (503) is used before the 0.2.3 contract patch defines it.
4. The `.test` e-mail domain (RFC 2606) is accepted so the synthetic seed accounts can log in;
   `email-validator` rejects special-use domains by default.

## Known limits

* Verified on a full PostgreSQL 16.16 (with `btree_gist`): Alembic upgrade/downgrade/upgrade,
  the architecture schema smoke test (17/17) and concurrency test (CT-01..05), and pytest with
  no reduced mode. CI runs the same steps once the branch is pushed.
* The dev seed's grading scheme is the BA V1.1 provisional transcription, so a complete GPA is
  correctly unavailable (Blueprint 6.1, G-08); the regulation corpus is a SYNTHETIC placeholder.
* ADR-022 (V0.2.3) is recorded in the Markdown sources of the Decision Register and Blueprint, the
  README, `gen_arch.py` and its generated outputs (import-linter config, dependency check, `.dot`,
  SVG and PNG; the images were rendered with Graphviz-WASM because Graphviz is not installed).
  The `.docx`/`.xlsx` exports in `docs/architecture/docs` were not rebuilt.
