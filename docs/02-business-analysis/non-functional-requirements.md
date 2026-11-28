# Non-Functional Requirements

**AI Smart University Assistant | Business Analysis V1.1 | Draft pending review**

Derived from the consolidated [SRS](SRS.md), Section 11. The SRS is the canonical baseline; original section and requirement IDs are retained. Update derived files together with the SRS after approved changes. Numbered references refer to the [reference list](references.md).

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
