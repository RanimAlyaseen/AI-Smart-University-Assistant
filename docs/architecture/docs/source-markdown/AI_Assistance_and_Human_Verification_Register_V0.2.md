---
title: "AI Assistance and Pending Human Verification Register V0.2"
subtitle: "Which AI did what, what was executed, and what a named person must still verify"
date: "29 November 2026"
---

This register supports the 5.14 AI Usage Statement (SAD §11.6). It is not the statement itself, which Mustafa writes in the instructor's format.

**It records only what actually happened.** No human approval and no completed human verification is recorded, because none has been reported to the architecture thread. When a person performs a review or verification, the date, the person and the evidence are added here; nothing is pre-filled.

# 1. Roles (PA-21)

| Who | Role | Evidence of use |
|---|---|---|
| **Claude** (Anthropic) | Drafting of the documents; technical specifications (Blueprint, ADRs, OpenAPI generator, schema); UML generation (Graphviz sources, sequence renderer); reference code (`reference_impl/`); validation scripts (`gen/`, `tools/`) | The artifacts in section 2 |
| **ChatGPT** (OpenAI) | Architecture supervision (the Principal Architect reviews of Phase 1, V0.1, V0.2 and Phase 3); prompt engineering; technical review; independent regression testing (for example the Phase 3 re-run: 46/46 reference, 26/26 example, 31/31 semantic and 27/27 consistency checks); correction recommendations (C-01 to C-07, PA-01 to PA-22) | The review messages relayed into the project |
| **Human System Architect** (Raneem) | Decision ownership, team coordination, review and verification, **only where actually performed** | **None recorded yet.** Raneem relayed the reviews and directed the work; line-by-line human review of the artifacts is still pending |
| **Qwen3 through Ollama** | Planned run-time functionality: structured claims from retrieved regulation passages, validated by deterministic code. No training or fine-tuning | **Pending real-model verification**: MEAS-01 to 08 and ENV-01, ENV-05 NOT EXECUTED; model not selected |

# 2. AI-assisted artifacts

| Artifact | Drafted by | Executed checks | Reviewed by an AI reviewer | Human review needed (owner) |
|---|---|---|---|---|
| Phase 1 Architecture Readiness Audit | Claude | none | ChatGPT (Phase 1 review) | Accuracy against BA V1.1 (Raneem) |
| Blueprint V0.1 and V0.2; ADR register V0.2 | Claude | Consistency G11 | ChatGPT (V0.1 and V0.2 reviews) | Content (Raneem); approvals (Mustafa) |
| `openapi.yaml` 0.2.2 | Claude, via `gen/gen_openapi.py` | G1, G2, G3, G12 | ChatGPT (re-ran 26/26 and 31/31) | Fit to UI flows (Mahmoud, Ghina) |
| `schema.sql` V0.2 | Claude | G4 to G7a | ChatGPT | Alembic baseline equivalence (Ahmad) |
| `reference_impl/` and 65 tests | Claude | G8, G14 | ChatGPT (re-ran 46/46; found PA-17 and PA-18) | Algorithms against official rules (Faisal); tests (Abdulilah) |
| Import-linter contracts and cycle check | Claude | G9, G10 | ChatGPT | none beyond the run |
| Synthetic curriculum and seed data | Claude, labelled synthetic | G7 | ChatGPT | Never presented as official (Faisal) |
| UML (CD-00 to CD-05, SD-01 to SD-08, SM-01 to SM-03, CMP-01, DEP-01) | Claude, generated from scripts | Traceability script checks every cited diagram exists | ChatGPT (Phase 3 review) | Correctness against the code at reconciliation (Raneem) |
| SAD V0.1 and V0.2, traceability matrix, rubric checklist, correction registers | Claude | Traceability coverage check (16 FR, 14 NFR) | ChatGPT (Phase 3 review of V0.1) | Content review (Raneem) |
| Windows setup steps and `tools/init_dev_db.py` | Claude | `init_dev_db.py` executed on Linux only (G7a) | not yet | Run once on Windows: ENV-06 (Abdulilah) |
| Retrieval experiment and evaluation questions | Claude (synthetic corpus) | G13 | ChatGPT | Real evaluation set (Faisal) |

# 3. Pending human verification and decisions

| ID | Item | Owner | Due | Blocks |
|---|---|---|---|---|
| HV-01 | Formal approval of the stack (ADR-002, ADR-003) and the LLM runtime (ADR-007) | Mustafa | not set | Any claim of an "approved" stack |
| HV-02 | ADR-013, ADR-017, ADR-019, ADR-021 | Mustafa (with Faisal for 021) | 30 Nov to 1 Dec | First commit, M5 publish, demo |
| HV-03 | Programme 0911001, **2023–2024 admission cohort** (proposed) and its official curriculum | Faisal | 1 Dec | A non-synthetic graduation demo |
| HV-04 | Grade facts per grade code, including which grades give `not_eligible` credit (PA-17); repeat, semester-repeat and rounding policies | Faisal | 1 to 2 Dec | A complete GPA; correct graduation credit |
| HV-05 | Regulation sections and article numbers | Faisal | 2 Dec | FR-11 evidence |
| HV-06 | Model measurements MEAS-01 to 08, model selection, Qwen3 licence from the model card | Raneem, Abdulilah | 3 Dec | Assistant demo; 5.14 statement |
| HV-07 | Environment checks ENV-01 to ENV-07 (SAD §7.4), including Docker-to-host Ollama on Windows | Ahmad, Raneem, Abdulilah | during implementation | Demo topology |
| HV-08 | Proposed work redistribution and hours | Mustafa and each person named | 30 Nov | Planning |
| HV-09 | Reconciliation of UML and patterns with the code | Raneem | 4 Dec | Final 5.7 content |
| HV-10 | Line-by-line human review of SAD V0.2 | Raneem | before submission | Report |

No approval, official rule, implementation, model result or completed human verification is claimed anywhere in the release package.
