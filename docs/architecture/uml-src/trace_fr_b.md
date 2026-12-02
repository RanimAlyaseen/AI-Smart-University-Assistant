| ID | API operations (/api/v1) | UML diagrams | Patterns | Test cases | Evidence status |
|---|---|---|---|---|---|
| FR-01 | POST /auth/login; POST /auth/logout; GET /auth/session | CD-01, SD-01, SM-03, CMP-01 | Repository (UserRepository, SessionRepository) | TC-01, TC-21, ATC-SEC-01 to 03, SEC-01 | Contract checked (SEC-01); application tests not written |
| FR-02 | GET, POST /me/course-records; GET, PATCH, DELETE /me/course-records/{id} | CD-00, CD-02, SD-02 | Repository (CourseRecordRepository) | TC-02, TC-17, ATC-CON-01, ATC-CON-02, smoke 8 | Schema tests executed; application tests not written |
| FR-03 | POST /me/course-records/{id}/attempts; PATCH, DELETE /me/attempts/{id} | CD-00, CD-02, SD-02 | Repository | TC-03, TC-36, smoke 6, 10 | Schema tests executed |
| FR-04 | GET /me/timetable | CD-04, CMP-01 | Repository | TC-04 | Not yet implemented |
| FR-05 | POST /me/timetable/slots; PATCH, DELETE /me/timetable/slots/{id} | CD-04, SD-04, CMP-01 | Repository | TC-05, TC-22, ATC-CON-04, ORCH-01, smoke 9 | Contract checked (ORCH-01); schema tests executed |
| FR-06 | SlotWriteResult.conflicts in slot POST and PATCH; GET /me/timetable | CD-04, SD-04 | none | TC-06, TC-22 | Algorithm specified; not implemented |
| FR-07 | GET /me/gpa | CD-02, SD-02 | Strategy (RepeatPolicy, RoundingPolicy) | TC-07, TC-23, G-01 to G-09, G-02b, G-02c, SEM-01, SEM-02 | Reference code tests pass; grade facts await Faisal |
| FR-08 | GET /me/gpa (status unavailable, partial_estimate) | CD-02, SD-02 | Strategy | TC-08, TC-24, smoke 1, 2 | Reference code and schema tests pass |
| FR-09 | GET /me/graduation-assessment; GET, POST /me/completion-records; PATCH /me/profile | CD-00, CD-02, SD-03 | Strategy (policies), Repository | TC-09, TC-25, TC-26, TC-27, SEM-11 to 13, PA-12 tests, PA-17/PA-18 tests | Reference code tests pass (65); curriculum synthetic |
| FR-10 | POST /assistant/questions | CD-05, SD-06 | Adapter | TC-10 | Not yet implemented |
| FR-11 | POST /assistant/questions (status answered) | CD-05, SD-06, DEP-01 | Adapter (LLMProvider) | TC-11, SEM-03 to 06, MEAS-05 to 07 | Contract checked; real-model quality NOT EXECUTED |
| FR-12 | POST /assistant/questions (insufficient_evidence, conflicting_evidence, degraded_cited_passages) | CD-05, SD-06 | Adapter | TC-12, TC-18, TC-28, SEM-07 to 10 (incl. clarification_needed) | Contract checked; application not written |
| FR-13 | POST /me/study-plans; POST /me/study-plans/{id}/generate | CD-04, SD-05, SM-02 | Repository | TC-13, P-01 to P-16 | Reference code tests pass (P-11 to P-16 new) |
| FR-14 | PATCH, DELETE /me/study-plans/{id}; POST, PATCH, DELETE .../sessions; POST .../save; POST .../revise | CD-04, SD-05, SM-02 | Repository | TC-14, TC-29, ATC-CON-03, CT-02, CT-03, smoke 12 to 14 | Schema tests executed |
| FR-15 | /admin/reference-versions (list, create, import, get, patch, delete, content, validate, verify, return-to-draft, publish, archive); /admin/academic-periods | CD-03, SD-07, SM-01 | Repository | TC-15, TC-30, CT-05, smoke 3 to 5 | Schema tests executed |
| FR-16 | GET /me/dashboard | SD-08, CMP-01 | none | TC-16, TC-31 | Not yet implemented |
