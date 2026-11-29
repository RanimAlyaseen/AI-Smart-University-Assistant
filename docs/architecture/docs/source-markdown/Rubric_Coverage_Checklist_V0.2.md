---
title: "Instructor Rubric Coverage Checklist V0.2"
subtitle: "Report sections 5.5 to 5.14 and the mandatory deliverables"
date: "29 November 2026"
---

**Source of the headings.** The section headings and deliverables below are the instructor's, as given by the supervising reviewer, who **verified the Term Project Announcement and Chapter 6 directly** (PA-19). These files are not available in this environment, so the System Architect has not verified them personally.

**Column meanings**

| Column | Meaning |
|---|---|
| Evidence | Where the item is |
| State | Designed, Executed, Implemented, Inputs ready, or Not started |
| Gap | What is still needed before submission |

# 1. 5.7 Software Design (architecture-owned)

| # | Item | Evidence | State | Gap before submission |
|---|---|---|---|---|
| 5.7-1 | Overall class diagram | SAD §3.2, CD-00 (SVG, PNG, .dot) | Designed | Reconcile with code (SAD §12) |
| 5.7-2 | Focused class diagrams with attributes, operations, interfaces, associations, cardinalities and patterns | SAD §3.3 to §3.7, CD-01 to CD-05 | Designed | Reconcile with code |
| 5.7-3 | Class diagrams consistent with the schema, OpenAPI and module specs | SAD §3.1; traceability matrix | Designed | pyreverse comparison after the code exists |
| 5.7-4 | Sequence diagrams with lifelines, activation bars and fragments (SD-01 to SD-08, including RAG insufficiency, clarification and provider failure) | SAD §4; PlantUML exports | Designed | Compare each with one API test |
| 5.7-5 | State machines: reference version, study plan, auth session | SAD §5, SM-01 to SM-03 | Designed | |
| 5.7-6 | Component diagram with provided and required interfaces | SAD §6, CMP-01; `importlinter.ini` | Designed; boundaries **executed** on a stub (15 contracts) | `lint-imports` on the real code |
| 5.7-7 | Deployment diagram with the private network and the Ollama options | SAD §7, DEP-01 | Designed | ENV-01 to ENV-07 (SAD §7.4); ADR-017 |
| 5.7-8 | At least two design patterns, justified | SAD §8: Strategy, Adapter, Repository | **Designed, not implemented** | At least two must exist in code; the report says which |

# 2. 5.8 Technical Architecture (architecture-owned)

| # | Item | Evidence | State | Gap |
|---|---|---|---|---|
| 5.8-1 | Overall architecture | SAD §2; Blueprint §4 | Designed | |
| 5.8-2 | Technology stack with justification | SAD §2.3; ADR-002 to ADR-007 | Selected by the architect | **Formal approval by Mustafa** |
| 5.8-3 | Data model and physical database design | Blueprint §5; `schema.sql` V0.2 | **Executed** (schema tests) | Alembic equivalence |
| 5.8-4 | API and interface design | Blueprint §8; `openapi.yaml` 0.2.2 | **Executed** (contract checks) | Application API tests |
| 5.8-5 | Security and data privacy | Blueprint §9; SAD §2.5 | Designed; SEC-01 executed on the contract | ATC-SEC-01 to 03 |
| 5.8-6 | Deployment and operation | SAD §7; Blueprint §7.6 | Designed | MEAS-01 to 08; ENV-01 to 07 |

# 3. 5.9 Alternative Approaches (architecture-owned)

| # | Item | Evidence | State | Gap |
|---|---|---|---|---|
| 5.9-1 | At least three alternatives | Blueprint §3.2 (four: A 77, B 80, C 41, D 51) | Done | |
| 5.9-2 | Advantages and disadvantages | Blueprint §3.4 | Done | |
| 5.9-3 | Weighted decision matrix and sensitivity analysis | Blueprint §3.3 to §3.5 | Done, unchanged | |
| 5.9-4 | Justification, including why A was chosen over the higher preliminary score of B | SAD §2.4 (corrected, PA-16); Blueprint §3.6 | Done | |

# 4. Other report sections (architecture provides inputs only)

| Section | Architecture input | Owner of the section | State |
|---|---|---|---|
| 5.5 Software Process Model and Project Management | Critical path, dependencies, proposed estimates, open decisions (SAD §11.1, §11.2) | Mustafa | Inputs ready; process model not written |
| 5.6 Analysis Models | Traceability of BA V1.1 requirements to the design (SAD §9, matrix) | Faisal | Inputs ready |
| 5.10 Feasibility Analysis | $0 local inference, existing hardware, licences to confirm (SAD §11.3) | Ghaith | Inputs ready |
| 5.11 Value and Benefit Analysis | Benefits the architecture enables (SAD §11.3) | Ghaith | Inputs ready |
| 5.12 Implementation and Testing | Build order, executable specifications, test levels, gate (SAD §11.4) | Ahmad, Mahmoud, Abdulilah | Spec and schema tests executed; application not started |
| 5.13 Team Roles and Contribution Matrix | Confirmed roles and artifact mapping (SAD §11.5) | Mustafa | Inputs ready; implementation contributions come from the repository history |
| 5.14 AI Usage Statement | Claude, ChatGPT, human architect and Qwen3 roles (SAD §11.6, AI register) | Mustafa | Inputs ready |

# 5. Mandatory deliverables

| Deliverable | Architecture support | State |
|---|---|---|
| Running application | Contracts, reference code, handoff checklist, release package | Not started (1 to 5 Dec) |
| Repository link | Proposed structure (ADR-019) | **Pending**: canonical repository not chosen (Mustafa) |
| Live demonstration | Local-first topology and backup plan (SAD §7.3) | Designed; rehearsal 5 Dec |
| PDF report | SAD V0.2 provides 5.7 to 5.9 and the inputs above | In progress |
| Presentation slides | Diagrams in SVG and PNG for reuse | Not started |
| Demonstration video (two minutes at most) | Recorded at the 5 Dec rehearsal (SAD §7.3) | Not started |

Public cloud hosting is not explicitly required.
