---
title: "System Architect Responsibilities, Implementation Phase"
subtitle: "AI Smart University Assistant. For Ranim (Raneem in the baseline documents)"
date: "29 November 2026"
---

**Baseline:** Architecture Release V0.2.2 at `docs/architecture/`. Architecture redesign has stopped; the architect's job is to keep the baseline true, help the team implement it, and make the final documents describe the system that actually exists.

# 1. Confirmed, accepted and pending confirmation

| Status | Responsibility | Source |
|---|---|---|
| **Confirmed baseline role** | Data model, permissions, architecture and APIs | BA V1.1 §27 |
| **Confirmed baseline role** | Maintaining the architectural baseline, contract reviews, UML and SAD | SAD §11.5, Blueprint §11.3 |
| **Accepted by Ranim; Mustafa/Ahmad confirmation pending** | Coding M7 retrieval, M8 AI gateway/Ollama and M9 RAG assistant (about 11 h) | Ranim's 29 Nov 2026 acceptance; recorded in D1 |
| **Accepted by Ranim; team coordination pending** | MEAS-01 to 08 and ENV-01, 02, 05 on the demo machine; model evaluation and selection with QA | Ranim's 29 Nov 2026 acceptance; Correction register §6 |
| **Not assigned to the architect** | Any other production code | This document |

Ranim's acceptance is recorded accurately, while Mustafa's and Ahmad's confirmations are not assumed. Until they confirm, D1 remains **accepted by Ranim / pending team confirmation**, not a completed team agreement. Any further redistribution must be recorded with Mustafa and the affected person.

# 2. Responsibilities and how each is done

| # | Responsibility | How, concretely | When |
|---|---|---|---|
| A1 | **Maintain the architectural baseline** | Own `openapi.yaml`, `schema.sql`, `importlinter.ini`, the ADR register and decision log. Tag the contract freeze. Keep the architecture README's canonical versions true. | Freeze 30 Nov 20:00; then on change |
| A2 | **Review significant technical decisions** | Review additions of backend dependencies, tables/columns, endpoints, module edges, or changes to transactions, locking, auth and AI flow. Record the outcome in the decision log. | Within 4 working hours of request |
| A3 | **Review UI/UX technical feasibility** | Check that data exists in the API, client-side academic computation is absent, the assistant respects its output contract, and the design is buildable. Do not make aesthetic decisions. | At direction and screen handoffs |
| A4 | **Review frontend architecture compliance** | Generated client only; central CSRF and If-Match handling; problem+json mapping; all API states rendered; no unsafe HTML; no academic computation; use tokens. | Per relevant PR |
| A5 | **Review backend architecture compliance** | Keep import rules green; DTOs at module boundaries; transactions in services; student lock and compare-and-update on writes; repositories scoped by `student_id`; domain purity; ported tests unchanged. | Per relevant PR |
| A6 | **Approve API and database contract changes** | Follow the team workflow. Approve only changes required for an existing FR or defect; bump the contract version, regenerate types and notify affected implementers. | Same day |
| A7 | **Evaluate technical risks and integration issues** | Maintain the top risks in the decision log and review them at each integration checkpoint. | Each checkpoint |
| A8 | **Coordinate architectural reviews** | Contract freeze (30 Nov), mid-build (2 Dec evening) and pre-freeze (4 Dec evening), each with an agenda and recorded outcomes. | As listed |
| A9 | **Verify design patterns** | For Strategy, Repository and Adapter, identify the classes and an exercising test before marking the pattern implemented in SAD §8.4. | 4 Dec |
| A10 | **Reconcile UML with the application** | Generate backend structure, compare with CD-00 to CD-05, record kept/code-changed/diagram-updated status, add one API test per sequence diagram, and rerun the real-code gates. | 4–5 Dec |
| A11 | **Finalise SAD V1.0 and report sections** | Reconcile designed vs implemented, measured vs unmeasured and approvals actually recorded; provide architecture inputs for the report. | 5–6 Dec |
| A12 | **Keep the AI assistance register honest** | Record what AI produced and what a named person verified. Never claim verification that did not happen. | Ongoing; final 5 Dec |
| R1 | **Implement M7 retrieval** | Implement retrieval behind the existing boundary, preserve evidence thresholds and insufficient/conflict behaviour, and test retrieval deterministically. | Implementation phase; subject to D1 confirmation |
| R2 | **Implement M8 AI gateway/Ollama** | Implement the Ollama adapter behind the existing AI gateway, preserve timeouts/degraded behaviour and avoid changing the API contract. | Implementation phase; subject to D1 confirmation |
| R3 | **Implement M9 RAG assistant** | Orchestrate M7 and M8, use validated claims and citations, and preserve the free-form-output restriction and assistant response schema. | Implementation phase; subject to D1 confirmation |
| R4 | **Evaluate models with QA** | Execute and record agreed MEAS/ENV checks, share evidence with QA, and keep QA review independent. Report failures or degraded mode honestly. | Before final model selection |

# 3. Current top risks

1. **D1 still needs Mustafa/Ahmad confirmation.** Ranim has accepted M7, M8, M9 and model evaluation with QA, but the team agreement is not yet complete.
2. **Architect capacity.** Architecture duties plus the accepted implementation/evaluation work total about 40 h; scope must stay fixed and review time must be protected.
3. **Frontend capacity.** 43 h for one person in four days means UI scope growth remains dangerous.
4. **Measurements not yet executed.** MEAS-01 to 08 and ENV-01 to 07 determine whether FR-11 can be demonstrated with a real model. If none passes, report degraded behaviour and FR-11 status honestly.
5. **Real academic data not verified.** Without Faisal's verification, the demo should use correct unavailable/partial behaviour with synthetic curricula and explain it.

# 4. Time budget

| Item | Hours |
|---|---|
| Contract freeze, upkeep, decision log and reviews A2–A6 | 6 |
| Architecture reviews A8 and risk tracking A7 | 2 |
| Pattern verification A9 and UML reconciliation A10 | 8 |
| SAD V1.0, report sections A11 and AI register A12 | 10 |
| **Architecture duties total** | **about 26** |
| Model evaluation with QA | 3–4 |
| M7 to M9 implementation | about 11 |
| **Total after Ranim's acceptance** | **about 40** |

The accepted workload is ambitious. It does not authorize technical shortcuts, silent contract changes or invented approvals. Mustafa/Ahmad confirmation should settle D1 before the redistribution is treated as a team commitment.

# 5. What the architect does not do

* Choose colours, typography, layout, logo or mascot, or approve the creative direction on aesthetic grounds.
* Rewrite other people's code in review; request changes or pair if asked.
* Accept temporary contract violations to meet the deadline. Use the change process or reduce scope through Mustafa.
* Record approvals or verifications on behalf of others.
* Treat Ranim's acceptance as proof of Mustafa's or Ahmad's confirmation.
