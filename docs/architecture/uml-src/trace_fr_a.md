| ID | Requirement (BA V1.1) | Modules | Domain services and classes | Database entities |
|---|---|---|---|---|
| FR-01 | Secure sign in and sign out | M1, M12 | AuthService, OriginGuard, CsrfGuard, PasswordHasher, LoginRateLimiter, AdminCli | user_account, auth_session, security_event |
| FR-02 | Add, edit and remove own course records | M3 (uses M5) | RecordsService, CourseRecordRepository | course_record, academic_period |
| FR-03 | Record grades and credits | M3, M5 | RecordsService, GradeFacts (via M5 grading scheme) | course_attempt, grade_definition |
| FR-04 | Display weekly timetable | M4 | TimetablePublic.list_slots | timetable_slot |
| FR-05 | Manage class time slots | W1, M4 | TimetableChangeWorkflow, TimetablePublic.save_slot, StudentWriteLock | timetable_slot |
| FR-06 | Detect timetable conflicts | M4 | ConflictDetector.find_conflicts (L3, pure) | timetable_slot |
| FR-07 | Calculate semester and cumulative GPA | M6 (uses M2, M3, M5) | CalculationService, GpaEngine, RepeatPolicy, RoundingPolicy, PolicyFactory | course_attempt, grade_definition, grading_policy |
| FR-08 | Handle missing and special grades | M6, M3 | GpaEngine, GradeFacts, GpaResult, PartialEstimate | course_attempt, grade_definition |
| FR-09 | Track graduation requirements | M6 (uses M2, M3, M5) | GraduationEngine, AllocationUnit, GraduationAssessment | curriculum, curriculum_course, elective_group, elective_group_course, curriculum_requirement, course_equivalency, completion_record, student_profile |
| FR-10 | Submit natural-language university questions | M9 | AssistantService, PersonalDataScreen | none (nothing stored, PR-17) |
| FR-11 | Provide regulation-grounded AI answers with sources | M9, M7, M8 | RetrievalService, LLMProvider, OllamaAdapter, ClaimValidator, AnswerBuilder | regulation_document, regulation_section |
| FR-12 | Disclose insufficient evidence | M9, M8 | AssistantService, ClaimValidator, FakeProvider, DisabledProvider | regulation_section |
| FR-13 | Generate personalized study plans | M10 (uses M3, M4, M5) | PlannerService, Planner (L3), PlanParameters, Priority | study_plan, study_session |
| FR-14 | Review, revise and save study plans | M10 | PlannerService, StudentWriteLock | study_plan, study_session |
| FR-15 | Manage academic reference information | M5, M12 | ReferenceService, ContentValidator, ReferenceRepository, ReferencePublic | reference_version and the 10 content tables, academic_period |
| FR-16 | Display student dashboard | M11 (uses M3, M4, M6, M10) | DashboardService (composition only) | none (reads through public interfaces) |
