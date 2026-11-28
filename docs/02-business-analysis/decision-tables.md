# Decision Tables and Rule Reduction

**AI Smart University Assistant | Business Analysis V1.1 | Draft pending review**

Derived from the consolidated [SRS](SRS.md), Section 19. The SRS is the canonical baseline; original section and requirement IDs are retained. Update derived files together with the SRS after approved changes. Numbered references refer to the [reference list](references.md).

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
