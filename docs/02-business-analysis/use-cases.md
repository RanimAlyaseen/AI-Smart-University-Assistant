# Use Cases

**AI Smart University Assistant | Business Analysis V1.1 | Draft pending review**

Derived from the consolidated [SRS](SRS.md), Sections 14, 15 and 36. The SRS is the canonical baseline; original section and requirement IDs are retained. Update derived files together with the SRS after approved changes. Numbered references refer to the [reference list](references.md).

## 14. UML Use Case Diagram

System boundary: AI Smart University Assistant. Student interacts with UC-01–UC-06, UC-08 and UC-09; administrator interacts with UC-07 and UC-08. The external AI service supports UC-05 and UC-06 if selected. Authentication is a precondition rather than a mandatory repeated include relationship. No generalization or extend relationship is required for the selected high-level model; such relationships may be added only where semantically justified.

**Figure 2. UML use case diagram — nine primary use cases.**
![Figure 2. UML use case diagram — nine primary use cases.](diagrams/use-case.png)

## 15. Detailed Use Case Descriptions

### UC-01 — Manage Courses and Grades

Primary actor: Student. Supporting actor: None. Description: Manage Courses and Grades within the authorized advisory application. Related requirements: FR-02, FR-03. Related business rules: BR-01, BR-02, BR-03, BR-06, BR-07, BR-14, BR-15.

Preconditions: Student authenticated; relevant grade rules available for numeric mapping. Trigger: Open course management.

Main success flow: Display records; select or add course; enter period, credits and grade; validate; save; update dependent indicators.

Alternative flow: Edit/delete existing record or record another attempt. Exception flow: Invalid values or unknown grading rules: reject unsupported input or mark mapping unresolved.

Postconditions: Authorized records saved; official records unchanged.

### UC-02 — Manage Timetable

Primary actor: Student. Supporting actor: None. Description: Manage Timetable within the authorized advisory application. Related requirements: FR-04–FR-06. Related business rules: BR-01, BR-04, BR-14.

Preconditions: Student authenticated; associated course available. Trigger: Open timetable.

Main success flow: Select course; enter day and time interval; validate; compare same-period slots; display conflicts and timetable.

Alternative flow: Modify/remove a slot; save an overlapping slot with warning. Exception flow: Invalid range or unauthorized course: reject.

Postconditions: Timetable updated and conflicts identified.

### UC-03 — Calculate GPA

Primary actor: Student. Supporting actor: None. Description: Calculate GPA within the authorized advisory application. Related requirements: FR-07, FR-08. Related business rules: BR-01, BR-02, BR-03, BR-06, BR-07, BR-12.

Preconditions: Authenticated; applicable grade rules available. Trigger: Request GPA calculation.

Main success flow: Retrieve attempts; select eligible records; apply repeat rules; calculate weighted points and eligible credits; display advisory semester or cumulative GPA and rule version.

Alternative flow: Select different semester. Exception flow: Missing rules, invalid records or zero eligible credits: display unavailable.

Postconditions: Advisory GPA shown when reliable.

### UC-04 — Track Graduation Progress

Primary actor: Student. Supporting actor: None. Description: Track Graduation Progress within the authorized advisory application. Related requirements: FR-09. Related business rules: BR-01, BR-05, BR-07, BR-12, BR-14, BR-15.

Preconditions: Authenticated; student curriculum identified. Trigger: Open graduation progress.

Main success flow: Retrieve records and applicable verified curriculum; resolve repeats/equivalencies; compute eligible ECTS and GPA; evaluate compulsory, elective and practical conditions; display outstanding and unresolved requirements.

Alternative flow: Update records and reassess. Exception flow: Unavailable curriculum or insufficient rules: show unavailable/unresolved.

Postconditions: Advisory assessment with source version shown.

### UC-05 — Ask University Assistant

Primary actor: Student. Supporting actor: external AI service if used. Description: Ask University Assistant within the authorized advisory application. Related requirements: FR-10–FR-12. Related business rules: BR-08, BR-09, BR-12, BR-13, BR-14.

Preconditions: Authenticated; knowledge base accessible. Trigger: Submit academic question.

Main success flow: Validate question; retrieve applicable sources; assess evidence; generate minimized grounded candidate; verify support; display answer with source.

Alternative flow: Request clarification for ambiguity. Exception flow: Insufficient, conflicting or outdated evidence: disclose uncertainty; service failure: safe error.

Postconditions: Supported information or explicit limitation returned; no official decisions.

### UC-06 — Generate and Revise Study Plan

Primary actor: Student. Supporting actor: external AI service if used. Description: Generate and Revise Study Plan within the authorized advisory application. Related requirements: FR-13, FR-14. Related business rules: BR-01, BR-11, BR-12, BR-14.

Preconditions: Authenticated; sufficient planning data. Trigger: Request study plan.

Main success flow: Enter priorities and availability; retrieve courses and timetable; identify free periods; generate candidate; validate sessions; review; save accepted plan.

Alternative flow: Revise preferences or sessions before saving. Exception flow: Invalid input or infeasible schedule: warn and require revision.

Postconditions: Valid accepted plan saved; no official decisions.

### UC-07 — Manage Academic Reference Data

Primary actor: Administrator. Supporting actor: None. Description: Manage Academic Reference Data within the authorized advisory application. Related requirements: FR-15. Related business rules: BR-02, BR-05, BR-07, BR-08, BR-10, BR-13, BR-14.

Preconditions: Authenticated and authorized administrator. Trigger: Open reference management.

Main success flow: Select rule/document/curriculum; provide source and version; validate; verify; publish; make current version available; invalidate outdated derived results.

Alternative flow: Correct, archive or deactivate superseded data. Exception flow: Unauthorized or unverified publication: reject.

Postconditions: Versioned reference information stored; official records unchanged.

### UC-08 — Sign In and Sign Out

Primary actor: Student or Administrator. Supporting actor: None. Description: Sign In and Sign Out within the authorized advisory application. Related requirements: FR-01. Related business rules: BR-01, BR-10, BR-14.

Preconditions: Existing valid account; not disabled. Trigger: Open sign-in or select logout.

Main success flow: Validate credentials; determine role; establish session; permit authorized operations; terminate session on logout.

Alternative flow: Already authenticated user opens permitted page. Exception flow: Invalid credentials, disabled account or expired session: deny access.

Postconditions: Access granted or terminated as applicable.

### UC-09 — View Academic Dashboard

Primary actor: Student. Supporting actor: None. Description: View Academic Dashboard within the authorized advisory application. Related requirements: FR-16. Related business rules: BR-01, BR-02, BR-04, BR-05, BR-06, BR-07, BR-12, BR-15.

Preconditions: Authenticated student. Trigger: Open dashboard.

Main success flow: Retrieve own records and timetable; calculate current indicators; retrieve graduation assessment; display academic summary.

Alternative flow: Select component for detailed view. Exception flow: Missing data: mark unavailable; never fabricate values.

Postconditions: Current advisory overview displayed.

## 36. Business Rules Mapping to Detailed Use Cases

| Business rule | Related use cases |
| --- | --- |
| BR-01 | UC-01, UC-02, UC-03, UC-04, UC-06, UC-08, UC-09 |
| BR-02 | UC-01, UC-03, UC-07, UC-09 |
| BR-03 | UC-01, UC-03 |
| BR-04 | UC-02, UC-09 |
| BR-05 | UC-04, UC-07, UC-09 |
| BR-06 | UC-01, UC-03, UC-09 |
| BR-07 | UC-01, UC-03, UC-04, UC-07, UC-09 |
| BR-08 | UC-05, UC-07 |
| BR-09 | UC-05 |
| BR-10 | UC-07, UC-08 |
| BR-11 | UC-06 |
| BR-12 | UC-03, UC-04, UC-05, UC-06, UC-09 |
| BR-13 | UC-05, UC-07 |
| BR-14 | UC-01, UC-02, UC-04, UC-05, UC-06, UC-07, UC-08 |
| BR-15 | UC-01, UC-04, UC-09 |

All 15 business rules map to at least one use case: 15/15 = 100% documentation traceability. Section 15 incorporates the rule references directly into each use case, so duplicate descriptions from the former addendum have been consolidated. Rule links in Section 35 represent direct requirement-level dependencies; use case links may include additional cross-cutting rules.
