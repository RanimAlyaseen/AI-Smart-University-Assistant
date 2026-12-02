---
title: "D1 — RAG Ownership Decision Record"
project: "AI Smart University Assistant"
date: "29 November 2026"
baseline: "Architecture Release V0.2.2"
---

# Decision status

**Ranim accepted; Mustafa and Ahmad confirmation pending.**

This record documents Ranim's explicit acceptance on 29 November 2026. It does not state or imply that Mustafa or Ahmad has confirmed the redistribution.

# Context

The implementation handoff identified a capacity conflict. Ahmad's backend plan was already estimated at about 48 h without M7–M9. Assigning retrieval, the Ollama gateway and the RAG assistant to the same critical path would raise that estimate and leave no slack. Architecture Release V0.2.2 had proposed these modules for the architect, but the proposal had not been a confirmed team assignment.

# Ranim's accepted ownership

Ranim has accepted responsibility for:

1. **M7 — Knowledge Retrieval**: retrieval implementation, evidence selection and the existing insufficient/conflict behaviour.
2. **M8 — AI Gateway/Ollama**: the local-model adapter and gateway integration behind the existing adapter boundary.
3. **M9 — RAG Assistant**: retrieval/gateway orchestration and validated answer assembly with citations under the existing output contract.
4. **Model evaluation with QA**: executing and recording agreed model/environment measurements with QA participation, while preserving QA's independent verification role.

# Pending confirmations

| Person | Role in D1 | Recorded status |
|---|---|---|
| Ranim | Accepts M7, M8, M9 and model evaluation with QA | **Accepted, 29 Nov 2026** |
| Mustafa | Confirms workload redistribution and project scheduling | **Pending; not inferred** |
| Ahmad | Confirms the backend boundary/handoff and redistribution | **Pending; not inferred** |

When Mustafa and Ahmad respond, append their actual dated confirmation or objection. Do not backfill or paraphrase an approval that was not explicitly given.

# Consequences

* The planned implementation load moves M7–M9 from Ahmad's already-full backend chain to Ranim, subject to the pending confirmations above.
* Ranim's total remaining workload becomes about 40 h: approximately 26 h architecture duties, 11 h M7–M9 implementation and 3–4 h model evaluation.
* Ranim must protect the architect's review responsibilities while implementing the accepted modules.
* QA remains responsible for independent checks; working "with QA" does not turn Ranim's own test results into QA approval.
* If the confirmations do not arrive or the workload proves infeasible, Mustafa must make a scope or ownership decision rather than allowing silent reassignment.

# Guardrails

This decision changes **responsibility allocation only**. It does not change:

* Architecture Release V0.2.2 or its technical baseline;
* OpenAPI schemas or assistant output contracts;
* the database schema or transaction/concurrency rules;
* module boundaries, security requirements or the ban on free-form unvalidated answers;
* any team member's recorded approval or verification status.

# References

* `docs/architecture/README.md` — canonical Architecture Release V0.2.2 index.
* `docs/architecture/docs/source-markdown/Architecture_Foundation_and_Technical_Blueprint_V0.2.md` — module plan and implementation constraints.
* `docs/architecture/docs/source-markdown/Correction_Register_and_Changelog_V0.2.2.md` — measurement/environment work.
* `00_README_Implementation_Handoff.md` — implementation-handoff decisions and workload context.
* `04_System_Architect_Responsibilities_Ranim.md` — Ranim's implementation-phase responsibility matrix.
