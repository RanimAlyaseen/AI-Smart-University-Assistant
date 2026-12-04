---
title: "AI Smart University Assistant — Architecture Decision Register V0.2"
subtitle: "Companion to the Architecture Foundation and Technical Blueprint V0.2"
date: "29 November 2026"
---

# Register control

| Field | Value |
|---|---|
| Version | V0.2 (revision after the Principal Architect review of V0.1, 89/100). **No decision in this register is Approved.** |
| Status meanings | **Proposed**: the architect recommends it and has found no blocking fact; the team can object at review. **Selected, approval pending**: a human with delegated authority chose it (the developers delegated the stack to the System Architect; the Principal Architect decided the zero-budget LLM direction), but the formal approval by the decision owner (Mustafa) is not yet recorded. **Pending Approval**: needs a named decision or fact from a named person. **Approved / Superseded / Rejected**: not used yet. |
| Approval rule | A decision becomes Approved only when the approver named in the summary table records it (meeting minute, PR approval or message). Approvals by AI assistants do not count. |
| Change rule | Changing an Approved decision needs a new ADR that supersedes it, with the impact on the OpenAPI contract and the schema stated. |
| Section references | "Blueprint §x" means the Architecture Foundation and Technical Blueprint V0.2. FR, NFR, BR, AR, PR and BD IDs are from BA V1.1. RA and ASR IDs are from the Phase 1 audit. PA IDs are the V0.1 review corrections. |
| Changed in V0.2.3 | ADR-022 added; ADR-001 records the 20th edge. |
| Changed in V0.2 | ADR-001, 002, 003, 004, 005, 006, 007, 011, 013, 014, 015, 016, 017, 018. Unchanged: 008, 009, 010, 012, 019, 020, 021 (wording refreshed only). |

# Summary

| ADR | Decision | Status | Approver | Needed by | Blocks |
|---|---|---|---|---|---|
| ADR-001 | Modular monolith, modules M1 to M12, 19 allowed edges | Proposed | Mustafa, Raneem | 30 Nov | Everything |
| ADR-002 | Presentation: React + TypeScript + Vite + Tailwind SPA | **Selected, approval pending** | Mustafa | 30 Nov | Frontend start |
| ADR-003 | Backend: Python 3.12, FastAPI, synchronous SQLAlchemy 2.0, Alembic | **Selected, approval pending** | Mustafa | 30 Nov | Backend start |
| ADR-004 | PostgreSQL 16 as the only data store | Proposed | Raneem | 30 Nov | Schema |
| ADR-005 | Revocable server-side sessions, session-bound CSRF, Origin-checked login | Proposed | Raneem, Abdulilah | 30 Nov | M1 |
| ADR-006 | PostgreSQL full-text retrieval with an OR query; embeddings deferred | Proposed | Raneem | 1 Dec | M7 |
| ADR-007 | Local LLM: Ollama with Qwen3 (4B first, 8B evaluated), $0 | **Selected, approval pending**; model **not yet selected** | Mustafa (formal); Raneem (model, from measurements) | 30 Nov; model 3 Dec | Real RAG demo |
| ADR-008 | AI boundary: AI never computes GPA, graduation or schedules | Proposed | Raneem, Faisal | 30 Nov | M6, M9, M10 |
| ADR-009 | Versioned reference data with lifecycle | Proposed | Raneem, Faisal | 30 Nov | M5, M6, M7 |
| ADR-010 | Derived values computed on read | Proposed | Raneem | 30 Nov | M6, M11 |
| ADR-011 | GPA completeness rule with four facts and four statuses | Proposed | Faisal | 1 Dec | M6 |
| ADR-012 | Time model: weekly slots, dated sessions | Proposed (BA to confirm) | Faisal | 1 Dec | M4, M10 |
| ADR-013 | Accounts and password resets by admin CLI; no self-service password change | **Pending Approval** | Mustafa | 1 Dec | M1 |
| ADR-014 | Grounding safeguards, answers built from validated claims, degraded fallback | Proposed | Raneem, Abdulilah | 1 Dec | M9 |
| ADR-015 | REST + OpenAPI 3.1, contract first, strong ETags with 428/412 | Proposed | Raneem, Mahmoud, Ahmad | 30 Nov | Frontend and backend |
| ADR-016 | Testing strategy, including schema and concurrency tests in CI | Proposed | Abdulilah | 1 Dec | Evidence |
| ADR-017 | Docker Compose packaging; demo host proposed as the RTX 5070 machine | **Pending Approval** | Mustafa | 1 Dec | Demo |
| ADR-018 | Design patterns: Strategy, Adapter, Repository | Proposed | Raneem | 1 Dec | Rubric item (unverified, PA-10) |
| ADR-019 | Repository structure and trunk-based branching; canonical repository not chosen | **Pending Approval** | Mustafa | 30 Nov | First commit |
| ADR-020 | Curriculum 0911001 as target; synthetic curriculum until verified | **Pending Approval** | Faisal, Mustafa | 1 Dec | Real graduation demo |
| ADR-021 | Single-administrator verification with recorded verifier | **Pending Approval** | Mustafa, Faisal | 1 Dec | M5 publish |
| ADR-022 | V0.2.3: edge M3 → M2.public (M3 reads the pinned curriculum through M2's public interface; 20 edges) | **Approved** (Principal Architect technical approval, 5 Dec) | Ranim | 5 Dec | M3 completion records (review BE-05) |

Selected, approval pending: 3. Pending Approval: 5. Proposed: 13.

# ADR-001 Modular monolith with modules M1 to M12

* **Status:** Proposed.
* **Context:** Six working days remain, no code exists (RA-38), and three people write production code. The system needs backend ownership enforcement (ASR-01), transactions that span records and calculations, and isolation of AI behaviour (ASR-05, ASR-06).
* **Decision:** One backend deployable and one PostgreSQL database. Twelve internal modules M1 to M12 (Blueprint §4.3). Each module exposes only `app.modules.<name>.public`.
* **V0.2 change (PA-01):** the edge **M11 → M10** is added, so the dashboard reads the next study sessions through `planner.public.get_next_sessions`. The graph now has **19 edges**. `gen/gen_arch.py` found it acyclic; M10 does not depend on M11, so no cycle is possible. Only M9 calls M8.
* **Enforcement:** `contracts/importlinter.ini` is generated from the same table as the diagram and contains 14 contracts (12 forbidden, 1 domain purity, 1 layers). `gen/check_importlinter.py` ran them against a stub package: all kept on the conforming stub, and all 5 seeded violations detected (Blueprint §4.4).
* **V0.2.3 change (ADR-022):** the edge **M3 → M2** is added; the graph now has **20 edges** and stays acyclic (M2 does not depend on M3; build order M12, M1, M5, M2, M3, …). The m3-boundary contract allows `app.modules.profile.public` only; M2's other submodules stay forbidden to M3.
* **V0.2.1 change (PA-13):** cross-module workflows live in `app.workflows`. W1 (timetable change) is the only one: it calls `timetable.public.save_slot` and then `planner.public.affected_saved_plan_ids` in one transaction. No module imports a workflow and M4 never calls M10, so the graph stays acyclic (19 module edges + 2 workflow edges). Import-linter now has 15 contracts (adds `w1-boundary`); all 8 seeded violations are detected.
* **Alternatives:** A/B modular monolith (kept), C microservices (41 of 100), D backend-as-a-service (51 of 100). See Blueprint §3.2 to §3.5.
* **Consequences:** Simple deployment and tests. Boundaries rely on import-linter rather than the network. A module can be extracted later because each has a public interface.

# ADR-002 Presentation tier

* **Status:** Selected, approval pending. The developers said they would work with whichever stack suits the project and delegated the choice to the System Architect. **Mustafa must record the formal approval.**
* **Decision:** Alternative A: a React + TypeScript + Vite + Tailwind CSS single-page application, with a typed client generated from `openapi.yaml` (`openapi-typescript`, `openapi-fetch`). The V0.1 branch to a server-rendered alternative is **removed**.
* **Scores are unchanged.** With skills unconfirmed, B scores 80 and A scores 77; with confirmed React fluency A would score 86; without template experience B would score 71. No score was adjusted, and no fluency is claimed.
* **Why A despite the lower initial score:** B's lead comes entirely from unconfirmed familiarity assumptions, and familiarity is equally unconfirmed for Jinja2/HTMX. The deciding factors are independent of skills: (1) parallel frontend and backend development from 30 Nov against the frozen contract and mock server; (2) the interactive requirements (timetable grid, planner editing, GPA partial-estimate states, assistant states); (3) independent API testing by QA without a browser; (4) extensibility to later clients (ENH-07). Blueprint §3.6.
* **Residual risk R-STACK (familiarity):** mitigated by a starter template (Vite React TS + Tailwind, generated client, login page, protected route) on 30 Nov, setup instructions in the handoff, the mock server, and the named examples for every state. If Mahmoud reports a blocking problem by 1 Dec 12:00, the architect re-plans his work; this does not reopen the decision.
* **Consequences:** The backend knows nothing about the presentation layer. Everything below L1 is tested through the API.

# ADR-003 Backend language and framework

* **Status:** Selected, approval pending (same delegation as ADR-002). **Mustafa must record the formal approval.**
* **Decision:** Python 3.12, FastAPI, Pydantic 2, synchronous SQLAlchemy 2.0 with psycopg 3, Alembic, argon2-cffi, httpx; pytest and a limited set of Playwright tests; Docker Compose, GitHub Actions and Caddy.
* **Reasons:** FastAPI produces OpenAPI from code, which matches ADR-015. Synchronous SQLAlchemy avoids async complexity at this load (ASR-10). One language for backend, domain logic, tests and the executable specifications in `reference_impl/`, which are written in Python and can be ported directly.
* **Residual risk:** Python/FastAPI familiarity is not confirmed (R-STACK). Mitigation: a FastAPI skeleton with one complete module (M2) as the pattern, and the executable specifications so the engines are ported rather than invented.
* **Consequences:** An LLM call blocks a worker for up to 30 s, acceptable for a demo with a few users. The uvicorn thread pool is sized for it.

# ADR-004 PostgreSQL 16 as the only data store

* **Status:** Proposed.
* **Decision:** One PostgreSQL 16 database with 22 tables and 33 foreign keys (`database/schema.sql` V0.2). The only extension is `btree_gist`; full-text search is built in.
* **Reasons:** The database enforces rules the application might miss: composite ownership foreign keys, draft-only reference edits, one published version per key, no overlapping sessions in a plan, **no overlapping saved plans** (V0.2), grade-fact checks with per-fact statuses, and **row_version triggers** that increment on every update and bump the parent when a child changes (V0.2). Executed evidence: 17 of 17 constraint checks and 5 of 5 concurrency tests pass (Blueprint §15).
* **Alternatives:** SQLite (no exclusion constraints, weaker full-text ranking, no concurrent writes); a document store (the data is relational and the integrity rules matter).
* **Consequences:** Developers run PostgreSQL in Docker. CI uses a real PostgreSQL service.

# ADR-005 Server-side revocable sessions

* **Status:** Proposed. **V0.2 changes (PA-07, PA-08)** are marked.
* **Decision:**
  * `auth_session` stores the SHA-256 of a 256-bit session token and, **new**, the SHA-256 of a session-bound CSRF token (`csrf_token_hash`).
  * Cookies: `sua_session` (HttpOnly, SameSite=Lax, Path=/) and `sua_csrf` (readable). Both are Secure under HTTPS. `COOKIE_SECURE=false` is accepted only with `APP_ENV=development` and an `http://localhost` origin (Safari does not accept Secure cookies on plain HTTP localhost).
  * **CSRF:** every unsafe method except login sends `X-CSRF-Token`; its hash must equal the session's `csrf_token_hash` (403 `CSRF_FAILED`). A token from another session fails.
  * **Login CSRF:** Origin must equal `APP_ORIGIN` (or `Sec-Fetch-Site: same-origin`) and the body must be JSON; otherwise 403 `ORIGIN_REJECTED`. A new session and CSRF token are issued on success.
  * **Logout:** a valid session with a missing or wrong CSRF token → 403; no valid session → 204 (idempotent), cookies cleared.
  * Expiry: 30 min idle sliding, 8 h absolute, checked on every request in `current_principal`.
  * Lockout: 5 consecutive failures in 15 min lock the account for 15 min. **The lock is not disclosed:** wrong password, unknown e-mail, disabled and locked accounts all get the same 401 `INVALID_CREDENTIALS`, with a dummy Argon2id check for unknown e-mails. The 423 status is removed. Rate limit 20 per 15 min per IP (429).
  * Revocation: logout, `reset-password` (admin CLI, all sessions) and account disable. **There is no self-service password change** (ADR-013).
* **Alternatives:** JWT in local storage (not revocable, exposed to XSS); JWT in a cookie (revocation still needs a server-side list); double-submit CSRF without session binding (V0.1; rejected in V0.2 because a token planted by a sibling subdomain or another session would be accepted).
* **Tests:** TC-01, TC-21, ATC-SEC-01 (login Origin), ATC-SEC-02 (logout CSRF), ATC-SEC-03 (reset revokes sessions).

# ADR-006 Full-text retrieval first, embeddings deferred

* **Status:** Proposed. **V0.2 change** based on an executed experiment.
* **Decision:** M7 ranks published, applicable regulation sections with a generated `tsvector`, a GIN index and `ts_rank_cd`. **The query combines the question's lexemes with OR** instead of `websearch_to_tsquery`. Top k = 6 with minimum rank τ = 0.05 (configurable). An optional BA-curated synonym list may expand the query.
* **Evidence (Blueprint §7.4.1):** on a synthetic corpus, the V0.1 query found 0 of 8 paraphrased questions; the OR query found 3 of 8 at top 1 and 4 of 8 in the top 6; with candidate synonyms 8 of 8, which is optimistic because the synonyms were written for those questions.
* **Rule for synonyms:** adopt the list only if it improves recall on held-out paraphrases from the 30-item evaluation.
* **Revisit trigger:** held-out recall@6 below 80%. Next step: local embeddings through Ollama (for example `nomic-embed-text`) with pgvector, hybrid with FTS, behind the same M7 interface. Needs a decision; not planned for the prototype.
* **Consequences:** OR retrieval returns results for more unanswerable questions, so the sufficiency gate and the model's status matter more (measured by the 6 unanswerable items).

# ADR-007 Local LLM runtime: Ollama with Qwen3

* **Status:** Selected, approval pending. The Principal Architect decided the zero-budget direction; Mustafa must record the formal approval. **The model is not selected** until MEAS-01 to MEAS-08 are recorded.
* **Decision:**
  * Runtime: Ollama on the demonstration machine (RTX 5070, 8 GB VRAM, 16 GB RAM; stated, not inspected).
  * Models: `qwen3:4b` initially; `qwen3:8b` evaluated as the alternative. Both are compared on the 30-question evaluation set and the actual results are recorded before choosing.
  * Local inference only. No paid API, no billing, no training or fine-tuning. API cost $0.
  * M8 adapter `ollama`: `POST /api/chat`, `format` = the output JSON schema, `stream: false`, `temperature: 0`, `think: false`, `num_ctx: 8192`, `keep_alive: 30m`, 30 s timeout. Health through `/api/tags` (`model_missing` if absent) and a warm-up generation at startup.
  * The `openai_compatible`, `fake` and `disabled` adapters stay; `openai_compatible` is used only for the contingency.
  * Placement: native development with `http://127.0.0.1:11434`; Docker with Ollama on the host (`host.docker.internal` + `host-gateway`, recommended) or as a compose service without published ports and with a GPU reservation. **The Ollama API is never exposed publicly** (Blueprint §7.6.2).
* **Selection rule:** 4B if it meets every criterion in Blueprint §7.6.3; else 8B; else a genuinely free-tier hosted API without paid billing and only after a privacy review (Ghaith, Raneem); else degraded mode only, with FR-11 reported as not met and a scope decision by Mustafa.
* **Controls kept:** citation validation, sufficiency gate, conflict validation, personal-data screen and timeout fallback are independent of the model.
* **Consequences:** No data leaves the demo machine. Latency and quality depend on a small model and are unknown until measured. The demo depends on that one machine being available (ADR-017).
* **Measurements:** NOT EXECUTED in the architect's sandbox (no GPU, no access to the machine).

# ADR-008 AI boundary

* **Status:** Proposed.
* **Decision:** Only M9 calls M8. Deterministic L3 code computes GPA (M6), graduation status (M6), timetable conflicts (M4) and study plans (M10). AI output is never stored as a record, grade or plan.
* **Consequences:** BA UC-06 and DFD 6.0 describe AI-generated plans; a BA V1.2 change is proposed (RA-13). Import-linter enforces the boundary (only M9 may import M8, verified on the stub).

# ADR-009 Versioned reference data

* **Status:** Proposed.
* **Decision:** Every grading scheme, curriculum and regulation belongs to a `reference_version` with draft → verified → published → archived (and verified → draft). The database rejects content edits unless the version is a draft; a partial unique index keeps one published version per key; publishing records the verifier and the source citation; `is_synthetic` is shown in every result. In V0.2, content changes bump the version's `row_version`, and every lifecycle action needs `If-Match`.
* **Administrator operations (C-05):** create or import a draft, edit, validate, verify, return to draft, publish, archive (Blueprint §10).

# ADR-010 Compute derived values on read

* **Status:** Proposed.
* **Decision:** GPA, graduation status, conflicts, plan revalidation and dashboard indicators are computed per request and not stored.
* **Revisit trigger:** 95th-percentile latency above the QAS-11 target (2 s).

# ADR-011 GPA completeness rule

* **Status:** Proposed. Faisal must confirm the grade facts against the official regulation.
* **Decision (V0.2, PA-03):**
  * Each grade definition has four facts, **each with its own status**: `coefficient` / `coefficient_status` (verified, provisional, unresolved, or not_applicable exactly when the coefficient is null), `gpa_inclusion` / `gpa_inclusion_status`, `completion_classification` / `completion_classification_status`, and `earned_credit` / `earned_credit_status`. The shared `interpretation_status` is removed. A shared status was rejected because it could not express the BA's DC/DD case (coefficient known, earned credit open).
  * GPA `status` is `available` or `unavailable`. When unavailable, `gpa` is null. `partial_estimate` is a separate optional object with its own exclusions and the provisional facts it used. `unavailable_with_partial_estimate` is no longer an API value.
  * The complete GPA is available only when every fact and policy that affects it is verified. The partial estimate uses verified and provisional facts, never unresolved ones.
  * Minimum-GPA comparison uses exact `Decimal` values. Display rounding (two decimals, half up) is separate. If an unverified rounding policy could change the outcome, the result is `unresolved`.
  * Partial estimates are never used for graduation. All attempts are preserved. Policies are data (Strategy, ADR-018).
* **Evidence:** executable specification `reference_impl/sua_domain/gpa.py` with golden cases G-01 to G-09, G-02b and G-02c (reference code, passes).

# ADR-012 Time model

* **Status:** Proposed. The BA must confirm (RA-19).
* **Decision:** Weekly timetable slots within a period; dated study sessions; the planner projects slots onto dates; plans fall inside the period dates; one campus time zone (Europe/Istanbul). Exceptions such as holidays are out of scope.

# ADR-013 Account provisioning and password management

* **Status:** Pending Approval (Mustafa). The BA does not state how accounts are created (RA-09).
* **Proposed decision (V0.2, PA-07 option B):** No self-registration and **no self-service password change**. The admin CLI provides `create-user`, `reset-password` (new Argon2id hash; revokes all sessions of the account) and `disable-user` (revokes all sessions). The V0.1 promise that students can change their own password is withdrawn, and no endpoint or UI link exists for it.
* **Why option B:** BA V1.1 does not require password change; a secure endpoint needs re-authentication, session rotation, revocation of other sessions and its own tests, which competes with committed FRs on the critical path.
* **Alternative kept as future work:** `POST /auth/password` with current password, new password policy, rotation and revocation.

# ADR-014 Grounding safeguards and fallback

* **Status:** Proposed. **V0.2 changes (PA-06).**
* **Decision:**
  * The model returns structured JSON: a status, **claims** with sources and verbatim quotes, an optional conflict and an optional clarification question.
  * The backend validates citation integrity, verbatim quotes, numeric consistency and conflicts. A failed check in an `answered` output withholds the whole answer.
  * **`answer_text` is constructed by the backend from validated claims only**, with backend-assigned citation ids; every claim reference exists in `citations` and every citation is used.
  * **Pre-generation rejection** (no section reaches τ) returns `insufficient_evidence` with `generation_mode = none`; the model is not called.
  * `degraded_cited_passages` returns `retrieved_passages` (verbatim, P1…) and **no generated text**, separate from citations; `degradation_reason` is `provider_timeout`, `provider_error`, `provider_disabled`, `output_invalid` or `checks_unavailable`.
  * The OpenAPI conflict example uses two genuinely incompatible synthetic rules (latest attempt vs highest grade) from different reference keys.
* **Evaluation:** status accuracy, retrieval recall@6, citation integrity, semantic correctness (manual) and unsupported-claim rate are reported **separately**, with a paraphrase subset (Blueprint §7.4).
* **Limitation stated:** the safeguards reduce unsupported answers but do not guarantee their absence. The regex personal-data screen does not guarantee anonymity (Blueprint §9). Only `llm_grounded` answers count for FR-11.
* **Evidence:** 15 semantic checks and 9 mutation tests in `gen/check_semantics.py` pass against the contract (specification level).

# ADR-015 REST + OpenAPI 3.1, contract first

* **Status:** Proposed. **V0.2 changes (PA-02).**
* **Decision:** `openapi/openapi.yaml` 0.2.0 (40 paths, 56 operations, 63 schemas) is the contract. Conventions:
  * `/api/v1` prefix; RFC 9457 problem+json errors.
  * **Strong ETags** `"<row_version>"` (for example `"5"`) on every editable resource. Updates, deletes, lifecycle actions and sub-resource changes require `If-Match`: missing → 428 `PRECONDITION_REQUIRED`, stale → 412 `PRECONDITION_FAILED`. The service performs an atomic compare-and-update on `row_version`. Children (attempts, sessions, reference content) bump the parent version, so the parent ETag covers them. 26 operations require If-Match.
  * Collections returned whole (pagination deferred).
  * `x-roles`, `x-requirements`, `x-test-cases` and `x-ownership` per operation.
* **Process:** Contract changes go through a PR reviewed by the architect. FastAPI's generated schema is compared with the contract in CI.
* **Mock:** `tools/mock_server.py` (executed; 10 of 10 representative requests pass). Prism was not run.

# ADR-016 Testing strategy

* **Status:** Proposed (Abdulilah to confirm thresholds).
* **Decision:**
  * Specification level (already executed): OpenAPI validation, example validation, semantic checks, consistency checks.
  * Schema level (already executed, also in CI): `schema_smoke_test.sql` (17 checks) and `concurrency_test.py` (CT-01 to CT-05) after `alembic upgrade head`.
  * Application level (not yet written): pytest unit tests porting `reference_impl` tests and the golden cases; API tests against PostgreSQL; an authorisation matrix over every operation, role and owner; API concurrency tests ATC-CON-01 to 04 (two tabs, 412, 428, plan save race); the assistant evaluation with Ollama; 3 to 5 Playwright flows; scripted manual evidence for TC-35 and TC-39.
  * CI: ruff, `lint-imports`, the schema tests, pytest with a PostgreSQL service, frontend typecheck and build.
* **Rule:** a test result is evidence only when it comes from a recorded run. Specification and schema checks are never reported as application tests.

# ADR-017 Packaging and demo host

* **Status:** Pending Approval (Mustafa, 1 Dec).
* **Decision:** Docker Compose with Caddy (reverse proxy, static frontend, `tls internal` for HTTPS on localhost), the API and PostgreSQL. **Proposed demo host: the RTX 5070 machine**, because it runs Ollama (ADR-007). Ollama runs on the host (recommended) or as a compose service without published ports (`diagrams/deployment.png`).
* **Consequences:** The demo depends on one machine; a rehearsal on 5 Dec is required. Backups and restore are tested with `pg_dump` (QAS-12). A cloud host would need a GPU and a data-location review, and is not proposed.

# ADR-018 Design patterns

* **Status:** Proposed. The rubric requirement of at least two implemented patterns is unverified until the announcement is available (PA-10). **None is implemented yet.**
* **Strategy:** GPA repeat, semester and rounding policies selected by reference data (M6).
* **Adapter:** `LLMProvider` port with `ollama`, `openai_compatible`, `fake` and `disabled` adapters (M8).
* **Repository:** ownership-scoped repositories that always filter by the current student, with composite foreign keys as a second line of defence.

# ADR-019 Repository structure and branching

* **Status:** Pending Approval. The canonical repository is not chosen: the upstream was inaccessible, and only a fork was inspected (C-06).
* **Proposed:** One repository with `backend/`, `frontend/`, `seed/`, `infra/`, `docs/03-architecture/` and `.github/workflows/` (Blueprint §11.1); trunk-based work, protected `main`, one reviewer and green CI before a squash merge; tag `v0.1-demo` at code freeze (5 Dec 18:00).
* **Note:** No repository was modified in Phase 1 or Phase 2.

# ADR-020 Curriculum target

* **Status:** Pending Approval. The cohort for programme 0911001 is not confirmed (Faisal, 1 Dec).
* **Decision:** Graduation assessment targets programme 0911001. Until Faisal transcribes and verifies the official curriculum, the demo uses the labelled synthetic curriculum (`curriculum.synthetic-demo.json`, version synthetic-demo-2). Its 240 ECTS and minimum GPA of 2.00 mirror the BA values. No official curriculum content was invented. V0.2 adds overlapping groups GRP-A and GRP-B to test the allocation (PA-04).
* **V0.2.1 note:** the proposed target is the **2023–2024 admission cohort** of programme 0911001, **pending Faisal's verification**. No approval is recorded.

# ADR-021 Single-administrator verification

* **Status:** Pending Approval (Mustafa, Faisal). The BA expects human verification but has only one administrator role (RA-21).
* **Proposed decision:** One administrator may verify and publish, recording the verifier's name and the source citation. The development seed is labelled `DEV SEED - NOT HUMAN VERIFIED` and is refused unless `APP_ENV=development`; the demo profile leaves reference versions as drafts for a human to verify.
* **Alternative:** a two-person rule with a separate verifier role.

# ADR-022 M3 reads the pinned curriculum through M2.public

* **Status:** Approved. Principal Architect technical approval by Ranim on 5 Dec (Istanbul time), recorded in the project thread.
* **Context:** M3 must know the student's pinned curriculum version to file a completion record and to report `applies_to_pinned_curriculum` (PA-04). V0.2.2 did not allow M3 to use M2, so the integration branch read `student_profile` with SQL from M3. The independent review (BE-05) flagged this: it bypassed M2's public interface, was invisible to import-linter, and could race a pin change.
* **Decision:** Add the edge **M3 → M2**. M3 calls `app.modules.profile.public.get_pinned_curriculum_version_id` and has no SQL access to M2's tables. M2 does not depend on M3, so no cycle is introduced. The pin is read inside M3's per-student advisory lock, and M2's profile update takes the same lock, so a re-pin and a completion write are serialised. Each request stays one transaction, M2 owns `student_profile`, and authorisation is unchanged (M3 routes take the student from the session).
* **Conditions (from the approval):** M2.public only; no direct table access; no cycle; authorisation, transaction boundaries and data ownership preserved; graph, register and documentation updated; `importlinter.ini` regenerated without weakening other restrictions; regression tests added and all checks rerun.
* **Enforcement:** `gen/gen_arch.py` DEPS has `M3: [M2, M5]` and asserts that M2 does not list M3. The regenerated `contracts/importlinter.ini` (15 contracts) differs from V0.2.2 only in the m3-boundary contract. `backend/tests/test_m3_m2_edge.py` checks the boundary, the absence of `student_profile` in M3, the acyclic graph and the pin behaviour.
* **Not changed:** the OpenAPI contract and `schema.sql`.
