---
title: "Implementation Handoff Pack"
subtitle: "AI Smart University Assistant, from Release V0.2.2 to the 6 December submission"
date: "29 November 2026"
---

# 1. What is in this pack

| File | For | Purpose |
|---|---|---|
| `01_Creative_Design_Brief_Ghina.md` | Ghina | Creative brief: the problem, fixed constraints, what to explore, two-directions process, tokens, screens and states |
| `02_Frontend_Guidelines_Mahmoud.md` | Mahmoud | React/TypeScript structure, tokens, OpenAPI client, states, auth, forms, accessibility and testing |
| `03_Backend_Guidelines_Ahmad.md` | Ahmad | Module boundaries, layers, business-rule porting, transactions, security, contract compliance, logging, patterns and testing |
| `04_System_Architect_Responsibilities_Ranim.md` | Ranim | Architect duties plus Ranim's accepted M7, M8, M9 and model-evaluation ownership, pending team confirmation |
| `05_Team_Workflow.md` | Everyone | Repository, branches, PRs, contract changes, integration checkpoints, defects and Definition of Done |
| `06_Quality_Review_Checklists.md` | Reviewers | UI/UX, frontend, backend, API/DB contract and QA checklists |
| `D1_RAG_Ownership_Decision.md` | Everyone | Decision record for RAG/Ollama ownership, acceptance and outstanding confirmations |

**Baseline:** Architecture Release V0.2.2 at `docs/architecture/`. Nothing in this pack changes the architecture, stack, requirements, API contract, database schema or module boundaries. Where this pack and Release V0.2.2 disagree, Release V0.2.2 wins.

**Source note.** The original request was cut off at "9. Quality Review Criteria — 1. UI/UX design quality and". Anything after that point is missing; the checklists cover a reasonable scope (UI/UX, frontend, backend, API/DB contract and QA).

# 2. Workload and implementation constraints

**2.1 RAG and Ollama ownership.** Ranim has accepted responsibility for M7 retrieval, M8 AI gateway/Ollama, M9 RAG assistant, and model evaluation with QA. This is Ranim's recorded acceptance, not a claim that the redistribution has been approved by the whole team. Mustafa's and Ahmad's confirmations remain pending; see `D1_RAG_Ownership_Decision.md`.

**2.2 Two creative directions must be timeboxed.** Ghina's plan is 21 h and wireframes were due 1 Dec. Two real directions add about 4 to 5 h. The brief limits each direction to one style tile applied to the same two screens, due **30 Nov 21:00**, decided **1 Dec 10:00**. Without that box, the frontend (already the capacity bottleneck at 43 h) waits for design. Ghina's revised load is about 26 h; the low-traffic screens (profile and admin) should stay at wireframe fidelity to absorb it.

**2.3 Assistant personality has a hard limit.** The assistant's answer text is assembled by the backend from validated claims; free-form model text is never shown (Blueprint §7.1). Personality therefore lives in framing: question hints, status messages, insufficient/conflict/degraded copy and citation presentation. It does not come from prompt changes that would alter the output contract.

**2.4 Progress visualisation must not compute academic results.** The presentation layer must use values returned by the API (`credit_progress`, requirement statuses and counts). It must not calculate academic results. A single progress ring would also hide `unresolved`, which is central to honest system behaviour.

**2.5 Distinctiveness belongs in uncertainty states.** GPA unavailable with a partial estimate, unresolved graduation, insufficient evidence, degraded assistant, stale plan and "changed in another tab" need one coherent status language. This is higher-value and cheaper than decoration.

**2.6 Ghina building Tailwind components is optional.** It is recommended only if Ghina is comfortable in React/Tailwind. Otherwise she delivers tokens and component specifications and reviews Mahmoud's PRs visually.

**2.7 Repository-path references.** The canonical architecture location in PR #2 is `docs/architecture/`. Older handoff references such as `architecture/SUA_Release_V0.2.2/` and `docs/03-architecture/` should be read as references to that canonical location; this clarification does not change any technical contract.

# 3. Decisions and confirmations

| ID | Decision | Owner | Status | Recommendation |
|---|---|---|---|---|
| **D1** | Who builds M7 to M9 and performs model evaluation | Mustafa with Ranim and Ahmad | **Ranim accepted; Mustafa/Ahmad confirmation pending** | Record confirmations without inferring or inventing them |
| D2 | Does Ghina build Tailwind components? | Ghina and Mahmoud | Pending | Only if Ghina is comfortable; otherwise tokens and specs |
| D3 | Canonical repository | Mustafa | PR #2 targets the shared repository; final team confirmation is not recorded here | Use `docs/architecture/` for the V0.2.2 baseline |
| D4 | Creative direction | Ghina after feasibility review | Pending | Decide from the two timeboxed directions |

# 4. D1 implementation ownership recorded by Ranim

Subject to the pending Mustafa/Ahmad confirmation recorded above, Ranim has accepted:

* **M7 — Knowledge Retrieval:** retrieval implementation and evidence-quality behaviour.
* **M8 — AI Gateway/Ollama:** local model adapter and gateway integration within the existing adapter boundary.
* **M9 — RAG Assistant:** orchestration of retrieval and validated answer assembly within the existing API/output contract.
* **Model evaluation with QA:** model measurements and selection evidence in coordination with QA; this does not replace QA's independent review.

This ownership update changes responsibility allocation only. It does **not** revise Architecture Release V0.2.2, the OpenAPI contract, database schema, module boundaries, transaction rules or security requirements.
