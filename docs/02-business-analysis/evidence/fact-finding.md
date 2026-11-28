# Fact-Finding and Evidence Register

**AI Smart University Assistant | Business Analysis V1.1 | Draft pending review**

Derived from the consolidated [SRS](../SRS.md), Sections 8, 9 and 39. The SRS is the canonical baseline; original section and requirement IDs are retained. Update derived files together with the SRS after approved changes. Numbered references refer to the [reference list](../references.md).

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
![Figure 1. Fishbone (Ishikawa) diagram — preliminary root-cause hypotheses.](../diagrams/fishbone.png)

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
