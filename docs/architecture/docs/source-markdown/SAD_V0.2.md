---
title: "Software Architecture Document (SAD) V0.2"
subtitle: "AI Smart University Assistant: design baseline for implementation (5.7 Software Design, 5.8 Technical Architecture, 5.9 Alternative Approaches)"
date: "29 November 2026"
---

# 0. Document control

| Item | Value |
|---|---|
| Document | Software Architecture Document (SAD), version 0.2: **design baseline for implementation** |
| Phase | Phase 3. V0.1 was reviewed by the Principal Architect (internal score 95/100) and accepted for implementation with corrections PA-16 to PA-22, which V0.2 applies. Architecture redesign stops here. |
| Owner | Raneem, System Architect (data model, permissions, architecture and APIs, BA V1.1 §27) |
| Prepared with | Claude (drafting, specifications, UML, reference code, validation scripts) and ChatGPT (architecture supervision and review), under Raneem's direction. See Section 13 and the AI assistance register. |
| Baseline | Blueprint V0.2 ("Blueprint"), Architecture Decision Register V0.2 ("ADR"), `schema.sql` V0.2 (unchanged), `openapi.yaml` **0.2.2**, correction patch V0.2.2 (PA-11 to PA-22) |
| Status | Accepted by the Principal Architect's review as the implementation baseline. **No formal approval by the decision owner (Mustafa) is recorded**, and no part of the application is implemented. |
| Companion files | `Architecture_Traceability_Matrix_V0.2.xlsx`, `Rubric_Coverage_Checklist_V0.2`, `AI_Assistance_and_Human_Verification_Register_V0.2`, `Correction_Register_and_Changelog_V0.2.2`, `diagrams/` (SVG and PNG), `uml-src/` (editable sources). The release `README.md` lists the canonical version of every artifact. |

**Changes from V0.1:** §2.4 corrected (PA-16); §3.4 and §4.3 graduation witness and credit eligibility (PA-17, PA-18); §4.6 clarification branch (PA-20); §7 deployment readiness (PA-22); §10 and §11 use the instructor's headings (PA-19); §11.6 and §13 AI roles (PA-21); wide diagrams on landscape pages (PA-20).

**Three words are used carefully in this document.**

* **Designed** means specified in this SAD, the Blueprint and the contracts. It does **not** mean implemented.
* **Executed** means a check that was actually run, with recorded output (contract checks, database tests, reference code tests). The runs are listed in the correction register and changelog V0.2.2.
* **Implemented** is not used for any part of the application, because no application code exists yet.

# 1. Introduction

## 1.1 Purpose

This SAD describes the architecture of the AI Smart University Assistant in the form that the course asks for in Sections 5.7, 5.8 and 5.9 of the term project brief. It gives developers UML they can build from today, and gives the report its architecture chapter.

The UML here is drawn **before** the code. It will be reconciled with the implemented code before final submission (Section 12), and every diagram that changes will be marked.

## 1.2 Scope

The system is a web application for students of one programme. It covers:

* course records and grades;
* GPA calculation;
* graduation progress;
* a weekly timetable with conflict detection;
* study plans;
* a dashboard;
* a regulation assistant that answers from approved university documents using a local language model (RAG).

Administrators maintain versioned academic reference data: grading schemes, curricula and regulations. All student data in the prototype is synthetic, and there is no integration with the university's student information system.

## 1.3 How this document relates to the Blueprint

The Blueprint (38 pages) holds the detailed implementation specifications. They include:

* the algorithms, golden cases and table catalogue;
* the security checklist;
* the effort estimates.

This SAD does not repeat them. It gives the architectural views and points to the Blueprint section that holds the detail, written as "(Blueprint §6.3)".

| Need | Where |
|---|---|
| Why this architecture and stack (alternatives, weighted matrix, sensitivity) | Blueprint §3; summarised in Section 2.4 |
| Module responsibilities, owned tables and public functions | Blueprint §4.3, updated by the correction patch for W1 |
| Database tables, constraints, cardinalities and indexes | Blueprint §5, `database/schema.sql` |
| Algorithms (GPA, conflicts, graduation, planner) | Blueprint §6, `reference_impl/` |
| RAG pipeline and evaluation | Blueprint §7 |
| REST API contract | Blueprint §8, `openapi/openapi.yaml` 0.2.2 |
| Security and privacy checklist | Blueprint §9 |
| Team responsibilities and estimates (all Proposed) | Blueprint §11 |

## 1.4 Readers

| Reader | Read first |
|---|---|
| Backend developers (Ahmad; Raneem for M7 to M9) | Sections 3, 4, 6, 8 |
| Frontend developer (Mahmoud) and UX (Ghina) | Sections 4 and 5: sequence and state machines show every state the UI must render |
| QA (Abdulilah) | Sections 5 and 9: invalid transitions and the traceability to test cases |
| BA (Faisal) | Sections 3.3, 8.1 and 11.2: policies and data that need verification |
| PM (Mustafa) and finance (Ghaith) | Section 11: inputs for planning, estimation, feasibility and the AI Usage Statement |
| Instructor and Principal Architect | Sections 2, 9 and 10 |

# 2. Architecture summary (5.8 Technical Architecture)

## 2.1 System context

A **student** and an **administrator** use the application through a web browser.

The **backend** has two kinds of storage and one model service:

* a **PostgreSQL** database for records and reference data;
* PostgreSQL full-text search for regulation passages;
* a **local language model** (Qwen3 served by Ollama) for the assistant.

No external service receives student data. With a local model, no question leaves the demo machine. The system context diagram is `diagrams/system-context.png` in the V0.2 package (Blueprint §4.1).

## 2.2 Architectural style

The system is a **modular monolith**: one backend deployable split into twelve modules (M1 to M12), plus one orchestration workflow (W1). Each module owns its tables and exposes a small `public` Python interface. Other modules may call only that interface, and only along the 19 allowed dependency edges. Inside every module there are three layers, and a module may only call downward:

1. API router;
2. service;
3. repository or pure domain functions.

![Module dependency graph V0.2.1 with the W1 orchestration workflow](diagrams/module-dependencies.png)

The graph is acyclic. It is generated from one `DEPS` table, together with the import-linter contracts that will check the real code: 15 contracts, all kept on a stub of the planned layout. All 8 seeded violations are detected.

**W1, the timetable change workflow, is new in V0.2.1 (PA-13).**

* **The problem.** A timetable change must report which saved study plans it affects. That information belongs to M10, but M10 already depends on M4. If M4 called M10, the graph would have a cycle.
* **The solution.** W1 sits above both modules. It saves the slot through M4, then asks M10 for the affected plans, inside one transaction under the student's lock.
* **The rules.** No module may import `app.workflows`, and M4 never calls M10.

## 2.3 Technology stack

These choices were selected by the architect under the Principal Architect's delegation. **Formal approval by Mustafa is pending** (ADR-002, ADR-003).

| Layer | Choice | Why (short; Blueprint §3 and ADR-002 to ADR-007) |
|---|---|---|
| Frontend | React, TypeScript, Vite, Tailwind | Typed client generated from OpenAPI; component reuse; large ecosystem |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2.0 (synchronous), Alembic | Decimal arithmetic for GPA; Pydantic validation; OpenAPI 3.1 contract; simple synchronous transactions |
| Database | PostgreSQL 16 | Exclusion constraints for overlaps, advisory locks, full-text search, triggers for row versions |
| AI runtime | Ollama with Qwen3 4B (8B evaluated) | $0 local inference, no student data leaves the machine. **The model is not selected**: measurements MEAS-01 to 08 are NOT EXECUTED |
| Deployment | Docker Compose, Caddy (HTTPS), GitHub Actions CI | Reproducible local-first demo (Section 7) |
| Tests | pytest, limited Playwright | Domain tests without a database; API tests against PostgreSQL |

## 2.4 Architectural alternatives and justification (5.9 Alternative Approaches)

Blueprint §3 compares **four** alternatives with six weighted criteria (schedule 25, team capability 20, requirement fit 20, testability 15, maintainability 10, operations and cost 10). The matrix, the scores and the sensitivity analysis are preserved **unchanged** (PA-16):

| ID | Alternative | Weighted score (skills unconfirmed) |
|---|---|---|
| A | Modular monolith with a React single-page application and a REST API | **77** |
| B | Server-rendered modular monolith (Jinja2 templates with HTMX) | **80** |
| C | Microservices | 41 |
| D | Backend-as-a-Service (hosted auth and database, serverless functions) | 51 |

**Alternative A is selected, although its preliminary score is 3 points lower than B's** (Blueprint §3.6, ADR-001 to ADR-003). Alternative B is **not** the selected architecture.

* **Why the scores are kept.** No score was adjusted to favour the selection. B's lead came entirely from unconfirmed familiarity assumptions in C1 and C2. Without them (nobody has confirmed Jinja2 or HTMX either), B scores 71, and A leads in the sensitivity cases where frontend skills are confirmed (86 vs 80).
* **Deciding factors that do not depend on skills:**
  1. Parallel development: the frozen OpenAPI contract and the mock server let frontend and backend start together on a six-day schedule.
  2. Interactive requirements: the timetable grid, planner session editing, the GPA and assistant states (requirement fit: A 5, B 4).
  3. Independent API testing of every rule and authorisation case without a browser (testability).
  4. Extensibility to later clients without rework (maintainability).
* **C and D are rejected under every weighting tested.** Both modular-monolith options keep one transaction for academic rules and plan validation, and module boundaries enforced in code with import-linter.
* **Residual risk R-STACK** (developer familiarity with React and TypeScript) is mitigated by the starter template, the FastAPI skeleton, the mock server and the reference implementations. Formal approval of ADR-002 and ADR-003 remains with Mustafa.

This SAD does not reopen the analysis.

## 2.5 Cross-cutting decisions developers must follow

| Concern | Decision | Reference |
|---|---|---|
| Ownership | Students reach their data only under `/me`. The server takes `student_id` from the session. Repositories always filter by it. Composite foreign keys reject cross-student references. A foreign id returns 404. | ADR-005, Blueprint §5.3, §9 |
| Concurrency | Strong ETag `"n"` from `row_version`. If-Match is required on 26 operations: missing → 428, stale → 412. Atomic compare-and-update. Per-student advisory lock for M3, M4 and M10 writes. Exclusion constraints on overlapping sessions and saved plans. | ADR-015, PA-02, PA-05 |
| Sessions and CSRF | Server-side revocable sessions. Session-bound CSRF token on every unsafe call. Origin check on login. One generic 401 for every login failure. No password-change endpoint: the admin CLI is used instead. | ADR-005, ADR-013, PA-07, PA-08 |
| Derived results | GPA, graduation and plan validity are computed on read and never stored. Each carries an `advisory` notice and the reference version stamp. | ADR-010 |
| AI safety | Only the question and public excerpts reach the model. The answer text is built by the backend from validated claims. Nothing is stored. If the provider fails, the assistant degrades to cited passages, labelled as degraded and never as RAG. | ADR-006, ADR-014, PR-17 |

# 3. Structural view: UML class diagrams (5.7 Software Design)

## 3.1 How the class diagrams were derived (and why they are not the ERD)

The ERD (Blueprint §5.1) shows **tables, columns and foreign keys**. The class diagrams below show the **object model the code will use**:

* entity classes with their **operations** and invariants;
* the **services**, **repositories**, **interfaces** and **value objects** around them;
* **navigability**, composition and aggregation, and realisation of interfaces;
* the **design patterns** (Strategy, Adapter, Repository).

Five rules keep them consistent with the contracts:

1. Every entity class in CD-00 maps to one table in `schema.sql` V0.2, or to a group of tables that is always handled together. For example, `GradingScheme` is `grading_policy` plus `reference_version`.
2. Attribute names are the column names. Enumerations are the CHECK constraint values.
3. Value objects (`GpaResult`, `GraduationAssessment`, `AssistantAnswer`, `Revalidation`) are the OpenAPI response schemas, and are **not** tables (ADR-010).
4. Service and public-interface operations are the functions in Blueprint §4.3 and the V0.2.1 additions: `timetable.public.save_slot`, `planner.public.affected_saved_plan_ids` and `workflows.timetable_change.save_slot`.
5. Stereotypes are used throughout:

| Stereotype | Meaning |
|---|---|
| «aggregate root» | Entity that owns other entities |
| «service» | Application service |
| «repository» | Persistence class |
| «interface» | Interface, shown with an italic name |
| «strategy» | Concrete strategy (pattern participant) |
| «adapter» | Adapter (pattern participant) |
| «value object» | Immutable result |
| «L3 domain, pure» | Pure function with no database or network access |

Fill colours separate entities, services, repositories, domain engines, value objects and pattern participants.

## 3.2 CD-00 Domain overview

![CD-00 Domain class diagram](diagrams/CD-00-domain-overview.png)

**What to read from it.**

* `UserAccount` composes its sessions, its profile, its course records, its completion records and its study plans. Deleting an account deletes them; composite foreign keys enforce this.
* `CourseRecord` composes `CourseAttempt`. **All attempts are kept** (BR-07): a repeat is a new attempt, not an overwrite.
* `ReferenceVersion` is the aggregate root of every reference set. Its kind decides whether it holds a `GradingScheme`, a `Curriculum` or a `RegulationDocument`. Versions can supersede each other.
* Facts marked "(+status)" have a verification status of verified, provisional or unresolved. Each of the four grade facts carries its own status (PA-03).
* `CompletionRecord` is declared for one curriculum version. After a curriculum pin change it is reported as ignored, not silently reused (PA-04).
* Elective groups may overlap: one course can belong to GRP-A and GRP-B. That is why graduation uses exact allocation (CD-02, SD-03).

## 3.3 CD-01 Identity, sessions and audit (M1, M12)

![CD-01 Identity and security classes](diagrams/CD-01-identity-and-security.png)

`AuthService` coordinates sign-in using these collaborators:

| Class | Role |
|---|---|
| `OriginGuard` | Login Origin / Sec-Fetch-Site check |
| `PasswordHasher` | Argon2id, with a dummy hash for unknown e-mails, so timing does not reveal accounts |
| `LoginRateLimiter` | Limits login attempts |
| `UserRepository` | Reads and writes accounts |
| `SessionRepository` | Stores only hashes of the session token and the CSRF token |

`CsrfGuard` protects every unsafe request after login. `AdminCli` provides `create-user`, `reset-password` and `disable-user`. A reset revokes every session of the account (PA-07). `AuditService` (M12) records security events without secrets.

## 3.4 CD-02 Records, GPA and graduation, with the Strategy pattern (M3, M6)

![CD-02 Records, GPA and graduation classes](diagrams/CD-02-records-gpa-graduation.png)

The two engines are **pure L3 domain classes**. They receive plain data from the services and return value objects, so they can be tested without a database (Blueprint §4.5).

**`GpaEngine`**

* It is the *context* of the **Strategy** pattern. It asks a `RepeatPolicy` which attempts count, and a `RoundingPolicy` how to display the result.
* `PolicyFactory` builds both policies from the published grading scheme, so changing a rule is a data change (NFR-07).
* A GPA is `available` only if every fact it needs is verified. Otherwise it is `unavailable` with a null value, and an optional `PartialEstimate` is attached separately (PA-03).

**`GraduationEngine`** implements the corrected allocation of PA-12:

* it splits the eligibility graph into independent components;
* it solves trivial components directly;
* it searches only genuinely overlapping groups, with a node budget per component;
* a component that exceeds the budget makes only its own requirements `unresolved`;
* **PA-17:** a course whose credit is confirmed `not_eligible` is excluded completely. It never becomes an allocation unit, never adds to `unresolved_ects` and can never satisfy a requirement, whether or not it is in the curriculum;
* **PA-18:** it returns one deterministic **allocation witness**. Each `RequirementResult` carries `allocated_course_codes`, and its status (`satisfied`, `outstanding` or `unresolved`) is computed from exactly those courses. No course appears in two requirements.

The algorithm is in Blueprint §6.3 and the correction patch V0.2.2 §2.

## 3.5 CD-03 Reference management, with the Repository pattern (M5)

![CD-03 Academic reference management classes](diagrams/CD-03-reference-management.png)

* `ReferenceService` implements the lifecycle in SM-01.
* `ContentValidator` checks an import or edit against the `ReferenceImport` schema and the business rules before it can be verified.
* `ReferenceRepository` performs the guarded compare-and-update for every lifecycle action.
* `ReferencePublic` is the **minimum shared M5 contract** that M2, M3, M6, M7 and M10 depend on. It has five read functions that return frozen DTOs, frozen on 1 Dec 12:00 (Blueprint §11.6).
* `SeedCommand` loads the development seed, labelled `DEV SEED - NOT HUMAN VERIFIED`, and refuses to run unless `APP_ENV=development` (ADR-021).

## 3.6 CD-04 Timetable, planner and the W1 workflow (M4, M10, W1)

![CD-04 Timetable, planner and workflow classes](diagrams/CD-04-timetable-planner-workflow.png)

* **`TimetableChangeWorkflow` (W1)** depends on `TimetablePublic` and `PlannerPublic`. Neither depends on it.
* **`ConflictDetector`** is pure. Two slots conflict when they are in the same period and on the same weekday, and `a.start < b.end` and `b.start < a.end`. Adjacent slots do not conflict (FR-06).
* **`Planner`** is the deterministic generator in Blueprint §6.4. Since V0.2.1 it merges overlapping and touching availability windows before subtracting busy time, and asserts that no two generated sessions overlap (PA-11).
* **`StudentWriteLock`** wraps `pg_advisory_xact_lock(student)`, so M3, M4 and M10 writes for one student are serialised.

## 3.7 CD-05 Assistant and AI gateway, with the Adapter pattern (M7, M8, M9)

![CD-05 Assistant and AI gateway classes](diagrams/CD-05-assistant-and-ai-gateway.png)

`AssistantService` runs the pipeline:

1. screen the question for personal data;
2. retrieve passages;
3. apply the sufficiency gate;
4. generate an answer;
5. validate the claims;
6. build the answer.

`LLMProvider` is the *target* interface of the **Adapter** pattern. `OllamaAdapter` adapts the Ollama `/api/chat` HTTP API to it. `OpenAICompatibleAdapter` is kept only for the free-tier contingency. `FakeProvider` serves the tests and `DisabledProvider` serves the degraded mode. Every adapter raises `ProviderUnavailable(reason)` on failure, so `AssistantService` never sees provider-specific errors. `ClaimValidator` is deterministic. `AnswerBuilder` builds `answer_text` only from claims that passed validation (PA-06).

# 4. Behavioural view: UML sequence diagrams (5.7 Software Design)

**Notation**

* Lifelines carry a stereotype: actor, boundary, control, entity, database or external.
* Activation bars show when a participant is executing.
* `alt` fragments show alternative outcomes, `opt` an optional step and `loop` repetition.
* Solid arrows are calls; dashed arrows are returns.
* HTTP status codes on returns are the ones in `openapi.yaml` 0.2.2.

Editable PlantUML exports of every sequence diagram are in `uml-src/puml/`.

## 4.1 SD-01 Authentication and session creation (FR-01)

![SD-01 Authentication and session creation](diagrams/SD-01-authentication-and-session-creation.png)

**Flow.** Login is checked first for the Origin (403 `ORIGIN_REJECTED`) and the rate limit. The password is then verified with Argon2id; an unknown e-mail is hashed against a dummy, so timing is equal. **Every failure returns the same 401**, including a wrong password, an unknown e-mail, a locked account and a disabled account, so the response never reveals whether an account exists.

On success, a new random session token and CSRF token are created (fixation-safe), and their SHA-256 hashes are stored. The SPA receives an HttpOnly session cookie and a readable CSRF cookie. Logout with a valid session but a bad CSRF token returns 403. Logout without a session returns 204.

## 4.2 SD-02 Course record management and GPA (FR-02, FR-03, FR-07, FR-08)

![SD-02 Course record management and GPA calculation](diagrams/SD-02-course-record-management-and-gpa-calculation.png)

**Flow.** Adding an attempt sends the course record's ETag in `If-Match`. Under the student lock, the service inserts the attempt, and a trigger bumps the parent record's `row_version`. A stale ETag gives 412 and a missing one gives 428.

`GET /me/gpa` loads the attempts through `records.public`, and the grading scheme and policies through `reference.public`. The pure `GpaEngine` runs with them. The alternatives show `available` with an exact Decimal value, and `unavailable` with reasons and an optional separate partial estimate.

## 4.3 SD-03 Graduation assessment (FR-09)

![SD-03 Graduation assessment](diagrams/SD-03-graduation-assessment.png)

**Flow.** M6 loads four inputs:

* the pinned curriculum version (M2);
* the curriculum (M5);
* the attempts and the completion records for that version (M3);
* the GPA check.

Courses with confirmed ineligible credit are excluded first (PA-17). Equivalencies map courses to canonical codes, and duplicate credit is ignored. Allocation runs per component (PA-12) and produces one witness (PA-18):

* the witness maximises first the number of requirements that would be met if every unresolved course counted, then the number met by certain courses alone;
* each requirement is `satisfied` (certain courses meet it), `unresolved` (only with unresolved courses) or `outstanding`, read from its `allocated_course_codes`;
* the overall result is `estimated_satisfied`, `outstanding`, `unresolved` or `unavailable`, by the unchanged Blueprint rule (any unresolved → unresolved; else any outstanding → outstanding);
* where groups share courses, an outstanding group carries the reason `alternative_allocations_possible`: another equally large allocation could leave a different group outstanding, but the overall outcome is the same.

A provisional fact or a search budget limit gives `unresolved`. Credit progress counts only certain credits; uncertain ECTS are shown separately and ineligible ECTS are not counted at all.

## 4.4 SD-04 Timetable change and conflict detection (FR-05, FR-06, PA-13)

![SD-04 Timetable change and conflict detection](diagrams/SD-04-timetable-change-and-conflict-detection.png)

**Flow.** The slot POST goes to **W1**. W1 opens a transaction, takes the student lock and calls `timetable.public.save_slot`. M4 checks ownership through M3, validates the interval, inserts the slot and runs `ConflictDetector`. W1 then calls `planner.public.affected_saved_plan_ids`, commits, and returns `SlotWriteResult {slot, conflicts, affected_saved_plan_ids}`.

Conflicts are **flagged, not rejected** (BR-04). A DELETE is handled by M4 alone, because removing a class cannot create a conflict.

## 4.5 SD-05 Study plan generation, revision and saving (FR-13, FR-14)

![SD-05 Study plan generation, revision and saving](diagrams/SD-05-study-plan-generation-revision-and-saving.png)

**Generation.** A plan is generated into a draft. The steps are:

1. merge the availability windows;
2. subtract classes and saved sessions;
3. place sessions with breaks and daily limits;
4. allocate explicit targets first, then weights by largest remainder.

Warnings report `insufficient_time` and `unmet_target`.

**Editing and saving.**

* Editing a session uses the plan's ETag.
* Saving re-checks overlaps with classes, with other saved sessions, and with another saved plan's dates. The last check is backed by the database exclusion constraint, so a race gives 409 `PLAN_PERIOD_OVERLAP`.
* A saved plan is revalidated on every read.
* `revise` returns it to Draft.

## 4.6 SD-06 Regulation question answering with RAG (FR-10 to FR-12)

![SD-06 Regulation question answering with RAG](diagrams/SD-06-regulation-question-answering-with-rag.png)

**Outcomes shown as alt fragments**

| Outcome | Condition | What the student sees |
|---|---|---|
| 422 `PERSONAL_DATA_DETECTED` | The question contains an e-mail, an 11-digit number or a student-number pattern. Nothing is sent to the model. | Validation error |
| `insufficient_evidence` with `generation_mode = none` | No passage reaches the retrieval threshold, so no generation is attempted | Insufficiency notice with official guidance |
| `degraded_cited_passages` | **Provider failure**: timeout, connection refused, missing model, or invalid JSON after one retry | Up to three verbatim passages, no generated text, labelled degraded |
| `insufficient_evidence` with `generation_mode = llm_grounded` | Any claim check fails, or the model declines | Insufficiency notice |
| `conflicting_evidence` | Two applicable sections genuinely disagree | Both citations |
| `clarification_needed` (`llm_grounded`) | The model reports that the question is ambiguous (PA-20, matches the response contract) | The clarification question only; no claims, citations or passages |
| `answered` | Every claim is valid | Text built from the claims, with citations and the advisory notice |

**Only `answered` in `llm_grounded` mode counts as FR-11 evidence.** The degraded mode is a fallback, never RAG (C-02).

## 4.7 SD-07 Reference verification and publication (FR-15)

![SD-07 Academic reference verification and publication](diagrams/SD-07-academic-reference-verification-and-publication.png)

**Verify.** The administrator compares the draft with the official source and submits the verifier name, the evidence and the citation. `ContentValidator` must report no errors. The guarded update is `WHERE status = 'draft' AND row_version = expected`. If 0 rows change, the service reads the row once more:

* a changed version gives 412;
* any other state gives 409 `INVALID_STATE_TRANSITION`.

**Publish.** In one transaction, the previous published version of the same key is archived and the new one is published. A concurrent publish fails on the unique index (CT-05). Every accepted transition writes a security event.

## 4.8 SD-08 Dashboard composition (FR-16)

![SD-08 Dashboard composition](diagrams/SD-08-dashboard-composition.png)

M11 stores nothing. It reads public interfaces only:

* current courses (M3);
* timetable conflicts (M4);
* the GPA and the graduation summary (M6);
* the next study sessions with the stale-plan flag (M10).

If one indicator is unavailable, the others are still shown, and that indicator carries its own status (example `partial_gpa_and_stale_plan`).

# 5. State machines (5.7 Software Design)

Each table lists event [guard] / action → target state. Any event not listed for a state is invalid. It is rejected with the stated HTTP status, and **the state does not change**.

## 5.1 SM-01 Academic reference version

![SM-01 Academic reference version lifecycle](diagrams/SM-01-reference-version.png)

| From | Event [guard] / action | To |
|---|---|---|
| (initial) | create, import or copy | Draft (`row_version = 1`) |
| Draft | edit content [If-Match current] / row_version++ | Draft |
| Draft | verify [content valid; verifier, evidence, citation and confirmation present; If-Match current] | Verified |
| Draft | delete [If-Match current] | (final) |
| Verified | return_to_draft [If-Match current] | Draft |
| Verified | publish [If-Match current] / archive the previous published version of the same key in the same transaction | Published |
| Published | archive [If-Match current], or another version of the key is published | Archived |

**Invalid transitions**

| Attempt | Response |
|---|---|
| Edit content outside Draft | 409, also blocked by a database trigger |
| Verify outside Draft | 409 |
| Publish outside Verified | 409 |
| Any action with a stale If-Match | 412 |
| Any action without If-Match | 428 |
| Concurrent publish of the same key | 409 (unique index) |
| Any action by the student role | 403 |

## 5.2 SM-02 Study plan

![SM-02 Study plan lifecycle](diagrams/SM-02-study-plan.png)

| From | Event [guard] / action | To |
|---|---|---|
| (initial) | create [period has dates] | Draft.Editing |
| Draft.Editing | generate, add, edit or remove a session [If-Match current; no overlap inside the plan] / row_version++ | Draft.Editing |
| Draft.Editing | save [If-Match current; no overlap with classes, other saved sessions or another saved plan's dates] | Saved.Valid |
| Saved.Valid | a timetable slot is added or moved so that a session overlaps a class (detected on read; W1 reports the plan id) | Saved.Stale |
| Saved.Stale | the timetable change is undone (detected on read) | Saved.Valid |
| Saved.Valid or Saved.Stale | revise [If-Match current] | Draft.Editing |
| Draft.Editing or Saved | delete [If-Match current] | (final) |

**Invalid transitions**

| Attempt | Response |
|---|---|
| Edit sessions while Saved | 409 (revise first) |
| Save with an overlap | 422 `PLAN_CONFLICT` |
| Save when another saved plan overlaps the dates | 409 `PLAN_PERIOD_OVERLAP` |
| Duplicate course in the priorities | 422 |
| Stale If-Match | 412 |
| Missing If-Match | 428 |

**Valid and Stale are derived on every read and not stored** (ADR-010). The UI shows the stale warning and offers regenerate.

## 5.3 SM-03 Authentication session

![SM-03 Authentication session lifecycle](diagrams/SM-03-auth-session.png)

| From | Event [guard] / action | To |
|---|---|---|
| (initial) | login [Origin ok; rate limit ok; account active; password valid] / new session token and CSRF token | Active |
| Active | authenticated request [now before both expiries] / slide the idle expiry | Active |
| Active | 30 minutes without a request | Idle-expired |
| Active | 8 hours after creation | Absolute-expired |
| Active | logout [valid CSRF], or admin CLI `reset-password` or `disable-user` | Revoked |
| Idle-expired, Absolute-expired, Revoked | purge | (final) |

**Invalid events**

| Event | Response |
|---|---|
| Any request with a non-active session | 401, no state change |
| Logout with a valid session but a missing or wrong CSRF token | 403, the session stays Active |
| Logout without a valid session | 204, cookies cleared |

Expiry is evaluated in one place, `current_principal()`.

# 6. Component view (5.7 Software Design)

![CMP-01 UML component diagram](diagrams/CMP-01-components.png)

**Provided and required interfaces**

| Component | Provides | Requires |
|---|---|---|
| React SPA | UI | REST `/api/v1` |
| L1 API layer | REST `/api/v1` (OpenAPI 0.2.2) | every module's public service; `identity.public` for the principal and roles; W1 for slot POST and PATCH |
| W1 Timetable change workflow | `timetable_change.save_slot()` | `timetable.public`, `planner.public` |
| M1 to M12 | `<module>.public` | as in the module dependency table (Blueprint §4.4); M8 also requires Ollama HTTP `/api/chat` |
| PostgreSQL 16 | SQL over psycopg 3 | none |
| Ollama | HTTP `/api/chat`, private only | GPU |

Component boundaries are enforced by import-linter (15 contracts):

* only M9 may use M8;
* no module may import W1;
* domain packages may not import the database, the web framework or HTTP libraries;
* inside a module, the api layer calls the service layer, which calls the repository or domain layer.

Each module accesses only its own tables. Another module's tables are reached only through that module's `public` functions.

# 7. Deployment view (5.7 Software Design and 5.8 Technical Architecture)

![DEP-01 UML deployment diagram](diagrams/DEP-01-deployment.png)

## 7.1 Selected demonstration topology (Proposed; host pending ADR-017)

The demonstration runs on one machine (RTX 5070 with 8 GB VRAM; to be verified in MEAS-01). Docker Compose runs three containers, `caddy`, `api` and `db`, on a private network named `sua_internal`.

**Only Caddy publishes a port**: 443, with 80 redirected. It serves `https://localhost` with `tls internal`.

Ollama has two placements:

* **Option A (preferred, to be validated):** Ollama runs natively on the host and the `api` container reaches it through `host.docker.internal`.
* **Option B (fallback):** Ollama runs as a container with a GPU reservation and **no `ports:` entry**, so it is reachable only on the private network.

**PA-22: Option A is not yet validated.** Whether a container can reach a host service bound only to `127.0.0.1` through `host.docker.internal` depends on the Docker runtime (Docker Desktop with WSL 2 on the Windows demo machine, versus Docker Engine on Linux, where the host gateway is the bridge address, not loopback). This has **not been tested** and must not be assumed. During implementation, on the Windows demonstration machine, Ahmad and Raneem run the check in §7.4 and record the result. If it fails, the order of fallbacks is:

1. bind Ollama to the Docker or WSL virtual interface address only (never `0.0.0.0`), with a Windows Defender Firewall rule that admits port 11434 only from that subnet;
2. otherwise use Option B, if GPU passthrough to containers works on that machine (also to be tested);
3. otherwise run the backend natively on the host for the demonstration, with PostgreSQL still bound to `127.0.0.1`.

PostgreSQL and Ollama stay private in every option.

| Node or container | Artifact | Port | Protocol | Exposure |
|---|---|---|---|---|
| Browser | SPA bundle | none | HTTPS to Caddy | client |
| `caddy` | Caddyfile, SPA static files | 443 (80 → 443) | HTTPS | **only published port** |
| `api` | backend image (`app/`, `alembic/`) | 8000 | HTTP from Caddy | private network only |
| `db` | PostgreSQL 16, volume `pgdata` | 5432 | PostgreSQL protocol | **never published** |
| Ollama (A: host, B: container) | `qwen3:4b`, `qwen3:8b` | 11434 | HTTP | **never public**: 127.0.0.1 or the private network; no `OLLAMA_HOST=0.0.0.0`; the host firewall blocks 11434 on other interfaces |
| Backups | `pg_dump` files, 7-day rotation | none | file | local disk |

## 7.2 Native development option

Developers can run the following natively:

* Vite (`http://localhost:5173`, proxying `/api`);
* `uvicorn --reload`;
* Ollama on `127.0.0.1:11434`.

PostgreSQL runs in Docker bound to `127.0.0.1:5432` only. Developers create the database and apply the schema with `tools/init_dev_db.py` **before** running the seed script (PA-22). Setup steps for Windows PowerShell are in the correction patch V0.2.2, §5.

## 7.3 Why local-first, and the backup demonstration plan

According to the supervising reviewer, who verified the Term Project Announcement directly (it is not available in this environment, so the architect has not read it), the instructor requires:

* a **running application**;
* a **repository link**;
* a **live demonstration**;
* the **PDF report**, the **presentation slides** and a **demonstration video of no more than two minutes**.

**Public cloud hosting is not explicitly required.** The architecture therefore stays local-first: reproducible with `docker compose up`, the database init script and the seed command, with no cloud cost.

**Backup demonstration plan**

1. A second laptop holds the same compose file, the images or source, and a seeded database dump (restore tested under QAS-12).
2. Without a GPU, or if the Ollama connection check fails, the assistant runs in degraded mode. The UI and the report label it **degraded**, not RAG.
3. The mandatory demonstration video (two minutes at most) is recorded from the working system at the 5 Dec rehearsal. It is a deliverable in its own right, and it also shows the flows if the live demonstration fails; it does not replace the live demonstration.

## 7.4 Environment checks still to execute (PA-22)

These checks are **NOT EXECUTED**. They are recorded here so nobody reports them as done.

| ID | Check | Where | Pass condition | Owner |
|---|---|---|---|---|
| ENV-01 | Container to host Ollama: from the `api` container, `GET http://host.docker.internal:11434/api/tags` with Ollama bound to 127.0.0.1 | Windows demo machine, Docker Desktop | HTTP 200 with the model list | Ahmad, Raneem |
| ENV-02 | Ollama is not reachable from another machine on the LAN on port 11434 | Demo machine plus a second device | Connection refused or timed out | Raneem |
| ENV-03 | PostgreSQL is not reachable from another machine (5432) | Same | Connection refused or timed out | Ahmad |
| ENV-04 | Only 443 (and 80 → 443) answers from another machine | Same | Only Caddy responds | Ahmad |
| ENV-05 | GPU visible to Ollama (or to the Option B container) and `qwen3:4b` loads | Demo machine | `ollama ps` shows the GPU in use | Raneem (with MEAS-01) |
| ENV-06 | Windows setup steps from a clean clone: venv, `init_dev_db.py`, seed, gate | First Windows developer machine | Gate OVERALL PASS | Abdulilah |
| ENV-07 | Restore of the seeded dump on the backup laptop | Backup laptop | Row counts match (QAS-12) | Abdulilah |

Executed so far, on the architect's Linux sandbox only: `init_dev_db.py` followed by the seed script (gate items G7a and G7).

# 8. Design patterns (5.7 Software Design)

5.7 Software Design requires **at least two** design patterns with justification (as reported by the supervising reviewer). Three are designed: Strategy, Adapter and Repository (ADR-018, Proposed).

**None is implemented yet.** Each is marked "Designed" until the code exists and the reconciliation in Section 12 confirms it.

## 8.1 Strategy: academic policies as data

| Aspect | Content |
|---|---|
| **Problem** | The official repeat rule, semester-repeat rule and rounding rule are not yet verified (AR-03, AR-09). They may differ between cohorts and may change. Hard-coding them would need a code change for every correction (violating NFR-07). An unverified rule must never silently produce a "complete" GPA. |
| **Participants** | **Context:** `GpaEngine`. **Strategy interfaces:** `RepeatPolicy` with `select(attempts_of_course)`, and `RoundingPolicy` with `display(value)`. **Concrete strategies:** `LatestAttemptPolicy`, `HighestGradePolicy`, `AllAttemptsPolicy`; `RoundingPolicy(half_up | as_received, decimals)`. **Creator:** `PolicyFactory.from_scheme(GradingSchemeDTO)`, which reads the published `grading_policy` row. |
| **Diagrams** | CD-02 (structure), SD-02 (use) |
| **Implementation guidance** | Policies are stateless pure classes in `app/calculation/domain/policies.py`. The factory maps the enumeration value from the published scheme to a class; an unknown value is an error at publish time, not at calculation time. Each policy carries the fact status from the scheme. If it is not `verified`, the GPA is `unavailable` and only a separate partial estimate may be shown. Unit tests are parametrised over every policy with the golden cases G-01 to G-09. |
| **Why not a simple `if`** | A new policy (for example a cohort-specific rule) becomes a new class plus a reference-data value. The engine and its tests do not change. |
| **Traceability** | FR-07, FR-08, NFR-03, NFR-07, BR-06, BR-07; ADR-011, ADR-018; TC-07, TC-08, TC-23; G-01 to G-09 |
| **Status** | **Designed.** Executable specification in `reference_impl/sua_domain/gpa.py` (the whole reference suite, 65 tests, passes). Application implementation not started. |

## 8.2 Adapter: provider-independent language model access

| Aspect | Content |
|---|---|
| **Problem** | The assistant must work with a local Ollama model ($0, no data leaves the machine), with a fake model in tests without a GPU, with a disabled model in degraded demos, and possibly with a free-tier contingency. Each has a different API and different failure modes. The assistant logic must not change when the provider changes. |
| **Participants** | **Target:** `LLMProvider`, with `generate_structured(messages, json_schema, timeout_s)`, `health()` and `warm_up()`. **Adapters:** `OllamaAdapter`, `OpenAICompatibleAdapter`, `FakeProvider`, `DisabledProvider`. **Adaptee:** the Ollama HTTP API (`/api/chat` with a JSON schema in `format`). **Client:** `AssistantService` (M9). **Exception:** `ProviderUnavailable(reason)`. |
| **Diagrams** | CD-05 (structure), SD-06 (use, including the provider failure), DEP-01 (placement) |
| **Implementation guidance** | The provider is selected once from `LLM_PROVIDER` at start-up. Every transport error, timeout, missing model or invalid JSON after one retry becomes `ProviderUnavailable` with a reason code. No provider type is visible outside M8, and only M9 may import M8 (import-linter). The payload minimiser runs in the shared base class, so every adapter sends only the question and public excerpts. |
| **Traceability** | FR-10 to FR-12, NFR-02, NFR-06, NFR-08, NFR-10; ADR-007, ADR-014, ADR-018; TC-18, TC-33; MEAS-01 to 08 |
| **Status** | **Designed.** The `ollama` adapter and model selection depend on MEAS-01 to 08 (NOT EXECUTED). |

## 8.3 Repository: ownership-scoped persistence with optimistic concurrency

| Aspect | Content |
|---|---|
| **Problem** | Every student query must be limited to the current student (QAS-01). Every update must be an atomic compare-and-update on `row_version` (QAS-13). Domain logic must not contain SQL. Without a single persistence boundary, these rules would be repeated, and eventually forgotten, in many services. |
| **Participants** | **Repositories:** `CourseRecordRepository`, `UserRepository`, `SessionRepository`, `ReferenceRepository`, and the plan and slot repositories. **Clients:** the module services. **Domain objects:** the SQLAlchemy entities of CD-00. **Storage:** PostgreSQL. |
| **Diagrams** | CD-01, CD-02, CD-03 (structure); SD-02, SD-07 (compare-and-update) |
| **Implementation guidance** | Every student-facing method takes `student_id` as its first argument and filters by it. There is no method without it. `compare_and_update(student_id, id, expected_version, changes)` returns the number of rows changed. When it is 0, the service distinguishes "not found or not owned" (404) from "changed since read" (412) with one extra read. Only services call repositories, which the import-linter layers contract enforces. Composite foreign keys in `schema.sql` are the second line of defence. |
| **Traceability** | FR-02, FR-05, FR-14, FR-15, NFR-01, NFR-13; QAS-01, QAS-13; ADR-015, ADR-018; TC-17; ATC-CON-01 to 04; CT-01 |
| **Status** | **Designed.** The database side is executed: smoke test 8 (cross-student reference rejected) and CT-01 (stale compare-and-update changes 0 rows). Repository code not started. |

## 8.4 Designed versus implemented

| Pattern | Designed in | Executable specification | Implemented in the application | To confirm at reconciliation |
|---|---|---|---|---|
| Strategy | CD-02, SD-02, ADR-018 | yes (`reference_impl` GPA) | **No** | Class names, factory, tests G-01 to G-09 |
| Adapter | CD-05, SD-06, ADR-018 | no | **No** | Adapters present, `ProviderUnavailable` mapping, TC-18 |
| Repository | CD-01 to CD-03, ADR-018 | database side only (smoke 8, CT-01) | **No** | `student_id` on every method, import-linter layers contract green |

The report must describe only the patterns that are actually implemented at submission, and must say so honestly if one is not.

# 9. Architecture traceability

The full matrix is `Architecture_Traceability_Matrix_V0.2.xlsx`. It has two sheets, functional and non-functional, generated by `uml-src/trace.py`, and the tables below come from the same data. All existing identifiers are preserved:

| Identifiers | Source |
|---|---|
| FR, NFR, BR, BDE, TC | BA V1.1 |
| QAS, ADR, PA | Architecture |
| SEM, SEC, CON, ORCH, CT, G, P, MEAS | Checks and executable specifications |
| ATC | Application-level architecture tests, not yet written |

## 9.1 Functional requirements: modules, services and data

| ID | Requirement (BA V1.1) | Modules | Domain services and classes | Database entities |
|---|---|---|---|---|
| FR-01 | Secure sign in and sign out | M1, M12 | AuthService, OriginGuard, CsrfGuard, PasswordHasher, LoginRateLimiter, AdminCli | user_account, auth_session, security_event |
| FR-02 | Add, edit and remove own course records | M3 (uses M5) | RecordsService, CourseRecordRepository | course_record, academic_period |
| FR-03 | Record grades and credits | M3, M5 | RecordsService, GradeFacts (via M5 grading scheme) | course_attempt, grade_definition |
| FR-04 | Display weekly timetable | M4 | TimetablePublic.list_slots | timetable_slot |
| FR-05 | Manage class time slots | W1, M4 | TimetableChangeWorkflow, TimetablePublic.save_slot, StudentWriteLock | timetable_slot |
| FR-06 | Detect timetable conflicts | M4 | ConflictDetector.find_conflicts (L3, pure) | timetable_slot |
| FR-07 | Calculate semester and cumulative GPA | M6 (uses M2, M3, M5) | CalculationService, GpaEngine, RepeatPolicy, RoundingPolicy, PolicyFactory | course_attempt, grade_definition, grading_policy |
| FR-08 | Handle missing and special grades | M6, M3 | GpaEngine, GradeFacts, GpaResult, PartialEstimate | course_attempt, grade_definition |
| FR-09 | Track graduation requirements | M6 (uses M2, M3, M5) | GraduationEngine, AllocationUnit, GraduationAssessment | curriculum, curriculum_course, elective_group, elective_group_course, curriculum_requirement, course_equivalency, completion_record, student_profile |
| FR-10 | Submit natural-language university questions | M9 | AssistantService, PersonalDataScreen | none (nothing stored, PR-17) |
| FR-11 | Provide regulation-grounded AI answers with sources | M9, M7, M8 | RetrievalService, LLMProvider, OllamaAdapter, ClaimValidator, AnswerBuilder | regulation_document, regulation_section |
| FR-12 | Disclose insufficient evidence | M9, M8 | AssistantService, ClaimValidator, FakeProvider, DisabledProvider | regulation_section |
| FR-13 | Generate personalized study plans | M10 (uses M3, M4, M5) | PlannerService, Planner (L3), PlanParameters, Priority | study_plan, study_session |
| FR-14 | Review, revise and save study plans | M10 | PlannerService, StudentWriteLock | study_plan, study_session |
| FR-15 | Manage academic reference information | M5, M12 | ReferenceService, ContentValidator, ReferenceRepository, ReferencePublic | reference_version and the 10 content tables, academic_period |
| FR-16 | Display student dashboard | M11 (uses M3, M4, M6, M10) | DashboardService (composition only) | none (reads through public interfaces) |

## 9.2 Functional requirements: API, UML, patterns and tests

| ID | API operations (/api/v1) | UML diagrams | Patterns | Test cases | Evidence status |
|---|---|---|---|---|---|
| FR-01 | POST /auth/login; POST /auth/logout; GET /auth/session | CD-01, SD-01, SM-03, CMP-01 | Repository (UserRepository, SessionRepository) | TC-01, TC-21, ATC-SEC-01 to 03, SEC-01 | Contract checked (SEC-01); application tests not written |
| FR-02 | GET, POST /me/course-records; GET, PATCH, DELETE /me/course-records/{id} | CD-00, CD-02, SD-02 | Repository (CourseRecordRepository) | TC-02, TC-17, ATC-CON-01, ATC-CON-02, smoke 8 | Schema tests executed; application tests not written |
| FR-03 | POST /me/course-records/{id}/attempts; PATCH, DELETE /me/attempts/{id} | CD-00, CD-02, SD-02 | Repository | TC-03, TC-36, smoke 6, 10 | Schema tests executed |
| FR-04 | GET /me/timetable | CD-04, CMP-01 | Repository | TC-04 | Not yet implemented |
| FR-05 | POST /me/timetable/slots; PATCH, DELETE /me/timetable/slots/{id} | CD-04, SD-04, CMP-01 | Repository | TC-05, TC-22, ATC-CON-04, ORCH-01, smoke 9 | Contract checked (ORCH-01); schema tests executed |
| FR-06 | SlotWriteResult.conflicts in slot POST and PATCH; GET /me/timetable | CD-04, SD-04 | none | TC-06, TC-22 | Algorithm specified; not implemented |
| FR-07 | GET /me/gpa | CD-02, SD-02 | Strategy (RepeatPolicy, RoundingPolicy) | TC-07, TC-23, G-01 to G-09, G-02b, G-02c, SEM-01, SEM-02 | Reference code tests pass; grade facts await Faisal |
| FR-08 | GET /me/gpa (status unavailable, partial_estimate) | CD-02, SD-02 | Strategy | TC-08, TC-24, smoke 1, 2 | Reference code and schema tests pass |
| FR-09 | GET /me/graduation-assessment; GET, POST /me/completion-records; PATCH /me/profile | CD-00, CD-02, SD-03 | Strategy (policies), Repository | TC-09, TC-25, TC-26, TC-27, SEM-11 to 13, PA-12 tests, PA-17/PA-18 tests | Reference code tests pass (65); curriculum synthetic |
| FR-10 | POST /assistant/questions | CD-05, SD-06 | Adapter | TC-10 | Not yet implemented |
| FR-11 | POST /assistant/questions (status answered) | CD-05, SD-06, DEP-01 | Adapter (LLMProvider) | TC-11, SEM-03 to 06, MEAS-05 to 07 | Contract checked; real-model quality NOT EXECUTED |
| FR-12 | POST /assistant/questions (insufficient_evidence, conflicting_evidence, degraded_cited_passages) | CD-05, SD-06 | Adapter | TC-12, TC-18, TC-28, SEM-07 to 10 (incl. clarification_needed) | Contract checked; application not written |
| FR-13 | POST /me/study-plans; POST /me/study-plans/{id}/generate | CD-04, SD-05, SM-02 | Repository | TC-13, P-01 to P-16 | Reference code tests pass (P-11 to P-16 new) |
| FR-14 | PATCH, DELETE /me/study-plans/{id}; POST, PATCH, DELETE .../sessions; POST .../save; POST .../revise | CD-04, SD-05, SM-02 | Repository | TC-14, TC-29, ATC-CON-03, CT-02, CT-03, smoke 12 to 14 | Schema tests executed |
| FR-15 | /admin/reference-versions (list, create, import, get, patch, delete, content, validate, verify, return-to-draft, publish, archive); /admin/academic-periods | CD-03, SD-07, SM-01 | Repository | TC-15, TC-30, CT-05, smoke 3 to 5 | Schema tests executed |
| FR-16 | GET /me/dashboard | SD-08, CMP-01 | none | TC-16, TC-31 | Not yet implemented |

## 9.3 Non-functional requirements

| ID | Requirement (BA V1.1) | Modules | UML diagrams | Patterns | Test cases | Evidence status |
|---|---|---|---|---|---|---|
| NFR-01 | Security | M1, all routers | CD-01, SD-01, SM-03 | Repository | TC-15, TC-17, TC-21, ATC-SEC-01 to 03, SEC-01, QAS-01 | Contract checked |
| NFR-02 | Privacy | M8, M9 | CD-05, SD-06, DEP-01 | Adapter | TC-33, TC-34, QAS-07, ENV-02 | Designed; ENV-02 NOT EXECUTED |
| NFR-03 | Accuracy | M4, M6, M10 | CD-02, CD-04, SD-02, SD-03 | Strategy | TC-07 to TC-09, golden cases, QAS-02 | Reference code tests pass |
| NFR-04 | Usability | Frontend | CMP-01 | none | TC-35 | Planned (Ghina) |
| NFR-05 | Performance | All | DEP-01 | none | TC-19, QAS-11 | NOT EXECUTED |
| NFR-06 | Reliability | All, M8 | SD-04, SD-06 | Adapter | TC-18, TC-36, QAS-06, QAS-10 | Schema tests executed |
| NFR-07 | Maintainability | M5 | CD-02, CD-03, SM-01, SD-07 | Strategy, Repository | TC-30, QAS-03 | Designed |
| NFR-08 | AI transparency | M9 | SD-06 | Adapter | TC-11, TC-12, TC-28, QAS-04, QAS-05 | Contract checked; model NOT EXECUTED |
| NFR-09 | Compatibility | Frontend | DEP-01 | none | TC-37 | Planned |
| NFR-10 | Availability | Platform | DEP-01 | Adapter | TC-18, TC-38, QAS-06, ENV-01, ENV-04, ENV-05 | Planned (rehearsal 5 Dec); ENV checks NOT EXECUTED |
| NFR-11 | Scalability | All | DEP-01 | none | TC-19, QAS-11 | NOT EXECUTED |
| NFR-12 | Accessibility | Frontend | - | none | TC-39 | Planned (Ghina) |
| NFR-13 | Data integrity | M3, M4, M5, M10 | CD-00, SM-01, SM-02 | Repository | TC-03, TC-05, TC-36, CT-01 to 05, QAS-13 | Schema tests executed |
| NFR-14 | Recoverability | Platform | DEP-01 | none | TC-20, QAS-12, ENV-07 | NOT EXECUTED |

# 10. Instructor rubric coverage

The report headings below are the instructor's actual headings, as provided by the supervising reviewer, who **verified the Term Project Announcement and Chapter 6 directly**. The files are not available in this environment, so the architect did not verify them personally (PA-19). The complete checklist is `Rubric_Coverage_Checklist_V0.2`.

| Report section | What this architecture provides | Where | State |
|---|---|---|---|
| 5.5 Software Process Model and Project Management | Critical path, dependencies, proposed estimates | §11.1, Blueprint §11 | Inputs ready (Proposed) |
| 5.6 Analysis Models | Requirements, use cases and data model come from BA V1.1; the architecture traces to them | §9, traceability matrix | Inputs ready |
| **5.7 Software Design** | Class (CD-00 to CD-05), sequence (SD-01 to SD-08), state (SM-01 to SM-03), component (CMP-01) and deployment (DEP-01) diagrams; three design patterns | §3 to §8 | **Designed**; patterns not implemented; reconcile with code (§12) |
| **5.8 Technical Architecture** | Architecture style, stack, data model, API, security, deployment | §2, §7, Blueprint §4, §5, §8, §9 | Designed; stack approval pending (Mustafa) |
| **5.9 Alternative Approaches** | Four alternatives, pros and cons, weighted matrix, sensitivity, justification | §2.4, Blueprint §3 | Done; unchanged |
| 5.10 Feasibility Analysis | Technical, operational and cost feasibility inputs ($0 local inference) | §11.2, §11.3 | Inputs ready |
| 5.11 Value and Benefit Analysis | Benefits enabled by the architecture (accuracy guarantees, privacy, transparency) | §11.3 | Inputs ready (Ghaith writes) |
| 5.12 Implementation and Testing | Build order, executable specifications, test levels, gate | §11.4, §12 | Specification and schema tests executed; application not started |
| 5.13 Team Roles and Contribution Matrix | Confirmed roles and the artifact mapping | §11.5 | Inputs ready |
| 5.14 AI Usage Statement | AI tools and roles, runtime AI use | §11.6, AI assistance register | Inputs ready |

**Mandatory project deliverables (per the reviewer):** running application, repository link, live demonstration, PDF report, presentation slides, and a demonstration video of no more than two minutes. Their status is in the rubric checklist §5.

# 11. Academic and technical dependencies

This section gives the other report authors the architecture facts they need. **Nothing here is an approval or an estimate made on their behalf.**

## 11.1 For 5.5 Software Process Model and Project Management (Mustafa)

* **Critical path and dates.** Blueprint §11.5: contract freeze 30 Nov; the M5 read contract 1 Dec 12:00; code freeze 5 Dec 18:00; demo rehearsal and video recording 5 Dec; final submission 6 Dec 23:59.
* **Proposed redistribution and person-hours.** Blueprint §11.3 and §11.4. **All Proposed.** The total of the proposals is about 233 person-hours, of which about 105 h is production code (Ahmad, Mahmoud, Raneem).
* **Open decisions with owners:**

| Decision | Owner | Due |
|---|---|---|
| Formal approval of ADR-002, 003 and 007 | Mustafa | not set |
| ADR-013, password change | Mustafa | not set |
| ADR-017, demo host | Mustafa | not set |
| ADR-019, repository | Mustafa | 30 Nov |
| ADR-020, cohort | Faisal | 1 Dec |
| ADR-021, verification | Mustafa, Faisal | 1 Dec |

## 11.2 Size inputs for 5.5 and 5.10: function points and COCOMO (Mustafa)

These are inputs only. The PM performs the count.

* **ILF candidates:** the BA's seven logical files D1, D2, D3, D4A, D4B, D4C and D5, mapped to tables in Blueprint §5.2.
  * `auth_session` and `security_event` are internal control data and are not extra ILFs.
  * `reference_version` is a shared record type (RET) of D4A to D4C.
* **EIF candidates:** none. The language model is a processing service, not a maintained data file, and no external system's data is read.
* **External inputs:** the 37 unsafe operations in `openapi.yaml` 0.2.2, grouped by elementary process (create, update and delete per entity; the lifecycle actions; login and logout).
* **External outputs:** responses with derived data, namely GPA, graduation assessment, dashboard, plan generation and assistant answer.
* **External inquiries:** the plain retrievals (`GET` lists and items).
* **The 144 UFP estimate in the BA needs reassessment** of the DET and RET counts against these tables.
* **COCOMO:** no KLOC estimate is made here, and none should be invented. If the PM uses COCOMO, the size should come from the FP count with a stated language conversion factor. Note that the team has one week and three main developers. The person-hour estimates in Blueprint §11.4 are a bottom-up cross-check, not a COCOMO output.

## 11.3 For 5.10 Feasibility Analysis and 5.11 Value and Benefit Analysis (Ghaith)

| Item | Input |
|---|---|
| Hosting | Local-first. No cloud hosting is required by the brief, as reported by the review (Section 7.3). |
| API cost | $0, from local inference with Ollama. No paid key, no billing enabled. |
| Hardware | The existing RTX 5070 machine; no purchase. Its specification is stated, not inspected (MEAS-01). |
| Licences | Qwen3 is reported as Apache 2.0. **To be confirmed** from the model card. All other components are open source. |
| Contingency | A free-tier API only if the local model fails the measurements, and only after a privacy review and without enabling billing. |

Source: Blueprint §7.7.

**Benefits the architecture makes possible (for 5.11):** deterministic, test-proven GPA and graduation results that state their uncertainty instead of guessing; regulation answers that cite their sources or say that evidence is insufficient; no student data leaving the demo machine; reference data updated without code changes. These are designed properties; their value must be argued by Ghaith and evidenced by the implemented tests.

## 11.4 For 5.12 Implementation and Testing (Ahmad, Mahmoud, Abdulilah)

**Build order:** M12, M1, M5 (read contract first), M2, M3, M4, M6, M7, M8, M9, M10, W1, M11.

**Executable specifications to port:** `reference_impl/`, 65 tests including P-11 to P-16, the PA-12 tests and the PA-17/PA-18 tests.

**Test levels and identifiers:**

| Level | Identifiers | Status |
|---|---|---|
| Domain unit | G, P, graduation tests | Specifications pass in reference code |
| Specification | SEM, SEC, CON, ORCH | Executed |
| Database | smoke 1 to 17, CT-01 to 05 | Executed |
| API | ATC-SEC-01 to 03, ATC-CON-01 to 04 | Not written |
| Acceptance | BA TC-01 to TC-39 | Not executed |
| Model | MEAS-01 to 08 | NOT EXECUTED |
| Environment | ENV-01 to ENV-07 (§7.4) | NOT EXECUTED |

The traceability matrix (Section 9) shows which tests evidence each requirement.

## 11.5 For 5.13 Team Roles and Contribution Matrix (Mustafa)

**Confirmed responsibilities (BA V1.1 §27).** Raneem: architecture, data model, permissions and APIs. The architecture artifacts of Phases 1 to 3 were produced under her direction with AI assistance (Section 13).

**Role-to-artifact mapping for the matrix.** This SAD, the UML and the contracts belong to Raneem. Pending verifications:

| Person | Verifications |
|---|---|
| Faisal | Facts AR-01, AR-03, AR-07 to AR-10; the cohort |
| Mustafa | Approvals |
| Abdulilah | Tests |

**Implementation contributions** must be recorded from the repository history after the code exists, not from the proposals.

## 11.6 For 5.14 AI Usage Statement (Mustafa)

Four kinds of AI involvement must be declared (PA-21):

| Who | Role in this project | Status |
|---|---|---|
| **Claude** (Anthropic) | Drafting of the architecture documents; technical specifications (Blueprint, ADRs, OpenAPI, schema); UML generation; reference code; validation scripts | Used in Phases 1 to 3 |
| **ChatGPT** (OpenAI) | Architecture supervision (the Principal Architect reviews), prompt engineering, technical review, independent regression testing and correction recommendations | Used in Phases 1 to 3 |
| **Human System Architect** (Raneem) | Decision ownership, team coordination, review and verification, **only where actually performed** and recorded in the AI assistance register | No human verification is recorded yet |
| **Qwen3 through Ollama** | Planned run-time functionality: generating structured claims from retrieved regulation passages. No training or fine-tuning. | **Pending real-model verification** (MEAS-01 to 08 NOT EXECUTED) |

The AI assistance register lists each AI-assisted artifact and what a named person must still verify. It does not record any human approval or verification that has not happened.

## 11.7 Curriculum target (Faisal)

**Proposed target:** programme **0911001**, **2023–2024 admission cohort**. This is **pending Faisal's verification** (ADR-020).

Until the official curriculum is transcribed and verified, the demo uses the labelled synthetic curriculum `synthetic-demo-2`. No official curriculum content has been invented.

# 12. Reconciliation with the implemented code

The UML above is a design. Before final submission (planned for 4 Dec), Raneem will:

1. Regenerate the class diagrams from the implemented code, with `pyreverse` for the backend packages, and compare them with CD-00 to CD-05.
2. Record every difference in a reconciliation table with three columns: diagram, element, and "design kept / code changed / diagram updated".
3. Re-run `tools/run_gate.py` and `lint-imports` on the real code. The import-linter contracts are the executable form of CMP-01.
4. Check each sequence diagram against one API test that follows the same path, for example SD-04 against ATC-CON-04.
5. Mark the patterns in Section 8.4 as **Implemented** only where the code and a test exist.

# 13. AI assistance and pending human verification (summary)

The full register is `AI_Assistance_and_Human_Verification_Register_V0.2`. Claude drafted this SAD and its UML; ChatGPT was used for the architecture supervision, including the review of V0.1 and an independent re-run of the tests. **No human verification or approval is recorded yet.** The main items still needing a person are:

| Item | Who | Why |
|---|---|---|
| Formal approval of the stack and of ADR-013, 017, 019, 020, 021 | Mustafa (with Faisal for 020 and 021) | No approval is recorded anywhere |
| Grade facts, repeat and rounding policies, curriculum 0911001 and the 2023–2024 cohort | Faisal | Official rules not verified |
| Model selection (MEAS-01 to 08) and environment checks ENV-01 to ENV-07 | Raneem, Ahmad, Abdulilah | NOT EXECUTED |
| Line-by-line review of this SAD and its UML | Raneem | AI-drafted; reviewed by the supervising AI reviewer, not yet by a person |
