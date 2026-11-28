# Business Data Requirements

**AI Smart University Assistant | Business Analysis V1.1 | Draft pending review**

Derived from the consolidated [SRS](SRS.md), Section 32. The SRS is the canonical baseline; original section and requirement IDs are retained. Update derived files together with the SRS after approved changes. Numbered references refer to the [reference list](references.md).

## 32. Business Data Requirements

The logical data dictionary defines requirements rather than a final physical schema. Raneem must review relationships, field types and validation in the architecture phase. Identifiers are unique unless otherwise stated; references must resolve to authorized existing entities.

### BDE-01 — User Account

Related requirements: FR-01. Data elements and validation: User ID (unique); email/login (valid, unique); password hash (required for local password auth); role (Student/Admin); status (Active/Disabled); created timestamp. Never store plaintext passwords.

### BDE-02 — Student Academic Profile

Related requirements: FR-09, FR-16. Data elements and validation: Profile ID; user ID (Student); program code, admission cohort and curriculum version (required for graduation assessment); preferred study hours (optional, nonnegative). No unnecessary legal names, national ID, address or official student number.

### BDE-03 — Course Record

Related requirements: FR-02. Data elements and validation: Course record ID; student ID; course code/name; academic period; curriculum course reference (conditional); planned ECTS (valid credit). Distinguish student-entered records from verified information.

### BDE-04 — Course Attempt and Grade

Related requirements: FR-03, FR-07, FR-08. Data elements and validation: Attempt ID; course record; attempt period; attempt sequence (positive/chronological); letter grade (conditional); grade status; applicable ECTS (valid; positive if GPA-weighted); derived grade point; data origin; updated timestamp. Preserve historical attempts and distinguish missing from failing grades.

### BDE-05 — Academic Period

Related requirements: FR-02, FR-07. Data elements and validation: Period ID; academic year; semester (Fall/Spring/Summer); start/end dates (optional, ordered).

### BDE-06 — Timetable Slot

Related requirements: FR-04–FR-06. Data elements and validation: Slot ID; student ID; owned course record; period; day (Mon–Sun); start/end time (start earlier); optional location. Compare only same student/period/day.

### BDE-07 — Grading Rule

Related requirements: FR-03, FR-07, FR-08, FR-15. Data elements and validation: Rule ID/version; letter grade; coefficient (0–4 when applicable); GPA inclusion rule; completion classification; effective period; source; verification status (Pending/Verified/Superseded). Do not invent numeric coefficients.

### BDE-08 — Curriculum

Related requirements: FR-09, FR-15. Data elements and validation: Curriculum ID; program code/name; version; applicable cohort; required total ECTS; minimum graduation GPA; official source URL; verification status.

### BDE-09 — Curriculum Requirement

Related requirements: FR-09, FR-15. Data elements and validation: Requirement ID; curriculum reference; type (Compulsory/Elective Group/Internship/Capstone/Other); course code or elective group as applicable; required ECTS where applicable; completion condition; source. Represent non-GPA practical obligations separately.

### BDE-10 — Regulation Document

Related requirements: FR-10–FR-12, FR-15. Data elements and validation: Document ID/title; source URL; language; version; effective date when available; retrieved timestamp; status (Draft/Verified/Published/Archived); verified by (before publication); document content/file reference.

### BDE-11 — Regulation Section

Related requirements: FR-11, FR-12. Data elements and validation: Section ID; document reference; article number/heading/page where available; traceable section content; optional retrieval metadata excluding unnecessary personal data.

### BDE-12 — Study Plan

Related requirements: FR-13, FR-14. Data elements and validation: Plan ID; student ID; title; start/end dates; available study duration (nonnegative); academic priorities; status (Draft/Saved); updated timestamp.

### BDE-13 — Study Plan Session

Related requirements: FR-13, FR-14. Data elements and validation: Session ID; plan reference; optional owned course; date within plan; start/end time (ordered); activity description. Sessions cannot overlap classes or other sessions.

### BDE-14 — Academic Completion Record

Related requirements: FR-09. Data elements and validation: Completion ID; student ID; applicable curriculum requirement; status (Incomplete/In Progress/Completed/Unresolved); completion date if recorded; evidence origin (student-entered/verified).

### BDE-15 — Security and Administrative Event

Related requirements: FR-01, FR-15; NFR-01, NFR-02. Data elements and validation: Event ID; actor if applicable; event type; timestamp; minimal target reference; result (Successful/Rejected). Never log passwords, tokens, full AI conversations or unnecessary private data.

### 32.1 Derived data and logical relationships

| Derived information | Inputs / computation |
| --- | --- |
| Grade points and semester/cumulative GPA | Attempts, grades, eligible ECTS and applicable grading rules |
| Timetable conflicts | Same student/period/day valid intervals |
| Eligible completed / outstanding ECTS | Curriculum and eligible completions |
| Graduation assessment | Curriculum, GPA and all completion conditions |
| AI academic answer | Question, approved sources and grounding verification |
| Free study time and plan | Timetable, available time, preferences and priorities |
| Dashboard indicators | Current academic and timetable data |

One account may have one student profile; a profile has many course records, timetable slots, study plans and completion records. One course record has many attempts; one academic period has many course records and slots; a curriculum has many requirements; a document has many sections; a study plan has many sessions. Academic records match requirements via validated course identifiers or approved equivalencies. Recalculate or invalidate derived outputs when source data changes.

| Entity | States and transitions |
| --- | --- |
| User account | Active ↔ Disabled (controlled provisioning) |
| Regulation document | Draft → Verified → Published → Archived |
| Study plan | Draft → Saved; Saved → Draft for revision |
| Graduation assessment | Unavailable / Unresolved / Outstanding / Estimated Satisfied; recalculated after changes |
| Completion record | Incomplete / In Progress / Completed / Unresolved; update based on evidence |

### 32.2 FPA alignment

| Existing logical group | Business data entities |
| --- | --- |
| D1 | BDE-01, BDE-02 |
| D2 | BDE-03, BDE-04, BDE-05, BDE-14 |
| D3 | BDE-06 |
| D4A | BDE-07 |
| D4B | BDE-08, BDE-09 |
| D4C | BDE-10, BDE-11 |
| D5 | BDE-12, BDE-13 |

BDE-15 is proposed as internal control data, not a separate user-visible logical file. The 144 UFP estimate remains preliminary; verify DET/RET/FTR and reassess after design. Logical business entities are not automatically additional ILFs.
