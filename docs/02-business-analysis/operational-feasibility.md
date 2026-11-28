# Operational Feasibility and Expected Value

**AI Smart University Assistant | Business Analysis V1.1 | Draft pending review**

Derived from the consolidated [SRS](SRS.md), Sections 22 and 23. The SRS is the canonical baseline; original section and requirement IDs are retained. Update derived files together with the SRS after approved changes. Numbered references refer to the [reference list](references.md).

## 22. Operational Feasibility

The prototype can potentially operate independently from OIS because students enter planning data manually and administrators maintain a limited reference dataset. It is intended to complement official processes, not modify institutional records. Student and staff acceptance, actual workload effects and ease of use remain unmeasured.

| Operational challenge | Potential impact | Mitigation |
| --- | --- | --- |
| Incorrect student data | Inaccurate estimates | Validation and missing-data guidance |
| Outdated regulations | Misleading answers | Versioned approved documents |
| AI hallucinations | Unsupported advice | Grounding and uncertainty handling |
| Limited adoption | Reduced usefulness | Usability tests and onboarding |
| No official integration | Manual entry effort | Simple data entry |
| Privacy concerns | Loss of trust | Data minimization and access controls |
| Curriculum variation | Wrong graduation estimate | Cohort-specific configuration |
| AI outage | Interrupted assistance | Independent deterministic functions and clear error |

Training: students need basic account, record entry, GPA interpretation, timetable, study planner and AI limitation instructions; administrators need source verification, rule updates, access control and version management training. Operational feasibility is conditional on accurate rules, usable interfaces, privacy safeguards, available reference administrators and successful testing. Institutional deployment and adoption are not established.

## 23. Business Value and Expected Benefits

| Potential benefit | Type | Proposed measurement |
| --- | --- | --- |
| Faster GPA and conflict assessment | Tangible | Compare manual and system task times / correctness |
| Faster academic information retrieval | Tangible | Compare manual search and assistant task times |
| Reduced repetitive staff inquiries | Tangible | Staff inquiry records or validated estimates |
| Improved academic organization | Intangible | Task-completion evaluation and feedback |
| Better awareness of graduation requirements | Intangible | Scenario-based student evaluation |
| Improved information transparency | Intangible | Evaluate citations and uncertainty handling |

No actual financial savings are claimed. The Finance Analyst owns cost-benefit calculations, NPV, ROI and payback. See Project Management V1.0 for effort assumptions; avoid confusing modeled conventional effort with prototype effort.
