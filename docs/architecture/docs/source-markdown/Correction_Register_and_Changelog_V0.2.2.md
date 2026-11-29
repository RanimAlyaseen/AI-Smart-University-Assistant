---
title: "Correction Register and Changelog V0.2.2"
subtitle: "PA-11 to PA-22: what changed since the V0.2 handoff, the evidence, and the Windows setup"
date: "29 November 2026"
---

This document replaces the V0.2.1 correction patch. It is cumulative: PA-11 to PA-15 (V0.2.1) and PA-16 to PA-22 (V0.2.2, after the Phase 3 review, internal score 95/100).

**What the status words mean**

* "Addressed" means addressed in the design, the contracts and the reference code. It never means implemented in the application or approved.
* "Executed" means a recorded run in the architect's Linux sandbox.

**Out of scope.** No architecture was redesigned. The stack is unchanged, and so is the database schema. The OpenAPI contract changed only in documentation (version 0.2.2, see §1). GitHub was not modified.

# 1. Correction register

| ID | Correction required | What changed | Evidence (kind) | Status |
|---|---|---|---|---|
| PA-11 | Merge overlapping availability windows; no overlapping sessions | `planner.py` merges overlapping and touching windows (`_merge`) before subtracting busy time; `_assert_no_overlap` enforces the invariant | P-11 to P-16 including 300 randomised cases (reference code) | Addressed (V0.2.1) |
| PA-12 | Scalable exact graduation allocation; 40 to 60 course tests; runtime recorded | Union-find components; direct resolution where no course is shared; memoised search only for real overlap; node budget per component | `test_graduation_pa12.py`; measurement in §2 (reference code) | Addressed (V0.2.1) |
| PA-13 | M4 reports affected plans without calling M10 | Orchestration workflow W1 (`app.workflows.timetable_change`); no module imports W1 | Cycle check; 15 import-linter contracts kept, 8 of 8 seeded violations caught; ORCH-01 (architecture, specification) | Addressed (V0.2.1) |
| PA-14 | Portable gate, env variables, isolated databases, honest exit codes, Windows setup | `tools/run_gate.py`; fixed `check_consistency.py`; `requirements-dev.txt`; PowerShell steps (§4) | Gate reports FAIL and exit 1 on any failed item; final run in §3 | Addressed (V0.2.1) |
| PA-15 | Report headings from the announcement | Superseded by PA-19 | | Closed by PA-19 |
| **PA-16** | SAD §2.4 must match Blueprint §3: A 77, B 80, C 41, D 51; A selected despite the lower preliminary score; B is not the selection | SAD §2.4 rewritten from Blueprint §3.2 to §3.6. The matrix, sensitivity analysis and rationale are unchanged. | Text check against the Blueprint (consistency) | Addressed |
| **PA-17** | `credit = not_eligible` must not be treated as possibly countable; separate ineligible from unresolved; tests incl. courses outside the curriculum | `graduation._units`: a course with confirmed ineligible credit is excluded whatever its completion state and whether or not it is in the curriculum. It never becomes a unit, never adds to `unresolved_ects` and never satisfies a requirement. Its ECTS go to `ineligible_ects` with the note `credit_not_eligible_ignored`. | 7 tests in `test_graduation_pa17_pa18.py`: eligible, unresolved, not eligible in the curriculum, not eligible with unresolved completion, outside the curriculum (eligible vs not eligible), ECTS group, duplicate with an eligible equivalent (reference code) | Addressed |
| **PA-18** | Deterministic allocation witness; no course twice; codes match statuses; consistent overall status; alternatives explained; OpenAPI enums | New `_allocate_witness` returns, per course requirement, `(status, reason, allocated course codes)` from **one** allocation. That allocation maximises first the requirements met if every unresolved course counted, then those met by certain courses. The status is computed from exactly the allocated courses. A normalisation step keeps the witness minimal and asserts that no status changes. Outstanding groups that share courses get the reason `alternative_allocations_possible`. The overall status rule (Blueprint §6.3 step 10) is unchanged. | 9 tests: the PA-04 witness, minimality, ECTS groups, the alternative-allocation reason, certain-course preference, no witness under the budget limit, enums, and a **300-case brute-force property test**. That test checks four things: no course twice, codes match status, the (met, met-with-certain) optimum, and an exact overall outcome (reference code). | Addressed |
| **PA-19** | Use the instructor's headings 5.5 to 5.14; deliverables include the PDF report, slides and a video of two minutes at most; state who verified the announcement | SAD §10 and §11 and the rubric checklist V0.2 use the headings. The deliverables table includes the video. The text states that the supervising reviewer verified the announcement directly, and the architect did not. | Document review | Addressed |
| **PA-20** | Readable diagrams; landscape where needed; keep sources and vectors; clarification branch in SD-06 | Seven wide diagrams are on landscape pages in the DOCX (`build/layout.py`). Sequence diagrams now widen to fit every label (SD-02 and SD-03 labels were clipped). SD-06 has a `clarification_needed` alt branch. SD-03 and CD-02 show the PA-17 and PA-18 changes, including a new `RequirementResult` class. SVG, PNG and editable sources are updated together. | Visual check of rendered pages | Addressed |
| **PA-21** | AI register: Claude, ChatGPT, the human architect (only where actually performed), Qwen3 pending | AI assistance register V0.2 and SAD §11.6 and §13 rewritten. No human verification is recorded, because none has been reported. | Document review | Addressed |
| **PA-22** | Validate Docker-to-host Ollama on Windows; no assumption about `host.docker.internal` and loopback; PostgreSQL and Ollama private; Windows setup creates the database and applies the schema before seeding; record unexecuted checks | SAD §7.1 marks Option A "to be validated", with an ordered fallback list. New §7.4 lists environment checks ENV-01 to ENV-07 as **NOT EXECUTED**. New `tools/init_dev_db.py` creates the database and applies `schema.sql`; it refuses a non-empty database unless `--reset` is given with `APP_ENV=development`. The Windows steps (§4) run it before the seed. The gate now uses the same path (G7a). | Executed on Linux: create, refuse when non-empty, seed, refuse `--reset` outside development, reset in development. Gate G7a and G7 pass. **Not executed on Windows.** | Addressed in design; Windows checks pending |

**OpenAPI 0.2.2 (documentation only, no shape change)**

* `RequirementResult.allocated_course_codes` now describes the witness.
* `reason` lists `alternative_allocations_possible` among its examples.
* The `Health` example version is corrected.
* 40 paths, 56 operations and 63 schemas, as before.

# 2. Graduation scalability, re-measured after PA-17 and PA-18

Measured with `python eval/graduation_scalability.py <old graduation.py> eval/graduation_scalability_results.json` on the architect's sandbox (Python 3.13, x86_64), best of 5 runs. "V0.2" is the original V0.2 code run on the same inputs. Realistic cases include three overlapping elective groups, a capstone, an internship and two equivalencies.

| Case | Expected | Current (V0.2.2) status | Current time (best of 5) | V0.2 status | V0.2 requirements at search limit | V0.2 time |
|---|---|---|---|---|---|---|
| 16 completed compulsory courses (flat) | estimated_satisfied | estimated_satisfied (correct) | 0.2 ms | estimated_satisfied (correct) | 0 | 903.09 ms |
| 18 completed compulsory courses (flat) | estimated_satisfied | estimated_satisfied (correct) | 0.23 ms | unresolved (wrong) | 18 | 606.45 ms |
| 20 completed compulsory courses (flat) | estimated_satisfied | estimated_satisfied (correct) | 0.27 ms | unresolved (wrong) | 20 | 733.04 ms |
| 40 completed compulsory courses (flat) | estimated_satisfied | estimated_satisfied (correct) | 0.62 ms | unresolved (wrong) | 40 | 1105.02 ms |
| 60 completed compulsory courses (flat) | estimated_satisfied | estimated_satisfied (correct) | 0.99 ms | unresolved (wrong) | 60 | 1610.34 ms |
| realistic 40+16+1 courses, overlapping tracks, all requirements met | estimated_satisfied | estimated_satisfied (correct) | 2.1 ms | unresolved (wrong) | 44 | 980.17 ms |
| realistic 40+16+1 courses, overlapping tracks, equivalencies, complete | unresolved | unresolved (correct) | 1.46 ms | unresolved (correct) | 44 | 1122.7 ms |
| realistic 40+16+1 courses, 5 missing, 3 unresolved electives | unresolved | unresolved (correct) | 1.33 ms | unresolved (correct) | 44 | 1132.99 ms |
| realistic 60+16+1 courses, overlapping tracks, all requirements met | estimated_satisfied | estimated_satisfied (correct) | 1.71 ms | unresolved (wrong) | 64 | 1300.03 ms |
| realistic 60+16+1 courses, overlapping tracks, equivalencies, complete | unresolved | unresolved (correct) | 1.98 ms | unresolved (correct) | 64 | 1367.11 ms |
| realistic 60+16+1 courses, 5 missing, 3 unresolved electives | unresolved | unresolved (correct) | 3.05 ms | unresolved (correct) | 64 | 1630.28 ms |

The current version returns the expected status in all 11 cases, in at most about 3 ms. The witness adds no measurable cost at this size. These are reference-code timings on one machine, not application timings.

# 3. Validation gate after V0.2.2

`python tools/run_gate.py` was run with `SUA_PG_ADMIN_DSN` set and `LINT_IMPORTS` pointing at the venv. Result: **OVERALL PASS, 16 PASS, 0 FAIL, 0 ERROR, 0 NOT RUN, exit 0.** The output is in `build/gate_output.txt` and `gen/gate_result.json`.

| Item | V0.2 | V0.2.2 |
|---|---|---|
| G1 OpenAPI structure | OK (0.2.0) | OK (**0.2.2**), 40 paths, 56 operations, 63 schemas |
| G2 examples | 26 / 26 | 26 / 26 |
| G3 semantic checks | 30 | 31 (ORCH-01) |
| G4 to G6 database | pass | pass, isolated temporary databases |
| G7a dev database init | none | **new** (PA-22): `init_dev_db.py`, 22 tables, 33 FKs |
| G7 seed, G13 retrieval | pass | pass |
| G8 reference code | 31 | **65** |
| G9 cycle check | 19 edges | 19 module edges + 2 workflow edges, acyclic |
| G10 import-linter | 14 contracts, 5 violations | 15 contracts, 8 of 8 violations |
| G11 consistency | 27 | 27 |
| G12 mock server | 10 | 10 |
| G14 graduation scalability | none | all cases correct |

**Still NOT EXECUTED:**

* MEAS-01 to 08 (Ollama and Qwen3);
* ENV-01 to ENV-07 (SAD §7.4);
* any application test;
* Alembic equivalence;
* the official-rule checks;
* the Windows setup steps.

# 4. Windows PowerShell setup (corrected for PA-22)

These steps have **not been run on Windows** (ENV-06). Abdulilah confirms them on the first Windows machine.

```powershell
# 1. Prerequisites: Python 3.12 ("Add to PATH"), Git, Docker Desktop (WSL 2 backend), Ollama for Windows.
cd C:\work\sua-release                       # the unzipped release package (handoff folder)

# 2. Virtual environment and tools
py -3.12 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass   # only if activation is blocked
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt

# 3. PostgreSQL 16 in Docker, bound to localhost only (never 0.0.0.0)
docker run -d --name sua-pg -e POSTGRES_PASSWORD=devpass -p 127.0.0.1:5432:5432 postgres:16
$env:SUA_PG_ADMIN_DSN = "host=localhost port=5432 user=postgres dbname=postgres"
$env:PGPASSWORD = "devpass"

# 4. Create the development database and apply the schema BEFORE seeding (PA-22)
python tools\init_dev_db.py --db sua_dev
#    to start again (development only):  $env:APP_ENV="development"; python tools\init_dev_db.py --db sua_dev --reset

# 5. Development seed (refuses unless APP_ENV=development)
$env:APP_ENV = "development"
python tools\seed_dev.py "host=localhost port=5432 user=postgres dbname=sua_dev password=devpass" .

# 6. Validation gate (creates and drops its own temporary databases)
$env:LINT_IMPORTS = "$PWD\.venv\Scripts\lint-imports.exe"
python tools\run_gate.py
if ($LASTEXITCODE -ne 0) { Write-Host "Gate did not pass: read gen\gate_result.json" }

# 7. Mock API for frontend work
python tools\mock_server.py openapi\openapi.yaml 4010

# 8. Ollama: keep it private. Do NOT set OLLAMA_HOST=0.0.0.0; keep 11434 closed in Windows Defender Firewall.
ollama pull qwen3:4b
ollama list
# ENV-01 (record the result; do not assume it works):
docker run --rm curlimages/curl:8.10.1 -s -o /dev/null -w "%{http_code}" http://host.docker.internal:11434/api/tags
```

If ENV-01 does not return 200, follow the fallback order in SAD §7.1. Graphviz (`winget install graphviz`) is needed only to regenerate the diagrams.

# 5. Documents and files affected

| Item | Change |
|---|---|
| `reference_impl/sua_domain/graduation.py` | V0.2.2: PA-17 exclusion, PA-18 witness (`_allocate_witness`); `_allocate` kept as a compatibility wrapper |
| `reference_impl/tests/test_graduation_pa17_pa18.py` | **New**: 19 tests (65 in the suite) |
| `eval/graduation_scalability.py` and results | Re-run; the key renamed to `current` |
| `gen/gen_openapi.py`, `openapi/openapi.yaml` | 0.2.2, documentation only |
| `tools/init_dev_db.py` | **New** (PA-22) |
| `tools/run_gate.py` | G7a uses `init_dev_db.py`; relative `LINT_IMPORTS` paths are resolved |
| UML | SD-03, SD-06 and CD-02 changed; all sequence diagrams re-rendered (no clipped labels) |
| SAD | V0.2 (supersedes V0.1) |
| Rubric checklist, AI register, traceability matrix | V0.2 |
| Blueprint V0.2 §6.3 | Step 4 and 5 (pessimistic and optimistic runs) are **superseded** by the witness in §1 (PA-18). Step 2 now has the PA-17 exclusion. The Blueprint text was not rewritten; this register is authoritative until it is re-issued. |
| ADR register V0.2 | Unchanged since V0.2.1 (ADR-001 W1 note, ADR-020 cohort note) |

# 6. Who must act

| Person | Action |
|---|---|
| Ahmad | Port `graduation.py` V0.2.2 with its tests; fill `RequirementResult.allocated_course_codes` from the witness; slot writes through W1; run ENV-01, ENV-03 and ENV-04 on the demo machine |
| Mahmoud | Show `allocated_course_codes` and the reason `alternative_allocations_possible` ("one of these groups is outstanding"); show `clarification_needed`; regenerate types from 0.2.2 (no shape change) |
| Abdulilah | Port the PA-17 and PA-18 tests; run the Windows steps (ENV-06) and the restore (ENV-07) |
| Raneem | ENV-01, ENV-02 and ENV-05 with MEAS-01 to 08; UML reconciliation with the code |
| Faisal | Which grade codes give `not_eligible` credit; the 2023–2024 cohort for 0911001 |
| Mustafa | Approvals (HV-01, HV-02); canonical repository |
