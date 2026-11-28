# Functional Requirements

**AI Smart University Assistant | Business Analysis V1.1 | Draft pending review**

Derived from the consolidated [SRS](SRS.md), Section 10. The SRS is the canonical baseline; original section and requirement IDs are retained. Update derived files together with the SRS after approved changes. Numbered references refer to the [reference list](references.md).

## 10. Functional Requirements

| ID | Requirement (all Must) | Acceptance criteria |
| --- | --- | --- |
| FR-01 | Secure sign in and sign out | Valid credentials grant access; invalid credentials are rejected; logout terminates the session. |
| FR-02 | Add, edit and remove own course records | Valid records can be created, changed and removed; another student’s records cannot be accessed. |
| FR-03 | Record grades and credits | Valid grades and credits are saved; unsupported grades and invalid credits are rejected. |
| FR-04 | Display weekly timetable | Saved slots appear on correct days and times. |
| FR-05 | Manage class time slots | Valid slots are saved; invalid intervals are rejected; existing slots can be modified or removed. |
| FR-06 | Detect timetable conflicts | Overlapping same-period, same-day classes are flagged; adjacent intervals are not. |
| FR-07 | Calculate semester and cumulative GPA | Results match independently calculated expected values using applicable verified rules. |
| FR-08 | Handle missing and special grades | Missing grades are not treated as completed failing grades; applicable inclusion rules are followed. |
| FR-09 | Track graduation requirements | Completed, outstanding and unresolved conditions match applicable curriculum rules. |
| FR-10 | Submit natural-language university questions | Valid questions are accepted and processed. |
| FR-11 | Provide regulation-grounded AI answers with sources | Substantive answers identify supporting approved documents and applicable passages. |
| FR-12 | Disclose insufficient evidence | Unsupported or conflicting questions return uncertainty and appropriate official guidance. |
| FR-13 | Generate personalized study plans | Plans respect available study time, preferences and class commitments. |
| FR-14 | Review, revise and save study plans | Valid modifications are retained; conflicting sessions are rejected or corrected. |
| FR-15 | Manage academic reference information | Authorized admins can update valid rules; unauthorized or unverified publication is rejected. |
| FR-16 | Display student dashboard | Current course, GPA, timetable conflict and graduation indicators reflect the student’s records. |

Sources and priorities are detailed in Sections 33–34. All requirements are proposed for team approval.
