---
title: "Developer Handoff Checklist V0.2"
subtitle: "AI Smart University Assistant: what each person does, by when, and how we know it is done"
date: "29 November 2026"
---

Times are Istanbul time. Code freeze is **5 Dec 18:00** and the deadline is **6 Dec**. Hours are planning estimates (Blueprint §11.4). **Every redistributed item is Proposed** and needs Mustafa's agreement and the agreement of the person named; those items are marked *(proposed)*.

# 1. Decisions needed before or during coding

| By | Owner | Decision | Unblocks |
|---|---|---|---|
| 30 Nov 12:00 | Mustafa | Upload the Term Project Announcement and Chapter 6 | PA-10 rubric check (currently limited) |
| 30 Nov 18:00 | Mustafa | Record formal approval of ADR-002 and ADR-003 (stack selected by the architect under delegation) | Formal status only; coding starts anyway |
| 30 Nov 18:00 | Mustafa | Record formal approval of ADR-007 (Ollama, Qwen3, $0) | Formal status only |
| 30 Nov 18:00 | Mustafa | Canonical repository and requirements baseline (ADR-019) | First commit |
| 30 Nov 20:00 | Raneem, Ahmad, Mahmoud | Freeze `openapi.yaml` 0.2.0 and `schema.sql` V0.2 after review | All coding |
| 30 Nov | Mustafa and each person | Approve or reject the proposed redistribution (Section 3) | Section 3 assignments |
| 1 Dec | Mustafa | Account provisioning with no password change (ADR-013), single-admin verification (ADR-021), demo host = RTX 5070 machine (ADR-017) | M1, M5, demo |
| 1 Dec | Faisal | Cohort for programme 0911001 (ADR-020) | Real curriculum |
| 2 Dec | Abdulilah | Evaluation thresholds (BD-14) | Model selection |
| 3 Dec | Raneem | Model selection (4B or 8B) from recorded MEAS results | FR-11 evidence |

# 2. Setup instructions (everyone who runs code)

## 2.1 Prerequisites

Git, Docker Desktop (or Docker Engine with Compose v2), Python 3.12, Node.js 20 LTS. On the demo machine only: the NVIDIA driver for the RTX 5070 and Ollama.

## 2.2 Backend and database

1. Clone the canonical repository (once ADR-019 is decided) and copy `infra/.env.example` to `infra/.env`. Never commit `.env`.
2. `docker compose -f infra/docker-compose.yml up -d db` starts PostgreSQL 16.
3. `cd backend && python -m venv .venv && . .venv/bin/activate && pip install -e .[dev]`
4. `alembic upgrade head`, then `psql … -f database/schema_smoke_test.sql` (17 PASS lines) and `python database/concurrency_test.py` (5 PASS).
5. `APP_ENV=development python -m app.cli seed --profile dev` loads the three reference sets (DEV SEED label) and the two synthetic students. The reference script is `tools/seed_dev.py`.
6. `python -m app.cli create-user --email admin@example.test --role admin` creates an admin. `reset-password` and `disable-user` revoke sessions.
7. `uvicorn app.main:app --reload` and check `GET /api/v1/health`.
8. For local HTTP development only: `APP_ENV=development`, `APP_ORIGIN=http://localhost:5173`, `COOKIE_SECURE=false`. The backend refuses `COOKIE_SECURE=false` in any other combination. Use Chrome or Firefox; Safari will not keep Secure cookies on HTTP.

## 2.3 Frontend

1. `cd frontend && npm ci`
2. `npx openapi-typescript ../docs/03-architecture/openapi.yaml -o src/api/schema.d.ts`
3. Before the backend exists: `python tools/mock_server.py openapi/openapi.yaml 4010`, and point the Vite proxy at it. Choose a state with the header `Prefer: example=<name>` (names in Blueprint §8.2). The mock enforces CSRF (403), missing If-Match (428) and stale If-Match (412).
4. `npm run dev`. Every unsafe request sends `X-CSRF-Token` (from the `sua_csrf` cookie) and, for edits, `If-Match` with the ETag received. On 412, reload the resource and show "This item changed in another tab".

## 2.4 Ollama (Raneem; and the demo machine)

1. Install Ollama; check `ollama --version` and `nvidia-smi`.
2. `ollama pull qwen3:4b` and `ollama pull qwen3:8b`; check `ollama list`.
3. Keep the default loopback binding. **Never set `OLLAMA_HOST=0.0.0.0`, never forward or publish port 11434.**
4. Native backend: `LLM_PROVIDER=ollama`, `LLM_BASE_URL=http://127.0.0.1:11434`, `LLM_MODEL=qwen3:4b`, `LLM_TIMEOUT_S=30`, `LLM_NUM_CTX=8192`, `LLM_KEEP_ALIVE=30m`.
5. Docker backend: Option A (recommended) `LLM_BASE_URL=http://host.docker.internal:11434` with `extra_hosts: ["host.docker.internal:host-gateway"]`; Option B a compose service `ollama` with a GPU reservation and no `ports:` entry, `LLM_BASE_URL=http://ollama:11434`.
6. Check `ollama ps` (100% GPU) and `/health` (`llm_provider: ok`). Without Ollama, set `LLM_PROVIDER=fake` for development; the assistant then returns fixed outputs and never counts as RAG.

# 3. Per-role checklist

## Ahmad, Backend (48 h, no slack)

- [ ] **1 Dec:** Repository skeleton, Docker Compose, CI (ruff, `lint-imports`, schema smoke and concurrency tests, pytest with PostgreSQL), Alembic baseline equal to `schema.sql` V0.2 (triggers and exclusion constraints via `op.execute`), CLI `create-user`, `reset-password`, `disable-user`. *Done when* `docker compose up` serves `/api/v1/health`, CI is green and the migration applies to an empty database.
- [ ] **1 Dec (by 12:00 for the contract, end of day for the code):** **M5 minimum shared contract**: `reference.public` (`get_published`, `get_grading_scheme`, `get_curriculum`, `get_period`, `list_applicable_regulation_versions`) with frozen DTOs, and `app.cli seed --profile dev|demo` ported from `tools/seed_dev.py`. *Done when* Raneem's M7 and Ahmad's M3/M6 code can read seeded published data.
- [ ] **1 Dec:** M1 sign-in, logout, sessions, session-bound CSRF, Origin check, lockout. *Done when* TC-21 passes (old cookie → 401 after logout), ATC-SEC-01 (login without matching Origin → 403), ATC-SEC-02 (logout without CSRF token → 403 with a session, 204 without), ATC-SEC-03 (`reset-password` revokes sessions), the 5th failure locks the account but the response stays the generic 401.
- [ ] **2 Dec:** M2 profile, M3 records and attempts, M4 timetable and conflicts, all with the per-student lock and compare-and-update. *Done when* responses match the schemas, the authorisation matrix shows 0 cross-student leaks, missing If-Match → 428, stale → 412.
- [ ] **2 Dec:** M5 admin lifecycle (import, edit, validate, verify, return to draft, publish, archive) with If-Match. *Done when* published content edits are rejected, two publishes of one key cannot both succeed, and verifier and citation are required.
- [ ] **3 Dec:** M6 port of `reference_impl/sua_domain/gpa.py` and `graduation.py`. *Done when* the ported `reference_impl` tests pass unchanged, plus GD-01 to GD-07.
- [ ] **3 Dec:** M10 API (generate, edit, save, revise, revalidation on read) and M11 dashboard, unless reassigned to Abdulilah *(proposed)*. *Done when* P-01 to P-10 pass, saving an overlapping plan returns 409 `PLAN_PERIOD_OVERLAP`, a slot change returns `affected_saved_plan_ids`, and the dashboard shows next sessions and the stale-plan flag.
- [ ] **4 Dec:** Integration with the frontend; defect fixing.

## Mahmoud, Frontend (43 h; about 39 if Ghina builds the components)

- [ ] **30 Nov to 1 Dec:** Vite + React + TS + Tailwind scaffold from the starter template, generated client, sign-in, CSRF and ETag handling, against `tools/mock_server.py`. *Done when* sign-in works against the mock, a forced 412 shows the reload message, and the typecheck passes in CI.
- [ ] **By 1 Dec 12:00:** report any blocking familiarity problem with React/TypeScript to Raneem (R-STACK). This re-plans work; it does not reopen ADR-002.
- [ ] **2 Dec:** Dashboard, records and attempts, timetable grid with conflict highlighting.
- [ ] **3 Dec:** GPA (available; unavailable with a separate partial-estimate panel, exclusions and provisional facts), graduation (unresolved, outstanding, ignored completion records), assistant (answered with citations, insufficient, conflicting, clarification, degraded banner with passages and no answer text), planner (stale-plan warning and "regenerate" action).
- [ ] **4 Dec:** Profile, admin reference list, editor and lifecycle actions; switch to the real backend.
- [ ] **4 Dec:** *Done when* every API state is shown and a keyboard-only pass of the main flows works. No "change password" link exists.

## Raneem, Architect (36 h)

- [ ] **30 Nov:** Review the V0.2 contracts with Ahmad and Mahmoud, apply fixes, tag the freeze; prepare the frontend starter template and the M2 FastAPI pattern module.
- [ ] **2 to 3 Dec:** M7 retrieval (OR query), M8 adapters (`ollama`, `openai_compatible`, `fake`, `disabled`), M9 assistant with claim validation and answer construction. *Done when* the semantic rules of Blueprint §7.1 hold in API tests, a timeout gives `degraded_cited_passages` within 32 s, Ollama stopped gives `provider_error`, and no identifiers appear in the adapter payload (TC-33).
- [ ] **3 Dec:** MEAS-01 to MEAS-08 on the RTX 5070 machine for `qwen3:4b` and `qwen3:8b`, with Abdulilah. Record the raw results, then select the model by the rule in Blueprint §7.6.3.
- [ ] **Ongoing:** Review every PR that changes `openapi.yaml`, `schema.sql` or `importlinter.ini`.
- [ ] **3 to 5 Dec:** Detailed UML (class, sequence, state machine, component, deployment) from the implemented code; SAD.

## Abdulilah, QA (about 35 h; 29 without the optional items)

- [ ] **1 Dec:** Port the `reference_impl` tests and the golden cases of Blueprint §6.1 to §6.4 into `backend/tests/unit/` before the engines exist.
- [ ] **2 Dec:** API, authorisation-matrix (every operation × role × owner or other student) and concurrency tests ATC-CON-01 to 04 (two tabs → one 412; no If-Match → 428; concurrent plan saves → one 409; slot change → plan stale). Confirm the evaluation thresholds (BD-14).
- [ ] **3 Dec** *(proposed, optional)*: Port the M10 planner domain and M11 composition from `reference_impl`, under Ahmad's review.
- [ ] **3 to 4 Dec:** Run MEAS-05 to MEAS-07 and the full evaluation with Raneem; report status accuracy, recall@6, citation integrity, semantic correctness and unsupported-claim rate separately; store outputs as test artefacts only.
- [ ] **5 Dec:** Playwright flows (3 to 5), performance (QAS-11), restore (QAS-12), traceability FR → TC → evidence. *Done when* every claimed result comes from a recorded run.

## Faisal, BA (about 24 h)

- [ ] **1 Dec:** Verify each of the four grade facts per code (AR-01, AR-07, AR-08) and the policies (AR-03, AR-09, AR-10) against the official regulation, recording the source per row and per fact.
- [ ] **1 to 2 Dec:** Transcribe the 0911001 curriculum and regulation sections into the import format (`database/import-formats/`). Mark anything not verified as provisional or unresolved.
- [ ] **2 Dec:** Evaluation set of 30 items (`tests/eval/assistant_eval.yaml`) with at least 10 paraphrases, 5 of them held out from the synonym list, and expected answer facts for semantic review.
- [ ] **3 Dec:** Candidate synonym list (Blueprint §7.4.1); proposed BA V1.2 changes through change control (including "password reset by administrator only").

## Ghina, UX/UI (21 h)

- [ ] **1 Dec:** Wireframes for all screens, including the partial-estimate GPA, degraded assistant, stale plan, "changed in another tab" and synthetic-data states.
- [ ] **2 to 3 Dec** *(proposed)*: Tailwind presentational components.
- [ ] **4 to 5 Dec:** Usability sessions (TC-35) and accessibility review (TC-39), with findings recorded.

## Mustafa, PM (about 18 h)

- [ ] **30 Nov to 1 Dec:** The decisions in Section 1; approve or reject the proposed redistribution with each person.
- [ ] **Daily:** A 15-minute check against the critical path (Blueprint §11.5). A scope reduction is made only by explicit approval with the impact from Blueprint §11.8.
- [ ] **5 to 6 Dec:** Final report assembly; the AI Usage Statement records the AI-assisted drafting of the architecture documents, the human reviewers, and the runtime use of Qwen3 through Ollama.

## Ghaith, Finance (about 8 h)

- [ ] **1 Dec:** Feasibility and cost note: $0 API cost, existing demo machine, no hosting cost (Blueprint §7.7).
- [ ] **Only if the contingency is triggered:** privacy review of a free-tier hosted provider (retention, training use, transfer, PR-09) with Raneem. No paid billing.
- [ ] **1 to 2 Dec:** Help Faisal with data entry.

# 4. Shared rules (every branch)

1. Behaviour matches `openapi.yaml` 0.2.0. A contract change needs a PR reviewed by Raneem.
2. Only synthetic student data. No real names, student numbers or identity numbers.
3. No module dependency outside the **19** allowed edges; `lint-imports` passes.
4. AI never computes GPA, graduation status or schedules (ADR-008).
5. Do not describe the degraded fallback, the `fake` adapter or any pre-generation result as RAG functionality.
6. Every edit sends `If-Match`; every unsafe request sends `X-CSRF-Token`.
7. Put the FR and TC IDs in every PR description.
8. No secrets committed. The local model needs no key; `LLM_API_KEY` exists only for the contingency and stays in `.env`.
9. Never expose port 11434 outside the machine or the internal Docker network.

# 5. Release priority

| Tier | Contents |
|---|---|
| 1. Stable, start now | Schema and tests, OpenAPI conventions, M1 to M4, M6, M10, M11 contracts, import format, dev seed, mock server, import-linter, executable specifications |
| 2. Minor human decisions | Mustafa's formal approvals (ADR-002, 003, 007), ADR-013, ADR-017, ADR-019, ADR-021, evaluation thresholds, synonym list owner, redistribution consent |
| 3. Blocked by data or provider | Real complete GPA (Faisal's verification), 0911001 curriculum and cohort, real regulation corpus, final model (MEAS on the RTX 5070), FR-11 evidence (evaluation run) |

# 6. Handoff package

`SUA_Developer_Handoff_V0.2.zip` contains: the Blueprint, ADR register, this checklist, the PA-01 to PA-10 correction register, `CHANGELOG_V0.2.md` and `Validation_Report_V0.2.md` (docx and markdown); `openapi/openapi.yaml`; `database/` (schema, smoke test, concurrency test, import formats); `seed/synthetic/`; `tools/` (seed, mock server, mock smoke test); `contracts/importlinter.ini`; `reference_impl/`; `eval/`; `diagrams/` (sources and rendered); `gen/` (generators, checks and their JSON results).
