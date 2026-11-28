# Privacy and KVKK

**AI Smart University Assistant | Business Analysis V1.1 | Draft pending review**

Derived from the consolidated [SRS](SRS.md), Section 40 through 40.5. The SRS is the canonical baseline; original section and requirement IDs are retained. Update derived files together with the SRS after approved changes. Numbered references refer to the [reference list](references.md).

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
