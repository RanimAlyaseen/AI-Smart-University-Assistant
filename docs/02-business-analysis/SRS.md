# AI Smart University Assistant

## Business Analysis and Requirements Specification

Istinye University | SWE307 – Software Systems Analysis and Design | Fall 2026

Responsible member: Faisal (Business Analyst)
Version: 1.1 | Revision date: November 28, 2026
Status: Consolidated requirements draft – pending team approval
Final submission deadline: December 6, 2026, 23:59

Document purpose: provide a single integrated business analysis baseline for architecture, implementation, testing and value analysis. This document combines V1.0 and V1.1, retains the existing identifiers and incorporates the additional tables and models. It is not an official university system specification or evidence of completed software or stakeholder validation.

### Document map

Sections 1–8: project context and research. Sections 9–19: requirements and analysis models. Sections 20–29: traceability, tests, feasibility and governance. Section 30: references. Sections 31–40: permissions, business data, prioritization, source mapping, rule verification, evidence and privacy. For the final SWE307 report, reorganize the relevant content under the instructor’s mandatory headings 5.2, 5.3, 5.4, 5.6 and 5.10 (operational feasibility); integrate the contribution matrix, AI statement and references into the shared report.

## 1. Introduction

The AI Smart University Assistant is an intelligent academic planning and support application. It centralizes academic information, supports deterministic academic calculations and provides regulation-grounded conversational assistance. It complements, rather than replaces, official university information systems and academic advisors.

- Course and grade management.
- Timetable management.
- GPA calculation.
- Timetable conflict detection.
- Graduation progress tracking.
- Regulation-based AI assistant.
- Personalized study planner.

Supporting functionality includes secure authentication, student dashboards and authorized management of academic reference information.

## 2. Problem Definition

Students need to manage courses, grades, GPA, timetables and graduation requirements while interpreting university regulations. Academic information is published through resources such as OIS, academic calendars, curriculum information packages and regulations. Consulting several sources can make academic planning more complex and may result in overlooked conflicts, incomplete requirements or inefficient use of study time.

Potential problems include fragmented information, manual GPA calculations, timetable overlaps, uncertainty about graduation requirements, difficulty locating applicable regulations, and limited personalized planning assistance. These are hypotheses: public document review establishes the existence of separate academic resources but does not measure student difficulties or satisfaction.

### 2.1 Problem statement

Students require a centralized academic planning tool integrating course records, GPA calculation, timetable conflict detection, graduation progress assessment, source-grounded academic assistance and personalized study planning, while preserving the authority of official university systems.

## 3. Project Objectives

Develop a functional academic planning prototype that reduces unnecessary manual calculations, improves information accessibility, supports organized study planning and protects student academic information.

| ID | Proposed success criterion | Target |
| --- | --- | --- |
| SC-01 | GPA accuracy | All approved deterministic GPA cases match expected results |
| SC-02 | Conflict detection | All approved overlap cases match expected results |
| SC-03 | Graduation tracking | All approved curriculum cases match expected results |
| SC-04 | AI transparency | Substantive regulation answers cite supporting sources |
| SC-05 | Insufficient evidence | All designated unsupported cases disclose uncertainty |
| SC-06 | Performance | 95% of ordinary non-AI requests within 2 seconds under agreed conditions |
| SC-07 | Security | No successful unauthorized access in approved test suite |
| SC-08 | Usability | At least 90% designated task completion |

All targets are proposed acceptance criteria, not measured results.

## 4. Project Scope

### 4.1 In scope

Student and administrator authentication; course, grade and credit management; timetable entry and conflict detection; semester and cumulative GPA; curriculum-based graduation tracking; approved regulation knowledge base and sourced AI responses; study plan generation and revision; student dashboard; reference administration; responsive web application and academic data protection.

### 4.2 Out of scope

Official registration, grade modification, graduation approval, payments, attendance monitoring, native mobile apps, official assignment submission or grading, unauthorized university integrations, automatic OIS synchronization, replacement of advisors, and training an LLM from scratch. Notifications and advanced analytics are not part of the initial approved core scope.

### 4.3 Constraints and 4.4 Assumptions

| Constraints | Assumptions |
| --- | --- |
| Fixed deadline, limited budget and development time | Manual academic data entry; one verified sample curriculum |
| Dependence on accurate official rules and AI availability | Existing web frameworks and AI components can be reused |
| Privacy, security and variable curriculum versions | Administrators maintain versioned academic references |
| No confirmed official API or institutional deployment authorization | Deterministic calculations; synthetic demo data; advisory outputs only |

## 5. Stakeholder Analysis

| Stakeholder | Interest / influence | Needs | Expected benefit |
| --- | --- | --- | --- |
| Students | High / Medium | Accurate personal academic planning | Convenience and organization |
| Academic advisors | High / Medium | Reliable calculations and clear limitations | Reduced repetitive advising |
| Student affairs / registrar | High / High | Accurate regulations and curriculum information | Consistent information |
| University administration | High / High | Reliable student support | Improved services |
| IT department | High / High | Security and maintainability | Controlled deployment |
| System administrators | High / High | Reference update tools | Maintainable information |
| Development team | High / High | Clear requirements and acceptance criteria | Successful delivery |

Interest, influence and benefits are preliminary judgments. Students and administrators are the only proposed human application actors; advisors and other staff remain stakeholders unless the scope changes. See Section 31 for permissions.

## 6. Academic Literature Review

Educational chatbots can offer conversational assistance, information retrieval and personalized learning support. Okonkwo and Ade-Ibijola [1] review educational chatbot applications and implementation challenges. Wollny et al. [2] examine educational uses including mentoring and personalization, highlighting the need for evaluation aligned with learning objectives. Kuhail et al. [3] examine chatbot interaction design and evaluation, supporting a usable conversational interface.

Academic advising research provides a more direct application context. Chan et al. [4] explore conversational support for programme advisement. Kuhail et al. [5] investigate student engagement with chatbot-based academic advising. Lucien and Park [6] describe an advising chatbot intervention. These approaches suggest that conversational tools can complement academic support, without independently making official academic decisions.

Lewis et al. [7] introduce retrieval-augmented generation for knowledge-intensive tasks. Retrieval of relevant, versioned institutional documents before answer generation is appropriate for regulation-based questions. Guan et al. [8] review chatbots supporting self-regulated learning, including planning and monitoring. The proposed study planner applies these ideas while allowing students to revise recommendations.

| Ref. | Research area | Application |
| --- | --- | --- |
| [1] | Educational chatbots | Student information assistance |
| [2] | Educational chatbot review | Mentoring and personalized support |
| [3] | Chatbot interaction | Usability and evaluation |
| [4] | Programme advising | Academic planning assistance |
| [5] | Academic advising chatbot | User-centered advising interface |
| [6] | University advising intervention | Student support |
| [7] | Retrieval-augmented generation | Source-grounded answers |
| [8] | Self-regulated learning | Study planning and review |

Research gap and contribution: the project integrates GPA calculation, conflict detection, graduation tracking, grounded AI answers and study planning into a single institution-oriented prototype. This is an integration contribution, not a claim that the individual technologies are novel. Eight peer-reviewed academic references are listed in Section 30; the team must open and verify each reference and its applicability before submission.

## 7. Existing Solutions and Competitor Analysis

ISU OIS [9,16] supports official academic processes and institutional records. MyStudyLife [14] supports student schedules and academic organization. Stellic [15] supports degree planning and progress tracking. These are different product categories; the proposed prototype is not a replacement for institutional systems.

| Capability | ISU OIS | MyStudyLife | Stellic | Proposed |
| --- | --- | --- | --- | --- |
| Official course registration | Yes | Not assessed | Institution-dependent | No |
| Academic planning | Available | Available | Available | Planned |
| Timetable management | Academic scheduling | Available | Available | Planned |
| ISU-specific GPA | Official records | Not established | Not established | Planned |
| Conflict detection | Not assessed | Not assessed | Scheduling support | Planned |
| Graduation progress | Not assessed | Not established | Available | Planned |
| ISU regulation AI | Not established | Not established | Not established | Planned |
| Study planning | Not assessed | Available | Academic planning | Planned |

Not established or not assessed does not mean absent. Product descriptions must be rechecked by the team before making comparative claims. The intended differentiator is the combined academic planning capabilities and applicable ISU references.

## 8. Fact-Finding and Requirements Discovery

Document review is the documented fact-finding method. The public sources identified in Sections 30, 38 and 39 inform the proposed requirements. Stakeholder surveys, interviews and observation remain planned; no results are claimed.

| Evidence | Document / information | Implication |
| --- | --- | --- |
| FF-01 | ISU course selection procedures [9] | Complement OIS and official advising |
| FF-02 | ISU academic calendar [10] | Consider relevant academic periods |
| FF-03 | Software Engineering curriculum [12] | Use course identifiers and credit data |
| FF-04 | Regulations and directives [11] | Maintain versioned reference rules |
| FF-05 | Fall 2026 course selection announcement [13] | Keep official registration outside scope |

Findings: official registration belongs to OIS; curriculum and regulation information must be selected according to the student’s applicable program and effective rules. These findings do not establish adoption, satisfaction, time savings or staff workload reductions. See Section 39 for additional evidence and archiving instructions.

### 8.1 Proposed student survey

- Which academic year are you enrolled in?
- How often do you calculate GPA manually?
- How difficult is timetable organization?
- Have you experienced overlapping classes?
- How confident are you about graduation requirements?
- How difficult is locating relevant university regulations?
- How much time do you spend searching for academic information?
- Would you use a regulation assistant that cites its sources?
- Would a personalized study plan be useful?
- Which of the seven proposed capabilities is most useful?
- What privacy concerns do you have?
- What other academic planning problems do you experience?

### 8.2 Proposed interview questions

- What academic planning difficulties are most common?
- Which procedures generate repeated inquiries?
- What limitations exist in current tools?
- Which rules are difficult to understand?
- What should an AI assistant be allowed to answer?
- What safeguards are necessary?
- How should outdated or inaccurate information be handled?

Potential participants: students, academic advisors and student affairs staff. Research is voluntary and must follow the approved privacy procedure. No survey or interview responses are available.

## 9. Fishbone Diagram and Root Cause Analysis

Main problem: inefficient academic planning and difficulty accessing relevant academic information. Potential causes: information fragmentation (separate sources and versions); scheduling (manual comparisons and overlaps); academic rules (grade interpretation and different curricula); student support (locating guidance and possible advisor availability limitations); planning habits (incomplete records, manual time allocation and prioritization). The causes are hypotheses, not measured root causes; document review supports the existence of multiple sources.

**Figure 1. Fishbone (Ishikawa) diagram — preliminary root-cause hypotheses.**
![Figure 1. Fishbone (Ishikawa) diagram — preliminary root-cause hypotheses.](diagrams/fishbone.png)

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

## 11. Non-Functional Requirements

| ID | Category | Requirement / proposed acceptance |
| --- | --- | --- |
| NFR-01 | Security | Backend role and ownership enforcement; no plaintext credentials; unauthorized access rejected. |
| NFR-02 | Privacy | Restrict academic records; minimize personal data sent to AI; apply Section 40. |
| NFR-03 | Accuracy | All approved deterministic GPA, conflict and graduation tests match expected results. |
| NFR-04 | Usability | At least 90% of designated tasks completed in agreed evaluation. |
| NFR-05 | Performance | At least 95% ordinary non-AI requests within 2 seconds under agreed conditions. |
| NFR-06 | Reliability | Invalid inputs and service failures cause clear errors without corrupting records. |
| NFR-07 | Maintainability | Authorized reference updates require no core code changes. |
| NFR-08 | AI transparency | Answers include applicable sources or disclose uncertainty. |
| NFR-09 | Compatibility | Core functions operate on agreed desktop/mobile browser environments. |
| NFR-10 | Availability | Application remains operational throughout controlled tests and demo. |
| NFR-11 | Scalability | Proposed 20 concurrent users under agreed test workload. |
| NFR-12 | Accessibility | Keyboard navigation, accessible labels and readable contrast across core interfaces. |
| NFR-13 | Data integrity | Invalid grades, credits, curriculum entries and intervals rejected. |
| NFR-14 | Recoverability | Demonstrate successful restoration of test database backup. |

QA must define environment, dataset, browser versions, measurement procedure and exact accessibility criteria. Targets are not test results. See Section 35.

## 12. User Roles and Business Rules

Student: manage own academic information, use calculations, access regulation assistant and study planner. Administrator: maintain grading rules, curricula and regulation sources; no unrestricted student record access. External AI service: technical supporting actor receiving minimized authorized input only. Full permission matrix: Section 31.

| ID | Business rule |
| --- | --- |
| BR-01 | Students may access and modify only their own academic planning records. |
| BR-02 | GPA follows applicable verified university grade and credit rules. |
| BR-03 | GPA-weighted course credits must be valid and positive. |
| BR-04 | Conflicts occur when valid intervals overlap on the same day and academic period. |
| BR-05 | Graduation assessment uses the applicable curriculum version. |
| BR-06 | Missing grades remain distinct from completed grades. |
| BR-07 | Repeated courses follow verified academic rules. |
| BR-08 | Regulation answers use applicable approved reference information. |
| BR-09 | Insufficient or conflicting evidence is disclosed. |
| BR-10 | Only authorized administrators modify shared academic references. |
| BR-11 | Study plans respect timetable commitments, available study time and non-overlapping sessions. |
| BR-12 | GPA, graduation and study recommendations are advisory. |
| BR-13 | Academic references retain source, version and verification status. |
| BR-14 | The application cannot modify official academic records. |
| BR-15 | Completed courses and credits are not counted more than applicable rules permit. |

## 13. Academic Calculation and Decision Logic

### 13.1 GPA

GPA = sum(eligible course credits × grade coefficient) / sum(eligible GPA credits). Use deterministic software logic, applicable ECTS weighting, verified inclusion and repeat rules. If eligible denominator is zero or necessary rules are missing, return unavailable rather than a fabricated number.

| Synthetic course | Credits | Coefficient | Weighted points |
| --- | --- | --- | --- |
| A | 6 | 4.00 | 24.00 |
| B | 5 | 3.00 | 15.00 |
| C | 4 | 2.50 | 10.00 |
| D | 5 | 2.00 | 10.00 |
| Total | 20 | — | 59.00 |

Illustrative GPA = 59 / 20 = 2.95. See Section 38 for the academic rules register and repeated-course example.

### 13.2 Timetable conflicts

Compare valid intervals belonging to the same student, academic period and day. A conflict exists if Start A < End B AND Start B < End A. Reject invalid intervals. Adjacent classes do not overlap; existing conflicts may be saved for planning but must be flagged.

| Slot A | Slot B | Outcome |
| --- | --- | --- |
| Mon 09:00–11:00 | Mon 10:00–12:00 | Conflict |
| Mon 09:00–11:00 | Mon 11:00–13:00 | No conflict |
| Mon 09:00–11:00 | Tue 09:00–11:00 | No conflict |
| Mon 09:00–12:00 | Mon 10:00–11:00 | Conflict |

### 13.3 Graduation tracking

Compare completed courses, approved equivalencies, elective categories, credit totals, minimum cumulative GPA and applicable internship/capstone/practical requirements against the selected curriculum. Credit progress = eligible completed ECTS / required ECTS × 100. Example: 180 / 240 × 100 = 75%; 60 credits outstanding. Synthetic values do not establish graduation eligibility; other conditions must also be evaluated.

### 13.4 AI answer and study planning

Validate question; retrieve relevant approved regulation passages; assess sufficiency; prepare minimized grounded input; generate a candidate; verify support; present a cited response or uncertainty. For study plans, derive free time from timetable, preferences and course priorities; generate candidate sessions; validate no overlaps or excess time; allow review and revision before saving. AI must not replace deterministic academic calculations.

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

## 16. User Stories

| ID | User story | Acceptance criterion |
| --- | --- | --- |
| US-01 | As a student, I want to sign in securely, so that my academic information remains private. | Valid users access only authorized records. |
| US-02 | As a student, I want to manage courses, so that my academic records remain organized. | Add, edit and remove course records. |
| US-03 | As a student, I want to record grades, so that I can monitor academic performance. | Valid grade and credit values saved. |
| US-04 | As a student, I want to view my timetable, so that I can organize classes. | Slots appear correctly. |
| US-05 | As a student, I want to identify conflicts, so that I can avoid overlapping classes. | Overlaps flagged correctly. |
| US-06 | As a student, I want to calculate GPA, so that I can understand my academic performance. | Results match reference cases. |
| US-07 | As a student, I want to track graduation requirements, so that I know what remains incomplete. | Outstanding and unresolved conditions shown. |
| US-08 | As a student, I want to ask academic questions, so that I can find relevant information. | Valid questions processed. |
| US-09 | As a student, I want to see supporting sources, so that I can evaluate AI answers. | Supported answers cite sources. |
| US-10 | As a student, I want to receive uncertainty warnings, so that I am not misled. | Unsupported answers not presented as facts. |
| US-11 | As a student, I want to generate a personalized study plan, so that I can organize my study time. | Plan respects commitments and preferences. |
| US-12 | As a student, I want to revise my study plan, so that I can adapt it to changes. | Valid changes retained. |
| US-13 | As a administrator, I want to update academic references, so that information remains relevant. | Authorized validated updates stored. |
| US-14 | As a student, I want to view a centralized dashboard, so that I can monitor academic progress. | Current indicators displayed. |
| US-15 | As a administrator, I want to use protected administrative access, so that unauthorized users cannot modify rules. | Unauthorized updates rejected. |

## 17. UML Activity Diagrams

Activity diagrams show initial and final nodes, action flows, decisions and alternative paths for critical academic functions. Graduation assessment is included separately in Section 37. The detailed use cases cover authentication and reference management; additional diagrams may be produced if needed for implementation.

**Figure 6. Timetable conflict detection: validate, compare, flag and display.**
![Figure 6. Timetable conflict detection: validate, compare, flag and display.](diagrams/activity-timetable.png)

**Figure 7. GPA calculation: validate applicable rules and eligible records, calculate and display.**
![Figure 7. GPA calculation: validate applicable rules and eligible records, calculate and display.](diagrams/activity-gpa.png)

**Figure 8. Regulation assistant: retrieve, assess, generate and verify.**
![Figure 8. Regulation assistant: retrieve, assess, generate and verify.](diagrams/activity-ai-assistant.png)

**Figure 9. Personalized study planning: generate, validate, revise and save.**
![Figure 9. Personalized study planning: generate, validate, revise and save.](diagrams/activity-study-planner.png)

## 18. Data Flow Diagrams

External entities: E1 Student, E2 Administrator, E3 External AI Service (if used). Context diagram: one process exchanges credentials, academic records, timetable inputs, queries, planning preferences, requests and results with the entities. The AI service receives minimized prompts and returns candidate outputs. Data stores appear only at decomposed levels.

**Figure 3. DFD context diagram — application boundary.**
![Figure 3. DFD context diagram — application boundary.](diagrams/dfd-context.png)

### 18.1 Level 0 processes and stores

| Process | Description | Principal data stores |
| --- | --- | --- |
| 1.0 | Authentication | D1 |
| 2.0 | Course and grade management | D2 |
| 3.0 | Timetable and conflict management | D3 |
| 4.0 | GPA and graduation analysis | D2, D4 |
| 5.0 | Regulation-based AI assistance | D4 |
| 6.0 | Personalized study planning | D2, D3, D5 |
| 7.0 | Academic reference management | D4 |
| 8.0 | Dashboard management | D2, D3, D4; calculated indicators |

| Store | Logical information |
| --- | --- |
| D1 | User accounts and roles |
| D2 | Academic records, course attempts, academic periods and completion records |
| D3 | Timetable slots |
| D4 | Grading rules, curriculum requirements and regulation documents |
| D5 | Study plans and sessions |

**Figure 4. DFD Level 0 — main processes and logical data stores.**
![Figure 4. DFD Level 0 — main processes and logical data stores.](diagrams/dfd-level-0.png)

### 18.2 Level 1 — decomposition of Process 5.0

| Process | Description |
| --- | --- |
| 5.1 | Validate student query |
| 5.2 | Retrieve relevant regulations from D4 |
| 5.3 | Assess evidence and prepare grounded prompt |
| 5.4 | Generate and verify candidate answer |
| 5.5 | Return supported answer or uncertainty |

The boundary flows are the student query and sourced answer or uncertainty, regulation information from D4, and the grounded prompt and generated answer exchanged with the AI service. Invalid queries and insufficient evidence route directly to the response process. Level 1 is intended to balance with the parent 5.0 process; architecture review must verify final diagram and implementation consistency.

**Figure 5. DFD Level 1 — regulation assistant decomposition.**
![Figure 5. DFD Level 1 — regulation assistant decomposition.](diagrams/dfd-level-1.png)

## 19. Decision Tables and Rule Reduction

Y = yes; N = no; — = condition irrelevant or action not taken; X = action taken. Complete tables show theoretical binary combinations, including logically unreachable ones; reduced tables preserve the same decision outcomes.

### 19.1 Timetable conflict detection

C1 means same student, applicable period and day; C2 means overlap; C3 means valid intervals. A1 flags conflict, A2 reports no conflict, A3 rejects invalid interval.

| Condition / action | R1 | R2 | R3 | R4 | R5 | R6 | R7 | R8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C1 | Y | Y | Y | Y | N | N | N | N |
| C2 | Y | Y | N | N | Y | Y | N | N |
| C3 | Y | N | Y | N | Y | N | Y | N |
| A1 | X | — | — | — | — | — | — | — |
| A2 | — | — | X | — | X | — | X | — |
| A3 | — | X | — | X | — | X | — | X |

| Reduced condition / action | R1 | R2 | R3 | R4 |
| --- | --- | --- | --- | --- |
| C1 | Y | Y | N | — |
| C2 | Y | N | — | — |
| C3 | Y | Y | Y | N |
| A1 | X | — | — | — |
| A2 | — | X | X | — |
| A3 | — | — | — | X |

Reduction: 2³ = 8 theoretical rules become 4. Invalid intervals always reject, so C1 and C2 are irrelevant in that case. When valid classes are not comparable, overlap is irrelevant.

### 19.2 AI answer handling

C1 = approved applicable source available; C2 = evidence sufficient; C3 = generation and verification succeed. A1 = sourced answer; A2 = disclose insufficient evidence; A3 = safe failure message.

| Condition / action | R1 | R2 | R3 | R4 | R5 | R6 | R7 | R8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C1 | Y | Y | Y | Y | N | N | N | N |
| C2 | Y | Y | N | N | Y | Y | N | N |
| C3 | Y | N | Y | N | Y | N | Y | N |
| A1 | X | — | — | — | — | — | — | — |
| A2 | — | — | X | X | X | X | X | X |
| A3 | — | X | — | — | — | — | — | — |

| Reduced condition / action | R1 | R2 | R3 | R4 |
| --- | --- | --- | --- | --- |
| C1 | Y | Y | Y | N |
| C2 | Y | Y | N | — |
| C3 | Y | N | — | — |
| A1 | X | — | — | — |
| A2 | — | — | X | X |
| A3 | — | X | — | — |

Reduction: 8 theoretical rules become 4. Missing approved sources or insufficient evidence always prevent substantive answers, independent of generation success.

### 19.3 Graduation assessment

C1 = applicable verified rules available; C2 = academic information complete; C3 = all configured graduation conditions satisfied. A1 = estimated satisfied; A2 = outstanding; A3 = unresolved; A4 = unavailable.

| Condition / action | R1 | R2 | R3 | R4 | R5 | R6 | R7 | R8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C1 | Y | Y | Y | Y | N | N | N | N |
| C2 | Y | Y | N | N | Y | Y | N | N |
| C3 | Y | N | Y | N | Y | N | Y | N |
| A1 | X | — | — | — | — | — | — | — |
| A2 | — | X | — | — | — | — | — | — |
| A3 | — | — | X | X | — | — | — | — |
| A4 | — | — | — | — | X | X | X | X |

| Reduced condition / action | R1 | R2 | R3 | R4 |
| --- | --- | --- | --- | --- |
| C1 | Y | Y | Y | N |
| C2 | Y | Y | N | — |
| C3 | Y | N | — | — |
| A1 | X | — | — | — |
| A2 | — | X | — | — |
| A3 | — | — | X | — |
| A4 | — | — | — | X |

Reduction: 8 combinations become 4. Rules unavailable override other conditions; incomplete records prevent a reliable final assessment. Known outstanding conditions should still be displayed alongside unresolved items. Only the university can confirm official graduation.

## 20. Requirements Traceability Overview

The consolidated traceability matrix is provided in Section 35 and supersedes the preliminary FR–UC–TC mapping of V1.0. It retains all existing IDs and adds business rules, user stories, business data entities and additional planned tests. Traceability measures documentation coverage, not implemented or executed test coverage.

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

## 24. Risk Analysis

| ID | Risk | Likelihood / impact | Mitigation |
| --- | --- | --- | --- |
| R-01 | Incorrect GPA rules | Medium / High | Verify applicable rules |
| R-02 | Incorrect curriculum | Medium / High | Versioned, validated curricula |
| R-03 | AI hallucination | High / High | Grounded answers, uncertainty |
| R-04 | Unauthorized access | Medium / High | Access control tests |
| R-05 | Development delay | Medium / High | Prioritize core features |
| R-06 | AI outage | Medium / Medium | Independent core functions |
| R-07 | Incomplete records | High / Medium | Validation and indicators |
| R-08 | Changing requirements | Medium / Medium | Change control |
| R-09 | Low user acceptance | Medium / Medium | User-centered evaluation |
| R-10 | Outdated documents | Medium / High | Review and version control |

Risk ratings are qualitative planning estimates; coordinate with the Project Manager’s risk register.

## 25. Requirements Validation and Change Management

Review scope, sources, FR/NFR, business rules, diagrams, implementation feasibility and test traceability before approval. For each change, record description, rationale, affected IDs, architecture and implementation effects, schedule, cost and test implications, and Project Manager approval. Update the relevant baseline and notify impacted members. Do not silently change academic rules or mandatory scope.

## 26. Outstanding Validation and Dependencies

The authoritative outstanding decisions register is in Sections 38 and 40. Academic program and cohort, special grade and repeat rules, curriculum requirements, authentication, AI provider, test conditions, privacy arrangements and final team approval are unresolved unless explicitly verified. Preliminary architecture can proceed with configurable rules; final acceptance cannot assume unresolved rules are official.

## 27. Team Coordination

| Role | Coordination responsibility |
| --- | --- |
| Mustafa — PM | Scope, scheduling, WBS, FPA, effort and approval |
| Faisal — BA | Requirements, research and academic rules |
| Raneem — Architect | Data model, permissions, architecture and APIs |
| Ghina — UX/UI | User flows, usability and interface needs |
| Ahmad — Backend | Validation, deterministic business logic and services |
| Mahmoud — Frontend | User interactions, interface behavior and integration |
| Abdulilah — QA | Traceability, acceptance criteria and execution evidence |
| Ghaith — Finance | Expected benefits, operational feasibility and value |

## 28. AI Usage Statement

| Content | AI used / tool | Purpose | Proposed human reviewer |
| --- | --- | --- | --- |
| Problem, objectives, scope and stakeholders | Yes / ChatGPT | Draft and organization | Faisal |
| Literature and fact-finding | Yes / ChatGPT | Source discovery, synthesis and research instruments | Faisal |
| Requirements, rules and models | Yes / ChatGPT | Refinement, modeling and draft verification | Faisal / Raneem |
| Diagrams | Yes / ChatGPT; Graphviz used for rendering | Diagram drafting and rendering | Faisal / Raneem |
| Traceability and planned tests | Yes / ChatGPT | Mapping and test planning | Faisal / Abdulilah |
| Operational feasibility and risks | Yes / ChatGPT | Preliminary assessment | Faisal / Mustafa |
| References and academic rules | Yes / ChatGPT | Source organization and rule extraction | Faisal |
| Permissions, data, MoSCoW and privacy | Yes / ChatGPT | V1.1 extension and consolidation | Faisal / Raneem / Mustafa |

All human reviews are pending unless the responsible member actually verifies the content. Graphviz is a diagram rendering tool, not an AI model. Merge this statement into the complete instructor-required project-level AI Usage Statement, recording actual reviewers and any further tool use.

## 29. Conclusion

This analysis establishes a requirements baseline for the seven core capabilities and supporting services. Deterministic algorithms protect academic calculation accuracy, source-grounded AI supports information retrieval, and controlled permissions protect academic records. The analysis supports system design, implementation, testing and finance. Final approval depends on validated academic rules, evidence, privacy decisions and successful implementation. Sections 31–40 complete the V1.1 details.

## 30. References

[1] Okonkwo, C. W., & Ade-Ibijola, A. (2021). Chatbots applications in education: A systematic review. Computers and Education: Artificial Intelligence, 2, 100033. https://doi.org/10.1016/j.caeai.2021.100033

[2] Wollny, S., Schneider, J., Di Mitri, D., Weidlich, J., Rittberger, M., & Drachsler, H. (2021). Are we there yet? A systematic literature review on chatbots in education. Frontiers in Artificial Intelligence, 4, 654924. https://doi.org/10.3389/frai.2021.654924

[3] Kuhail, M. A., Alturki, N., Alramlawi, S., & Alhejori, K. (2023). Interacting with educational chatbots: A systematic review. Education and Information Technologies, 28, 973–1018. https://doi.org/10.1007/s10639-022-11177-3

[4] Chan, C. H., Lee, H. L., Lo, W. K., & Lui, K. F. A. (2018). Developing a chatbot for college student programme advisement. International Symposium on Educational Technology, 52–56. https://doi.org/10.1109/ISET.2018.00021

[5] Kuhail, M. A., Al Katheeri, H., Negreiros, J., Seffah, A., & Alfandi, O. (2022, online publication). Engaging students with a chatbot-based academic advising system. International Journal of Human-Computer Interaction. https://doi.org/10.1080/10447318.2022.2074645

[6] Lucien, R., & Park, S. (2024). Design and development of an advising chatbot as a student support intervention in a university system. TechTrends, 68, 79–90. https://doi.org/10.1007/s11528-023-00898-y

[7] Lewis, P., et al. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. Advances in Neural Information Processing Systems, 33. https://proceedings.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html

[8] Guan, R., Raković, M., Chen, G., & Gašević, D. (2025). How educational chatbots support self-regulated learning? A systematic review of the literature. Education and Information Technologies, 30, 4493–4518. https://doi.org/10.1007/s10639-024-12881-y

[9] Istinye University. Course Selection Procedures. https://international.istinye.edu.tr/en/announcements/course-selection-procedures

[10] Istinye University. Academic Calendar. https://www.istinye.edu.tr/en/student-registration/academic-calendar

[11] Istinye University. Regulations and Directives. https://www.istinye.edu.tr/en/university/regulations-and-directives

[12] Istinye University. Software Engineering Curriculum Information Package. https://akts.istinye.edu.tr/bilgipaketi/eobsakts/ogrenimprogrami/program_kodu/0911002/menu_id/p_33/tip/L/ln/en/print/1

[13] Istinye University. 2026–2027 Academic Year Fall Semester Course Selection Schedule. https://www.istinye.edu.tr/en/announcements/2026-2027-academic-year-fall-semester-course-selection-schedule

[14] MyStudyLife. Student Planner. https://mystudylife.com/

[15] Stellic. Student Journey and Academic Planning Platform. https://www.stellic.com/

[16] Istinye University. Student Information System. https://ois.istinye.edu.tr/

[17] ÖNER, A. (2026). SWE307 Term Project Announcement, Fall 2026. Istinye University.

[18] Istinye University. Associate and Undergraduate Education and Training Regulations, English-language document in January 2026 university directory, Articles 29, 30 and 33. https://www.istinye.edu.tr/system/files/yonetmelik/2026-01/istinye-university-associate-and-batchelers-degree-education-and-training-regulations.pdf

[19] Istinye University. Software Engineering Program 0911001 — Qualifications Requirements and Regulations. https://akts.istinye.edu.tr/bilgipaketi/eobsakts/kazanilanderecegereklilikleri/program_kodu/0911001/menu_id/p_26/tip/L/ln/en/submenuheader/2

[20] Istinye University. Software Engineering Program 0911002 — Qualifications Requirements and Regulations. https://ois.istinye.edu.tr/bilgipaketi/eobsakts/kazanilanderecegereklilikleri/program_kodu/0911002/menu_id/p_26/tip/L/ln/en/submenuheader/2

[21] Istinye University. Software Engineering Curriculum — 0911001. https://akts.istinye.edu.tr/bilgipaketi/eobsakts/ogrenimprogrami/program_kodu/0911001/menu_id/p_33/tip/L/ln/en/submenuheader/2

[22] Istinye University. Software Engineering Curriculum — 0911002. https://akts.istinye.edu.tr/bilgipaketi/eobsakts/ogrenimprogrami/program_kodu/0911002/menu_id/p_33/tip/L/ln/en/submenuheader/2

[23] Istinye University. Associate and Undergraduate Education Regulations — Turkish text. https://www.istinye.edu.tr/system/files/yonetmelik/2026-01/istinye-universitesi-on-lisans-ve-lisans-egitim-ogretim-yonetmeligi.pdf

[24] Istinye University. Regulations and Directives. https://www.istinye.edu.tr/en/university/regulations-and-directives

[25] Personal Data Protection Authority of Türkiye. Personal Data Protection Law No. 6698. https://www.kvkk.gov.tr/Icerik/6649/Personal-Data-Protection-Law

[26] Personal Data Protection Authority of Türkiye. Obligation to Inform. https://www.kvkk.gov.tr/Icerik/6641/Obligation-to-inform

[27] Personal Data Protection Authority of Türkiye. By-Law on Erasure, Destruction or Anonymization of Personal Data. https://www.kvkk.gov.tr/Icerik/6636/By-Law-on-Erasure-Destruction-or-Anonymization-of-Personal-Data

References [1]–[8] are the eight academic sources carried over from V1.0; [9]–[27] are university, product, course and legal sources. Source details are retained from the previous project drafts, not newly independently checked in this consolidation. Human reviewers must verify full bibliographic details, current availability, applicable regulatory versions and evidence copies before submission.

## 31. Role-Permission Matrix

| ID | Operation | Student | Administrator | External AI |
| --- | --- | --- | --- | --- |
| PER-01 | Sign in / out | Allow | Allow | Deny |
| PER-02 | View own dashboard | Allow | N/A | Deny |
| PER-03 | View own course records | Allow | Deny | Deny |
| PER-04 | Manage own courses | Allow | Deny | Deny |
| PER-05 | Modify own grades | Allow | Deny | Deny |
| PER-06 | Manage own timetable | Allow | Deny | Deny |
| PER-07 | Detect own conflicts | Allow | Deny | Deny |
| PER-08 | Calculate own GPA | Allow | Deny | Deny |
| PER-09 | Track own graduation | Allow | Deny | Deny |
| PER-10 | Submit academic questions | Allow | Not required | Process minimized input |
| PER-11 | View AI answers | Allow | Not required | Return candidate only |
| PER-12 | Generate own study plans | Allow | Deny | Process minimized input if used |
| PER-13 | Modify and save own plans | Allow | Deny | Deny |
| PER-14 | Read published regulations | Allow | Allow | Relevant excerpts only |
| PER-15 | View published grading rules | Allow | Allow | Deny |
| PER-16 | View applicable curriculum | Allow | Allow | Deny |
| PER-17 | Manage regulations | Deny | Allow | Deny |
| PER-18 | Manage grading rules | Deny | Allow | Deny |
| PER-19 | Manage curricula | Deny | Allow | Deny |
| PER-20 | Access another student’s records | Deny | Deny | Deny |
| PER-21 | Modify official records | Deny | Deny | Deny |
| PER-22 | Issue official graduation approval | Deny | Deny | Deny |
| PER-23 | Change application permissions | Deny | Deny by default | Deny |
| PER-24 | Unrestricted database operations | Deny | Deny | Deny |

Backend authentication, role authorization and ownership checks are mandatory; UI restrictions alone are insufficient. Admin accounts are provisioned through a controlled procedure. Academic advisors, student affairs, university IT and administration have no separate prototype roles. Authorized staff may use the Administrator role only if approved. Development access is separated from normal application accounts. No direct external AI database access. Log security failures without secrets or unnecessary data.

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

## 33. MoSCoW Prioritization

Must = essential; Should = important but deferrable only with approval; Could = desirable optional enhancement; Won’t = excluded from this release. FR-01–FR-16 are all Must Have, maintaining the approved proposed core baseline; see Section 10 for their acceptance criteria. NFR-05 and NFR-11 are Should Have targets; all other NFRs are Must Have. Legal and security obligations cannot be deferred. Unmet targets must be documented and reviewed.

| ID | Enhancement / excluded capability | Priority |
| --- | --- | --- |
| ENH-01 | Additional academic program support | Should |
| ENH-02 | Additional mobile UI refinement | Should |
| ENH-03 | GPA result export | Could |
| ENH-04 | Dark mode | Could |
| ENH-05 | Advanced dashboard charts | Could |
| ENH-06 | Saved AI history (privacy review required) | Could |
| ENH-07 | Native mobile application | Won’t |
| ENH-08 | Automatic OIS integration | Won’t |
| ENH-09 | Official course registration | Won’t |
| ENH-10 | Official grade modification | Won’t |
| ENH-11 | Official graduation approval | Won’t |
| ENH-12 | University-wide deployment | Won’t |

Enhancements are not additional committed FRs. Do not sacrifice the core features to implement them.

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

## 37. Graduation Progress Tracking Activity Diagram

Related: FR-09, UC-04, BR-01, BR-05, BR-07, BR-12, BR-14, BR-15. Authenticate and verify ownership; retrieve academic records; identify program, admission cohort and curriculum; validate applicable rules; resolve repeats and equivalencies; calculate eligible ECTS and GPA; evaluate compulsory, elective, internship, capstone and other applicable requirements; show result, reference version and advisory disclaimer.

| Status | Meaning |
| --- | --- |
| Unavailable | Applicable curriculum or essential rules unavailable |
| Unresolved | Insufficient or ambiguous information prevents reliable assessment |
| Outstanding | One or more configured requirements incomplete |
| Estimated Satisfied | All applicable configured verified conditions appear satisfied |

Known outstanding and unresolved conditions must both be displayed where they coexist. Never show Estimated Satisfied while any applicable condition is unresolved. Reject unauthorized access; do not count the same completion twice; distinguish student-entered information from verified evidence. Sufficient credits alone do not establish graduation eligibility.

**Figure 10. Graduation progress activity diagram — advisory evaluation.**
![Figure 10. Graduation progress activity diagram — advisory evaluation.](diagrams/activity-graduation.png)

## 38. Official Academic Rules Verification

The prior V1.1 source review identified the English-language January 2026 ISU education regulation [18], its Turkish counterpart [23], and two Software Engineering program records [19–22]. The following rules are carried forward from that review. Source-supported does not mean team-approved; verify the controlling Turkish text, effective date, subsequent amendments and cohort applicability before coding production rules.

### 38.1 GPA and grade scale

Articles 29 and 30 were identified in the previous draft as the source for the grade coefficients and ECTS-weighted GPA calculation. See Section 13.1 for the formula. The grade mapping below is the provisional reference baseline for validation.

| Letter grade | Coefficient |
| --- | --- |
| AA | 4.00 |
| BA | 3.50 |
| BB | 3.00 |
| CB | 2.50 |
| CC | 2.00 |
| DC | 1.50 |
| DD | 1.00 |
| FF | 0.00 |

| Other code | Meaning / treatment to verify |
| --- | --- |
| BI | Satisfactory; GPA treatment requires confirmation |
| BZ | Unsatisfactory; GPA treatment requires confirmation |
| DE | In progress; do not automatically count as completed failing grade |
| DZ | Failure due to absence; exact weighting pending |
| DÇ | Withdrawal; inclusion pending |
| MU | Exempt; reviewed regulation indicates ECTS may count toward earned credits but excluded from GPA; verify applicability |

General passing and conditional passing treatment (CC, DC, DD) requires verification of exceptions and applicable completion rules. Never invent a numeric coefficient for special statuses.

### 38.2 Repeated courses

Article 30 was identified as using the latest received grade for repeated courses, including summer-term repetitions. Preserve all attempts; do not automatically select the highest grade; avoid duplicate counting. Confirm historical semester GPA behavior, equivalencies, unfinished repeat attempts and special statuses.

| Synthetic course | ECTS | Previous | Latest | Weighted points |
| --- | --- | --- | --- | --- |
| A | 6 | BB | CC | 12 |
| B | 5 | — | AA | 20 |
| C | 4 | — | BA | 14 |
| Total | 15 | — | — | 46 |

Illustrative cumulative GPA = (6 × 2.00 + 5 × 4.00 + 4 × 3.50) / 15 = 46/15 = 3.066666…; displayed 3.07 is a proposed rounding convention, not a verified institutional rounding policy.

### 38.3 Graduation conditions

Article 33 was identified as specifying a general minimum cumulative GPA of 2.00 and completion of applicable academic obligations. The two Software Engineering qualification pages identify a four-year degree requiring at least 240 ECTS. Do not assume program codes 0911001 and 0911002 are interchangeable; identify the applicable cohort and verify course lists, elective groups, practical work, internship, capstone, substitutions and equivalencies.

| Case | ECTS / GPA | Other condition | Expected assessment |
| --- | --- | --- | --- |
| GD-01 | 240 / 2.50 | All applicable requirements satisfied | Estimated Satisfied |
| GD-02 | 230 / 3.00 | No other outstanding conditions | Outstanding: ECTS |
| GD-03 | 240 / 1.90 | Other conditions satisfied | Outstanding: GPA |
| GD-04 | 240 / 2.80 | Required internship incomplete | Outstanding: internship |
| GD-05 | 240 / 3.10 | Compulsory course missing | Outstanding: course |
| GD-06 | 240 / 2.70 | Equivalency unresolved | Unresolved |
| GD-07 | Unknown / unknown | Incomplete records | Unresolved |

Synthetic cases assume verified applicable 240 ECTS and 2.00 GPA requirements. They are test scenarios, not official student decisions.

| ID | Rule | Source | Status |
| --- | --- | --- | --- |
| AR-01 | Numeric grade mapping | [18] Art. 29 | Source-supported |
| AR-02 | ECTS-weighted GPA | [18] Art. 30 | Source-supported |
| AR-03 | Latest received repeat grade | [18] Art. 30 | General rule source-supported |
| AR-04 | Minimum graduation GPA 2.00 | [18] Art. 33 | Source-supported |
| AR-05 | Software Engineering credit requirement | [19], [20] | Source-supported; program pending |
| AR-06 | Academic obligations | [18] Art. 33 | General rule source-supported |
| AR-07 | Conditional passing grades | [18] Art. 29 | Partially verified |
| AR-08 | Special grade inclusion/exclusion | [18] Arts. 29–30 | Partially verified |
| AR-09 | Official rounding | University guidance | Pending |
| AR-10 | Historical semester GPA after repetition | University guidance | Pending |
| AR-11 | Exact cohort and curriculum | [19]–[22] | Pending |
| AR-12 | Elective group requirements | Applicable curriculum | Pending |
| AR-13 | Internship duration/completion | Program rules | Pending |
| AR-14 | Capstone completion | Applicable curriculum | Pending |
| AR-15 | Course equivalency/substitution | Applicable directives | Pending |
| AR-16 | Latest amendments/applicability | [18], [23], [24] | Final review pending |

Approval procedure: identify official source, publication/effective date and applicable program; capture relevant article; translate rule into deterministic behavior; create independent expected test values; obtain BA and architect review; resolve ambiguity through official guidance; publish verified reference and archive superseded versions. Unverified rules must remain configurable and must not be presented as confirmed institutional policy.

## 39. Fact-Finding Evidence and Validation Register

| Evidence | Information | Reference | Requirement impact |
| --- | --- | --- | --- |
| FF-06 | Grade coefficients / classifications | [18] Art. 29 | FR-03, FR-07, FR-08 |
| FF-07 | GPA weighting / repeats | [18] Art. 30 | FR-07, FR-08 |
| FF-08 | Graduation rules | [18] Art. 33 | FR-09 |
| FF-09 | Program 0911001 qualification | [19] | FR-09 |
| FF-10 | Program 0911002 qualification | [20] | FR-09 |
| FF-11 | Program curricula | [21], [22] | FR-02, FR-03, FR-09 |
| FF-12 | Personal data law | [25] | FR-01, NFR-01, NFR-02 |
| FF-13 | Obligation to inform | [26] | NFR-02 |
| FF-14 | Erasure / destruction / anonymization | [27] | NFR-02, NFR-14 |

Prior draft records these sources as reviewed or identified on November 28, 2026. This consolidation does not repeat the online review. Human verification and archival copies are pending for all FF items, including FF-01–FF-05 in Section 8. Retain source URLs, applicable article/page, date of review, evidence copy, reviewer and relevance. “Reviewed” is not equivalent to “archived” or “validated.”

| ID | Finding | Evidence | Confidence |
| --- | --- | --- | --- |
| FIND-01 | Institution-specific grade coefficients needed | FF-06 | Source-supported |
| FIND-02 | ECTS weighting and repeat rules needed | FF-07 | Source-supported |
| FIND-03 | Graduation requires more than credits | FF-08–FF-10 | Source-supported |
| FIND-04 | Program and cohort matter | FF-09–FF-11 | Source-supported |
| FIND-05 | Reference information needs version tracking | FF-06–FF-11 | Derived requirement |
| FIND-06 | Personal academic data requires protection | FF-12–FF-14 | Legal-source consideration |
| FIND-07 | Significant student planning difficulties | Stakeholder research | Unvalidated hypothesis |
| FIND-08 | Students would adopt application | Stakeholder research | Unvalidated hypothesis |
| FIND-09 | Planning time reduced | Prototype evaluation | Expected benefit |
| FIND-10 | Staff inquiries reduced | Staff research | Expected benefit |

### 39.1 Evidence collection plan

| Activity | Proposed target | Status |
| --- | --- | --- |
| Student survey | 20–30 voluntary participants | Not conducted |
| Student interview | 3–5 participants | Not conducted |
| Advisor or staff interview | 1–2 where available | Not conducted |
| Prototype usability evaluation | 5–8 participants | Pending prototype |

These are recommendations, not instructor-imposed sample sizes. Store evidence in Business Analysis/Fact-Finding and Evidence, organized into official regulations, curricula, academic rules, surveys, interviews and evidence register. Use evidence IDs in filenames, e.g., FF-06_Grade_Coefficients.pdf. These files are not claimed to have been archived. If field research cannot be completed, disclose the limitation honestly; document review is a fact-finding technique permitted by the announcement.

## 40. Privacy, KVKK Requirements and Baseline Approval

Türkiye Personal Data Protection Law No. 6698 [25] is relevant when identifiable student data is processed. Review Article 4 (principles), 5 (processing conditions), 7 (erasure), 9 (international transfers), 10 (information), 11 (rights) and 12 (security), with current applicable law and institutional guidance. No legal compliance or institutional authorization is claimed. Use synthetic demonstration records by default.

### 40.1 Data classification

| Data | Need and treatment |
| --- | --- |
| Login information / password hash | Required; restricted and protected |
| Program, cohort, courses, grades, timetable | Required as applicable; owner-based access, confidential |
| Study preferences | Conditional; minimize |
| AI questions | Potential personal data; transient processing |
| Public regulations and curricula | Required; verify version and check for identifiable content |
| National IDs, health/financial data, private transcripts | Unnecessary; do not request or require |

| ID | Privacy requirement / acceptance criterion | NFR | Verification |
| --- | --- | --- | --- |
| PR-01 | Data minimization: Collect only necessary information | NFR-02 | Data inventory review |
| PR-02 | Purpose limitation: Use academic records only for defined purposes | NFR-02 | Purpose/data-flow review |
| PR-03 | Record ownership: Reject cross-student access | NFR-01, 02 | TC-17 |
| PR-04 | Administrator restrictions: No unrestricted private academic access | NFR-01, 02 | TC-17, 30 |
| PR-05 | Secure authentication: Protect credentials and sessions | NFR-01 | TC-01, 21, 32 |
| PR-06 | Privacy information notice: Provide applicable information before or at collection | NFR-02 | Notice inspection |
| PR-07 | Lawful processing: Identify valid processing condition before real-data use | NFR-02 | Legal review |
| PR-08 | External AI minimization: No unnecessary identifiers or records sent externally | NFR-02 | TC-33 |
| PR-09 | International transfer assessment: Review legal transfer conditions before transfer | NFR-02 | Provider assessment |
| PR-10 | Retention: Approved purpose-based limited retention | NFR-02, 14 | Retention review |
| PR-11 | Data subject requests: Document applicable access/correction/deletion procedure | NFR-02 | TC-34 |
| PR-12 | Security monitoring: Logs exclude secrets and unnecessary data | NFR-01, 02 | TC-32 |
| PR-13 | Demo data protection: Use synthetic data when real data unnecessary | NFR-02 | Dataset inspection |
| PR-14 | Confidential transmission: Protect private data in transit | NFR-01, 02 | Deployment review |
| PR-15 | Backup protection: Restrict backup access and retention | NFR-02, 14 | TC-20 |
| PR-16 | Incident handling: Document response procedure | NFR-01, 02 | Incident procedure review |
| PR-17 | AI conversation retention: Disable persistent history by default | NFR-02 | Storage/log inspection |
| PR-18 | Advisory limitation: No autonomous official decisions | NFR-03, 08 | TC-09, 11, 12 |

PR-01–PR-18 supplement the existing NFRs. PR-03 covers UC-01/02/03/04/06/09; PR-04 covers UC-07; PR-05 and PR-06 cover UC-08; PR-08 and PR-09 cover UC-05/06; PR-12 covers UC-07/08; PR-17 covers UC-05; PR-18 covers UC-03/04/05/06. Other privacy principles apply to all relevant use cases or supporting procedures. Self-service privacy functions, if added, require scope and FPA reassessment.

### 40.2 Processing and retention inventory

| Activity | Minimum data / purpose | Proposed retention approach |
| --- | --- | --- |
| Authentication | Login and protected credential; access | While account needed |
| Academic records and GPA | Courses, grades, credits; organization/calculation | While required for planning |
| Timetable | Course and time slots; scheduling | While required for planning |
| Graduation | Curriculum/completion info; advisory assessment | While required for planning |
| AI assistance | Question + public relevant excerpts | Transient by default |
| Study planning | Availability and priorities | While saved plan needed |
| Security monitoring | Minimal events | Proposed maximum 30 days |
| Backups | Protected application records | Proposed rolling 7 days |
| Synthetic demo accounts | Demonstration only | Until evaluation completed and no longer needed |
| Public reference data | Source versions | While relevant; archive justified versions |

Retention periods are assumptions, not legal requirements. Establish controller, processor, lawful conditions, recipients, transfer mechanism, approved periods and deletion procedures before processing real data. Do not store full AI conversation history by default. Provider-side retention and training settings require review.

### 40.3 External AI privacy rules

Use backend-mediated AI calls with protected server credentials. Minimize input, strip unnecessary identifiers, use approved public excerpts for regulation questions, keep GPA/graduation computations deterministic and local, and validate generated plans and answers. Warn users not to enter sensitive details. Evaluate provider data processing, storage, training and transfer conditions. Never grant unrestricted DB access. Do not transmit real personal data without an appropriate lawful basis and transfer arrangement; use synthetic data and public sources for demonstration.

### 40.4 Draft privacy notice

The AI Smart University Assistant is an academic prototype and is not an official Istinye University information system. It may process account information, academic planning records, course information, timetables and preferences for approved functions. Calculations and AI recommendations are advisory. Where an external AI service is used, only necessary information should be transferred subject to applicable requirements. Do not provide unnecessary sensitive or confidential information. Before use with real users, identify the controller, contact details, processing purposes and legal grounds, collection methods, recipients and data subject rights. This is a preliminary notice, not a complete Article 10 notice.

### 40.5 Incident procedure

Identify and record suspected incident; restrict affected access; preserve necessary evidence; assess affected data and consequences; notify responsible project/institutional contact; determine applicable legal notification obligations; correct the issue; verify fixes; document lessons learned. The actual controller must fulfill applicable legal obligations.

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
