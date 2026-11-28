# Business Rules and Academic Logic

**AI Smart University Assistant | Business Analysis V1.1 | Draft pending review**

Derived from the consolidated [SRS](SRS.md), Sections 12, 13 and 38. The SRS is the canonical baseline; original section and requirement IDs are retained. Update derived files together with the SRS after approved changes. Numbered references refer to the [reference list](references.md).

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
