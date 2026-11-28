# Role-Permission Matrix

**AI Smart University Assistant | Business Analysis V1.1 | Draft pending review**

Derived from the consolidated [SRS](SRS.md), Section 31. The SRS is the canonical baseline; original section and requirement IDs are retained. Update derived files together with the SRS after approved changes. Numbered references refer to the [reference list](references.md).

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
