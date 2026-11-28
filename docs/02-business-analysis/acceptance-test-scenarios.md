# Planned Acceptance Test Scenarios

**AI Smart University Assistant | Business Analysis V1.1 | Draft pending review**

Derived from the consolidated [SRS](SRS.md), Sections 21 and 35 (includes traceability; tests not executed). The SRS is the canonical baseline; original section and requirement IDs are retained. Update derived files together with the SRS after approved changes. Numbered references refer to the [reference list](references.md).

## 21. Preliminary Acceptance Test Scenarios

| ID | Scenario | Expected result |
| --- | --- | --- |
| TC-01 | Authenticate with valid and invalid credentials | Correct access granted or denied |
| TC-02 | Add, modify and delete course | Records updated correctly |
| TC-03 | Submit invalid grades or credits | Invalid values rejected |
| TC-04 | View weekly timetable | Correct schedule displayed |
| TC-05 | Enter invalid interval | Validation error |
| TC-06 | Enter overlapping and adjacent classes | Only actual overlaps flagged |
| TC-07 | Calculate GPA from reference test values | Expected GPA returned |
| TC-08 | Calculate GPA with missing grades | Applicable inclusion rules followed |
| TC-09 | Compare records with test curriculum | Completed/outstanding requirements correct |
| TC-10 | Submit valid academic question | Question processed |
| TC-11 | Ask question supported by regulations | Supported answer and source displayed |
| TC-12 | Ask question without evidence | Uncertainty disclosed |
| TC-13 | Generate plan with limited study time | Feasible plan generated |
| TC-14 | Modify and save plan | Updated plan retained |
| TC-15 | Attempt unauthorized reference change | Access denied |
| TC-16 | Change records and reopen dashboard | Updated indicators shown |
| TC-17 | Attempt access to another student’s data | Access denied |
| TC-18 | Simulate AI service failure | Safe error displayed |
| TC-19 | Submit simultaneous ordinary requests | Performance and scalability evaluated |
| TC-20 | Restore test database backup | Backed-up records restored |

TC-21–TC-39 are included in Section 35. All cases are planned; none are claimed as executed here. The QA Engineer must add precise inputs, environment, actual outputs, status and evidence.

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
