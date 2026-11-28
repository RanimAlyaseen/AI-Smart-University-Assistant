# Pending Decisions and Approvals

**AI Smart University Assistant | Business Analysis V1.1 | Draft pending review**

Derived from the consolidated [SRS](SRS.md), Sections 26 and 40.6–40.8. The SRS is the canonical baseline; original section and requirement IDs are retained. Update derived files together with the SRS after approved changes. Numbered references refer to the [reference list](references.md).

## 26. Outstanding Validation and Dependencies

The authoritative outstanding decisions register is in Sections 38 and 40. Academic program and cohort, special grade and repeat rules, curriculum requirements, authentication, AI provider, test conditions, privacy arrangements and final team approval are unresolved unless explicitly verified. Preliminary architecture can proceed with configurable rules; final acceptance cannot assume unresolved rules are official.

### 40.6 Pending decisions

All decisions below remain pending unless the team records actual approval.

| ID | Privacy decision | Owner |
| --- | --- | --- |
| PD-01 | Identify controller | PM / Architect |
| PD-02 | Identify lawful processing conditions | Architect |
| PD-03 | Approve AI provider | Architect / Backend |
| PD-04 | Review international transfer requirements | Architect |
| PD-05 | Approve privacy notice | Architect / PM |
| PD-06 | Approve retention/deletion procedures | Architect |
| PD-07 | Establish data subject request handling | PM / Architect |
| PD-08 | Approve deployment/transmission security | Architect / Backend |
| PD-09 | Confirm real-student research authorization | BA / PM |
| PD-10 | Confirm synthetic demo dataset | QA / BA |

| ID | Business decision | Owner |
| --- | --- | --- |
| BD-01 | Select supported Software Engineering program code | BA |
| BD-02 | Select curriculum version and cohort | BA |
| BD-03 | Confirm grade inclusion/exclusion | BA |
| BD-04 | Confirm historical repeat GPA behavior | BA |
| BD-05 | Confirm GPA rounding | BA |
| BD-06 | Confirm elective groups | BA |
| BD-07 | Confirm internship conditions | BA |
| BD-08 | Confirm capstone/practical conditions | BA |
| BD-09 | Confirm equivalencies | BA |
| BD-10 | Approve authentication | Architect / Backend |
| BD-11 | Approve admin account provisioning | Architect |
| BD-12 | Approve knowledge base validation | BA / Architect |
| BD-13 | Confirm document languages | BA / Architect |
| BD-14 | Approve performance test conditions | QA |
| BD-15 | Approve compatibility test environments | QA / Frontend |
| BD-16 | Approve requirements baseline | PM |

### 40.7 Version history and approval

| Version | Change |
| --- | --- |
| V0.1 | Initial problem, scope and requirements |
| V1.0 | Expanded research, requirements, models and feasibility |
| V1.1 | Consolidated permissions, data, sources, traceability, academic rules, graduation activity and privacy; November 28, 2026 |

| Reviewer | Responsibility | Status |
| --- | --- | --- |
| Faisal | Requirements, academic rules and source accuracy | Pending |
| Mustafa | Scope, planning and baseline | Pending |
| Raneem | Data, permissions, architecture and legal feasibility | Pending |
| Ghina | User interaction/usability | Pending |
| Ahmad | Business logic and backend feasibility | Pending |
| Mahmoud | Frontend behavior | Pending |
| Abdulilah | Traceability and acceptance criteria | Pending |
| Ghaith | Value and operational assumptions | Pending |

### 40.8 Architecture handover checklist

☑ Permissions, data dictionary, MoSCoW and source matrices drafted

☑ FR/NFR/BR/UC traceability and 39 planned tests drafted

☑ All 10 analysis diagrams included

☑ Academic and privacy registers drafted

☐ Official academic rules verified for applicable cohort — pending

☐ Evidence copies archived and academic references human-verified — pending

☐ Stakeholder evidence collected or limitations recorded — pending

☐ Authentication, AI provider and privacy decisions approved — pending

☐ Architecture/API and data model reviewed; FPA assumptions reassessed — pending

☐ Final team approval and actual AI reviewer records — pending

Preliminary architecture may proceed using the documented requirements, pending decisions and configurable academic rules. Final design approval requires applicable rules, privacy controls, API responsibilities, logical data model and acceptance criteria to be validated. The project-level AI usage register must incorporate Section 28 and actual reviewers for all V1.1 activities.

End of Business Analysis and Requirements Specification V1.1.
