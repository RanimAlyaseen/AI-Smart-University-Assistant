# Requirements Traceability Matrix

**AI Smart University Assistant | Business Analysis V1.1 | Draft pending review**

Derived from the consolidated [SRS](SRS.md), Sections 20, 34 and 35. The SRS is the canonical baseline; original section and requirement IDs are retained. Update derived files together with the SRS after approved changes. Numbered references refer to the [reference list](references.md).

## 20. Requirements Traceability Overview

The consolidated traceability matrix is provided in Section 35 and supersedes the preliminary FR–UC–TC mapping of V1.0. It retains all existing IDs and adds business rules, user stories, business data entities and additional planned tests. Traceability measures documentation coverage, not implemented or executed test coverage.

## 34. Requirements Source Matrix

| ID | Source | Status |
| --- | --- | --- |
| SRC-01 | Team-selected seven capabilities | Project concept; formal approval pending |
| SRC-02 | Business Analysis V1.0 | Internal baseline |
| SRC-03 | Project Management V1.0 | Internal planning baseline |
| SRC-04 | ISU education regulations [18,23] | Official source identified; applicability pending |
| SRC-05 | ISU program 0911001 [19,21] | Official source; cohort pending |
| SRC-06 | ISU program 0911002 [20,22] | Official source; cohort pending |
| SRC-07 | ISU regulations/directives [11,24] | Official reference |
| SRC-08 | Academic literature [1–8] | Academic sources; human verification pending |
| SRC-09 | KVKK Law No. 6698 [25] | Legal source; applicability review pending |
| SRC-10 | SWE307 announcement [17] | Instructor requirements |
| SRC-11 | Business/technical recommendations | Analytical derivation; approval pending |
| SRC-12 | Student surveys | Not conducted or provided |
| SRC-13 | Stakeholder interviews | Not conducted or provided |
| SRC-14 | Usability observation | Pending implementation |

| FR | Primary SRC | Supporting SRC | Validation status |
| --- | --- | --- | --- |
| FR-01 | 02 | 09, 11 | Authentication approach pending |
| FR-02 | 01 | 02, 05, 06 | Proposed baseline |
| FR-03 | 01 | 04 | Grade rules partially verified in prior draft |
| FR-04 | 01 | 02 | Proposed baseline |
| FR-05 | 01 | 11 | Proposed baseline |
| FR-06 | 01 | 11 | Algorithm defined; testing pending |
| FR-07 | 01 | 04 | Weighting source-supported; inclusion details pending |
| FR-08 | 04 | 11 | Special grades require confirmation |
| FR-09 | 01 | 04, 05, 06 | Curriculum-specific validation pending |
| FR-10 | 01 | 08 | Proposed baseline |
| FR-11 | 01 | 04, 07, 08 | Knowledge base validation pending |
| FR-12 | 11 | 08 | Proposed transparency requirement |
| FR-13 | 01 | 08 | Proposed baseline |
| FR-14 | 02 | 11 | Proposed baseline |
| FR-15 | 02 | 04, 07 | Admin responsibility pending |
| FR-16 | 02 | 01 | Proposed baseline |

| NFR | SRC IDs | Validation method |
| --- | --- | --- |
| NFR-01 | 09, 11 | Auth/authorization tests |
| NFR-02 | 09 | Privacy/data-flow review |
| NFR-03 | 01, 04–06 | Reference-based tests |
| NFR-04 | 08, 11 | User task evaluation |
| NFR-05 | 11 | Controlled response time test |
| NFR-06 | 11 | Failure/invalid input tests |
| NFR-07 | 04, 07, 11 | Reference update demo |
| NFR-08 | 08, 11 | Grounding/uncertainty evaluation |
| NFR-09 | 11 | Browser testing |
| NFR-10 | 10, 11 | Demo environment testing |
| NFR-11 | 11 | Concurrent user testing |
| NFR-12 | 11 | Keyboard/labels/contrast |
| NFR-13 | 04, 11 | Input integrity tests |
| NFR-14 | 11 | Backup restoration |

Source numbers refer to SRC identifiers above. No FR is attributed to completed surveys or interviews. Numeric targets are project assumptions, not institutional rules.

## 35. Complete Requirements Traceability Matrix

IDs in the following compact tables retain their prefixes: BR = Business Rule, UC = Use Case, US = User Story, TC = Test Case and BDE = Business Data Entity. Section 15 contains the full use case descriptions and additional rule applications.

| FR | BR | UC | US | TC | BDE |
| --- | --- | --- | --- | --- | --- |
| FR-01 | 01, 10, 14 | 08 | 01, 15 | 01, 17, 21 | 01, 15 |
| FR-02 | 01, 14 | 01 | 02 | 02, 17 | 02, 03, 05 |
| FR-03 | 01, 02, 03, 06 | 01 | 03 | 03, 08 | 03, 04, 07 |
| FR-04 | 01, 04 | 02 | 04 | 04 | 03, 05, 06 |
| FR-05 | 01, 04 | 02 | 04, 05 | 05, 06, 22 | 03, 05, 06 |
| FR-06 | 04 | 02 | 05 | 06, 22 | 05, 06 |
| FR-07 | 02, 03, 07, 12 | 03 | 06 | 07, 23, 24 | 03, 04, 05, 07 |
| FR-08 | 06, 07 | 03 | 06 | 08, 23, 24 | 04, 07 |
| FR-09 | 05, 07, 12, 15 | 04 | 07 | 09, 25, 26, 27 | 02, 03, 04, 07, 08, 09, 14 |
| FR-10 | 08, 09 | 05 | 08 | 10 | 10, 11 |
| FR-11 | 08, 13 | 05 | 08, 09 | 11, 28 | 10, 11 |
| FR-12 | 09, 13 | 05 | 10 | 12, 18, 28 | 10, 11 |
| FR-13 | 11, 12 | 06 | 11 | 13, 29 | 02, 03, 06, 12, 13 |
| FR-14 | 01, 11 | 06 | 12 | 14, 29 | 12, 13 |
| FR-15 | 10, 13, 14 | 07 | 13, 15 | 15, 30 | 07, 08, 09, 10, 11, 15 |
| FR-16 | 01, 12, 14 | 09 | 14 | 16, 17, 31 | 02, 03, 04, 06, 07, 08, 09, 14 |

| NFR | TC IDs | Reviewer |
| --- | --- | --- |
| NFR-01 | 01, 17, 21, 30, 32 | QA / Backend |
| NFR-02 | 17, 32, 33, 34 | QA / Architect |
| NFR-03 | 06–09, 22–27 | QA / BA |
| NFR-04 | 35 | QA / UX |
| NFR-05 | 19 | QA |
| NFR-06 | 03, 05, 18, 36 | QA / Developers |
| NFR-07 | 30 | Architect / QA |
| NFR-08 | 11, 12, 28 | QA / BA |
| NFR-09 | 37 | QA / Frontend |
| NFR-10 | 38 | QA |
| NFR-11 | 19 | QA |
| NFR-12 | 39 | UX / QA |
| NFR-13 | 03, 05, 24, 26, 36 | QA / Backend |
| NFR-14 | 20 | QA / Backend |

| ID | Scenario | Expected result |
| --- | --- | --- |
| TC-21 | Access protected resource after logout | Access rejected |
| TC-22 | Compare slots in different periods/days | No false conflict |
| TC-23 | Calculate GPA for repeated course | Verified repeat rule followed |
| TC-24 | Evaluate missing, exempt and nonnumeric grades | Applicable rules followed; unresolved reported |
| TC-25 | Graduation: enough ECTS but insufficient GPA | GPA outstanding |
| TC-26 | Graduation: missing compulsory course or duplicate credits | Missing course shown; no improper double count |
| TC-27 | Graduation: incomplete internship or missing curriculum | Outstanding or unresolved/unavailable |
| TC-28 | Question with conflicting/outdated sources | Uncertainty disclosed |
| TC-29 | Generate or revise plan conflicting with classes | Rejected or revised before saving |
| TC-30 | Publish unverified rule or unauthorized update | Rejected; valid authorized update succeeds |
| TC-31 | Change records and refresh dashboard | Updated indicators displayed |
| TC-32 | Inspect credentials, requests and logs | No plaintext secrets or unnecessary private data |
| TC-33 | Inspect external AI inputs | No unauthorized records or unnecessary identifiers |
| TC-34 | Simulate privacy and deletion request | Approved procedure followed and documented |
| TC-35 | Conduct usability tasks | At least 90% task completion |
| TC-36 | Simulate invalid data or persistence failure | Valid records not corrupted |
| TC-37 | Test agreed desktop/mobile browsers | Core functions work |
| TC-38 | Run controlled demonstration session | Core system remains operational |
| TC-39 | Evaluate keyboard navigation, labels, contrast | Agreed accessibility criteria satisfied |

Planned test inventory: TC-01–TC-39. Functional traceability: 16/16 = 100% mapped to use cases, business rules and planned tests. NFR traceability: 14/14 = 100% mapped to planned tests. This is documentation coverage only. No execution or pass rate is claimed. QA must record exact test cases, results, environment and evidence.
