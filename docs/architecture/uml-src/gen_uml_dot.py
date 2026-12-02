"""Writes the Graphviz sources (*.dot) for the UML class, state machine, component and deployment diagrams of
SAD V0.2. The model below is the editable source; the .dot files are generated but may also be edited directly.
Run:  python gen_uml_dot.py && python build_uml.py"""
import os
from html import escape as h
HERE = os.path.dirname(os.path.abspath(__file__))
F = 'fontname="DejaVu Sans"'
FILL = {"entity": "#E5F2E7", "service": "#FFF4E0", "boundary": "#E8EEF7", "interface": "#FFFFFF", "value": "#F0F4F8",
        "repo": "#E6F3F5", "engine": "#E5F2E7", "external": "#FDEBEA", "enum": "#FAFAFA", "strategy": "#F3E8FD"}

def cls(name, attrs=(), ops=(), stereo=None, kind="entity", italic=False):
    st = f'<font point-size="8" color="#486581">&#171;{h(stereo)}&#187;</font><br/>' if stereo else ""
    nm = f"<i>{h(name)}</i>" if italic else h(name)
    a = "".join(f'{h(x)}<br align="left"/>' for x in attrs) or " "
    o = "".join(f'{h(x)}<br align="left"/>' for x in ops) or " "
    lab = (f'<<table border="1" cellborder="1" cellspacing="0" cellpadding="4" color="#334E68" bgcolor="{FILL[kind]}">'
           f'<tr><td>{st}<b>{nm}</b></td></tr>'
           f'<tr><td align="left" balign="left">{a}</td></tr>'
           f'<tr><td align="left" balign="left">{o}</td></tr></table>>')
    return f'"{name}" [shape=plain, label={lab}];'

def assoc(a, b, ma="", mb="", label="", kind="assoc"):
    style = {"assoc": 'arrowhead=none',
             "nav": 'arrowhead=vee',
             "comp": 'dir=back, arrowtail=diamond',
             "aggr": 'dir=back, arrowtail=odiamond',
             "dep": 'style=dashed, arrowhead=vee',
             "real": 'style=dashed, arrowhead=onormal',
             "gen": 'arrowhead=onormal'}[kind]
    parts = [style]
    if ma: parts.append(f'taillabel="{ma}"')
    if mb: parts.append(f'headlabel="{mb}"')
    if label: parts.append(f'label="{label}"')
    return f'"{a}" -> "{b}" [{", ".join(parts)}];'

def graph(name, title, body, rankdir="TB", extra=""):
    src = [f'digraph "{name}" {{', f'graph [{F}, fontsize=15, labelloc=t, label="{title}", rankdir={rankdir}, nodesep=0.45, ranksep=0.6, {extra}];',
           f'node [{F}, fontsize=9.5, color="#334E68"];', f'edge [{F}, fontsize=8.5, color="#486581", labeldistance=1.6, labelfontsize=8.5];'] + body + ["}"]
    open(os.path.join(HERE, name + ".dot"), "w", encoding="utf-8").write("\n".join(src))

def note(nid, text):
    return f'"{nid}" [shape=note, style=filled, fillcolor="#FFF8DC", fontsize=8.5, label="{text}"];'

# ============ CD-00 overall domain class diagram ============
B = [cls("UserAccount", ["id: UUID", "email: str", "role: Role", "status: AccountStatus", "is_synthetic: bool"], ["isLocked(now): bool"]),
     cls("AuthSession", ["id: UUID", "idle_expires_at", "absolute_expires_at", "revoked_at [0..1]"], ["isActive(now): bool"]),
     cls("StudentProfile", ["display_name: str", "weekly_study_hours_target: int"], ["pinnedCurriculum(): UUID"]),
     cls("AcademicPeriod", ["academic_year: str", "term: Term", "start_date [0..1]", "end_date [0..1]"], ["hasDates(): bool"]),
     cls("CourseRecord", ["course_code: str", "course_title: str", "row_version: int"], []),
     cls("CourseAttempt", ["attempt_no: int", "ects: Decimal", "grade_state: GradeState", "letter_grade [0..1]"], ["isPending(): bool"]),
     cls("CompletionRecord", ["requirement_code: str", "requirement_type", "status"], ["appliesTo(version): bool"]),
     cls("TimetableSlot", ["day_of_week: 1..7", "start_time", "end_time", "location"], ["overlaps(other): bool"]),
     cls("StudyPlan", ["title", "start_date", "end_date", "status: draft | saved", "parameters: PlanParameters"], ["revalidate(slots): Revalidation"]),
     cls("StudySession", ["session_date", "start_time", "end_time", "origin: generated | manual"], []),
     cls("ReferenceVersion", ["kind", "reference_key", "version_label", "status: LifecycleState", "is_synthetic", "verified_by_name", "source_citation"], ["verify()", "publish()", "archive()", "returnToDraft()"], stereo="aggregate root"),
     cls("GradingScheme", ["repeat_policy (+status)", "semester_repeat_policy (+status)", "rounding_mode (+status)"], []),
     cls("GradeDefinition", ["letter_code", "coefficient [0..1] (+status)", "gpa_inclusion (+status)", "completion_classification (+status)", "earned_credit (+status)"], []),
     cls("Curriculum", ["program_code", "cohort_label", "required_total_ects (+status)", "min_graduation_gpa (+status)"], []),
     cls("CurriculumCourse", ["course_code", "ects", "course_type"], []),
     cls("ElectiveGroup", ["group_code", "required_course_count [0..1]", "required_ects [0..1]"], []),
     cls("CurriculumRequirement", ["requirement_code", "requirement_type", "interpretation_status"], []),
     cls("CourseEquivalency", ["from_course_code", "to_course_code", "interpretation_status"], []),
     cls("RegulationDocument", ["title", "language", "is_controlling_text"], []),
     cls("RegulationSection", ["section_key", "article_no", "heading", "body", "search_vector"], []),
     cls("SecurityEvent", ["occurred_at", "event_type", "outcome", "detail_code"], []),
     assoc("UserAccount", "AuthSession", "1", "0..*", kind="comp"),
     assoc("UserAccount", "StudentProfile", "1", "0..1", kind="comp", label="students only"),
     assoc("StudentProfile", "ReferenceVersion", "0..*", "0..1", label="pins curriculum", kind="nav"),
     assoc("UserAccount", "CourseRecord", "1", "0..*", kind="comp"),
     assoc("CourseRecord", "CourseAttempt", "1", "0..*", kind="comp", label="all attempts kept (BR-07)"),
     assoc("CourseAttempt", "AcademicPeriod", "0..*", "1", kind="nav"),
     assoc("CourseRecord", "TimetableSlot", "1", "0..*", kind="comp"),
     assoc("TimetableSlot", "AcademicPeriod", "0..*", "1", kind="nav"),
     assoc("UserAccount", "CompletionRecord", "1", "0..*", kind="comp"),
     assoc("CompletionRecord", "ReferenceVersion", "0..*", "1", label="declared for curriculum version", kind="nav"),
     assoc("UserAccount", "StudyPlan", "1", "0..*", kind="comp"),
     assoc("StudyPlan", "StudySession", "1", "0..*", kind="comp"),
     assoc("StudySession", "CourseRecord", "0..*", "0..1", kind="nav"),
     assoc("StudyPlan", "AcademicPeriod", "0..*", "1", kind="nav"),
     assoc("ReferenceVersion", "GradingScheme", "1", "0..1", kind="comp", label="kind = grading_scheme"),
     assoc("GradingScheme", "GradeDefinition", "1", "1..*", kind="comp"),
     assoc("ReferenceVersion", "Curriculum", "1", "0..1", kind="comp", label="kind = curriculum"),
     assoc("Curriculum", "CurriculumCourse", "1", "1..*", kind="comp"),
     assoc("Curriculum", "ElectiveGroup", "1", "0..*", kind="comp"),
     assoc("Curriculum", "CurriculumRequirement", "1", "1..*", kind="comp"),
     assoc("Curriculum", "CourseEquivalency", "1", "0..*", kind="comp"),
     assoc("ElectiveGroup", "CurriculumCourse", "0..*", "1..*", label="member courses (groups may overlap)"),
     assoc("CurriculumRequirement", "ElectiveGroup", "0..*", "0..1", kind="nav"),
     assoc("ReferenceVersion", "RegulationDocument", "1", "0..1", kind="comp", label="kind = regulation"),
     assoc("RegulationDocument", "RegulationSection", "1", "1..*", kind="comp"),
     assoc("ReferenceVersion", "ReferenceVersion", "0..1", "0..1", label="supersedes", kind="nav"),
     assoc("SecurityEvent", "UserAccount", "0..*", "0..1", label="actor", kind="nav"),
     note("n0", "Domain model (designed). Persisted as schema.sql V0.2 (22 tables).\\nDerived results (GPA, graduation, plan revalidation) are NOT stored (ADR-010).\\n(+status) = verified | provisional | unresolved per fact (PA-03)."),
     ]
graph("CD-00-domain-overview", "CD-00 Domain class diagram (overview): entities, associations and cardinalities", B, extra="splines=true")

# ============ CD-01 identity and security ============
B = [cls("AuthRouter", [], ["login(LoginRequest): SessionInfo", "logout(): 204", "session(): SessionInfo"], stereo="boundary", kind="boundary"),
     cls("OriginGuard", ["app_origin: str"], ["check(request)  ->  403 ORIGIN_REJECTED"], kind="service"),
     cls("CsrfGuard", [], ["check(request, session)  ->  403 CSRF_FAILED"], kind="service"),
     cls("AuthService", ["idle_timeout = 30 min", "absolute_timeout = 8 h", "lock_after = 5 failures", "lock_for = 15 min"],
         ["authenticate(email, password, ip): Principal", "current_principal(cookie): Principal", "require_role(*roles)", "revoke_session(id)", "revoke_all_sessions(user_id)"], kind="service"),
     cls("PasswordHasher", [], ["hash(pw): str", "verify(hash, pw): bool", "dummy_verify(pw)"], stereo="interface", kind="interface", italic=True),
     cls("Argon2idHasher", [], [], kind="service"),
     cls("LoginRateLimiter", ["20 attempts / 15 min / IP"], ["allow(ip): bool"], kind="service"),
     cls("UserRepository", [], ["find_by_email(email)", "register_failure(user)", "reset_failures(user)"], stereo="repository", kind="repo"),
     cls("SessionRepository", [], ["create(token_hash, csrf_hash, ...)", "find(token_hash)", "touch(session)", "revoke(id)", "revoke_all(user_id)"], stereo="repository", kind="repo"),
     cls("Principal", ["user_id: UUID", "role: student | admin", "session_id: UUID"], [], stereo="value object", kind="value"),
     cls("UserAccount", ["email", "password_hash", "role", "status", "failed_login_count", "locked_until"], []),
     cls("AuthSession", ["token_hash: sha256", "csrf_token_hash: sha256", "idle_expires_at", "absolute_expires_at", "revoked_at"], ["isActive(now): bool"]),
     cls("AdminCli", [], ["create-user", "reset-password  (revokes sessions)", "disable-user  (revokes sessions)"], stereo="boundary", kind="boundary"),
     cls("AuditService", [], ["record(event_type, outcome, actor, target, detail_code)"], stereo="M12 public", kind="service"),
     cls("SecurityEvent", ["event_type", "outcome", "detail_code (no secrets)"], []),
     assoc("AuthRouter", "OriginGuard", kind="dep", label="login"),
     assoc("AuthRouter", "CsrfGuard", kind="dep", label="logout, all unsafe"),
     assoc("AuthRouter", "AuthService", kind="dep"),
     assoc("AdminCli", "AuthService", kind="dep"),
     assoc("AuthService", "PasswordHasher", kind="dep"),
     assoc("Argon2idHasher", "PasswordHasher", kind="real"),
     assoc("AuthService", "LoginRateLimiter", kind="dep"),
     assoc("AuthService", "UserRepository", kind="dep"),
     assoc("AuthService", "SessionRepository", kind="dep"),
     assoc("AuthService", "AuditService", kind="dep"),
     assoc("AuthService", "Principal", kind="dep", label="creates"),
     assoc("UserRepository", "UserAccount", kind="dep", label="persists"),
     assoc("SessionRepository", "AuthSession", kind="dep", label="persists"),
     assoc("UserAccount", "AuthSession", "1", "0..*", kind="comp"),
     assoc("AuditService", "SecurityEvent", kind="dep", label="writes"),
     note("n1", "M1 Identity and Access + M12 Security Events.\\nNo password-change endpoint (PA-07, ADR-013).\\nAll login failures return the same 401 (PA-08).")]
graph("CD-01-identity-and-security", "CD-01 Identity, session and audit classes (M1, M12)", B)

# ============ CD-02 records, GPA and graduation (Strategy) ============
B = [cls("RecordsService", [], ["add_attempt(student, record_id, expected_version, data)", "update_attempt(...)", "list_attempts(student)", "list_completions(student, curriculum_version)"], stereo="M3 service", kind="service"),
     cls("CourseRecordRepository", [], ["get_owned(student, id)", "compare_and_update(student, id, expected)", "list(student)"], stereo="repository", kind="repo"),
     cls("CalculationService", [], ["compute_gpa(student, scope, period): GpaResult", "assess_graduation(student): GraduationAssessment"], stereo="M6 service", kind="service"),
     cls("GpaEngine", [], ["compute_gpa(attempts, scheme, policy, scope, period_order): GpaResult", "meets_minimum(gpa, minimum, policy): Tri"], stereo="L3 domain, pure", kind="engine"),
     cls("RepeatPolicy", [], ["select(attempts_of_course): attempts", "status: FactStatus"], stereo="interface", kind="interface", italic=True),
     cls("LatestAttemptPolicy", [], ["select(...)"], stereo="strategy", kind="strategy"),
     cls("HighestGradePolicy", [], ["select(...)"], stereo="strategy", kind="strategy"),
     cls("AllAttemptsPolicy", [], ["select(...)"], stereo="strategy", kind="strategy"),
     cls("RoundingPolicy", ["mode: half_up | as_received", "decimals: int", "status"], ["display(value): str"], stereo="strategy", kind="strategy"),
     cls("PolicyFactory", [], ["from_scheme(GradingSchemeDTO): (RepeatPolicy, RoundingPolicy)"], kind="service"),
     cls("GradeFacts", ["coefficient [0..1] / status", "gpa_inclusion / status", "completion_classification / status", "earned_credit / status"], ["usableForCompleteGpa(): bool"], stereo="value object", kind="value"),
     cls("GpaResult", ["status: available | unavailable", "gpa: Decimal [0..1]", "unavailable_reasons[]", "excluded_attempts[]"], [], stereo="value object", kind="value"),
     cls("PartialEstimate", ["value: Decimal", "provisional_facts_used[]", "excluded_attempts[]"], [], stereo="value object", kind="value"),
     cls("GraduationEngine", ["node_budget = 200000 per component"], ["assess(curriculum, outcomes, completions, gpa_check): Assessment", "_units(...): excludes credit = not_eligible", "_components(units, reqs)", "_allocate_witness(units, reqs): {code: (status, reason, codes)}"], stereo="L3 domain, pure", kind="engine"),
     cls("AllocationUnit", ["canonical_code", "ects", "certain: bool", "source_code"], [], stereo="value object", kind="value"),
     cls("RequirementResult", ["requirement_code", "status: satisfied | outstanding | unresolved", "reason [0..1]", "allocated_course_codes[] (witness, each course once)"], [], stereo="value object", kind="value"),
     cls("GraduationAssessment", ["status: estimated_satisfied | outstanding | unresolved | unavailable", "requirements[]", "credit_progress", "ignored_completion_records[]"], [], stereo="value object", kind="value"),
     assoc("RecordsService", "CourseRecordRepository", kind="dep"),
     assoc("CalculationService", "GpaEngine", kind="dep"),
     assoc("CalculationService", "GraduationEngine", kind="dep"),
     assoc("CalculationService", "PolicyFactory", kind="dep"),
     assoc("CalculationService", "RecordsService", kind="dep", label="records.public"),
     assoc("GpaEngine", "RepeatPolicy", "", "1", kind="nav", label="uses"),
     assoc("GpaEngine", "RoundingPolicy", "", "1", kind="nav", label="uses"),
     assoc("GpaEngine", "GradeFacts", kind="dep"),
     assoc("LatestAttemptPolicy", "RepeatPolicy", kind="real"),
     assoc("HighestGradePolicy", "RepeatPolicy", kind="real"),
     assoc("AllAttemptsPolicy", "RepeatPolicy", kind="real"),
     assoc("PolicyFactory", "RepeatPolicy", kind="dep", label="creates"),
     assoc("GpaEngine", "GpaResult", kind="dep", label="returns"),
     assoc("GpaResult", "PartialEstimate", "1", "0..1", kind="comp"),
     assoc("GraduationEngine", "AllocationUnit", kind="dep"),
     assoc("GraduationEngine", "GraduationAssessment", kind="dep", label="returns"),
     assoc("GraduationAssessment", "RequirementResult", "1", "1..*", kind="comp"),
     note("n2", "Strategy pattern (ADR-018): repeat and rounding policies are selected from\\npublished reference data, not code. Which concrete policy is official is\\nPENDING Faisal's verification (AR-03, AR-09).")]
graph("CD-02-records-gpa-graduation", "CD-02 Records, GPA and graduation classes with the Strategy pattern (M3, M6)", B, rankdir="LR")

# ============ CD-03 reference management (Repository) ============
B = [cls("AdminReferenceRouter", [], ["create / import / copy", "get / put content", "validate", "verify", "return-to-draft", "publish", "archive"], stereo="boundary (admin only)", kind="boundary"),
     cls("ReferenceService", [], ["import_draft(doc): ReferenceVersion", "update_content(id, expected, doc)", "verify(id, expected, evidence)", "publish(id, expected)", "archive(id, expected)", "return_to_draft(id, expected)"], stereo="M5 service", kind="service"),
     cls("ReferencePublic", [], ["get_published(kind, key)", "get_grading_scheme(): GradingSchemeDTO", "get_curriculum(version_id): CurriculumDTO", "get_period(id): PeriodDTO", "list_applicable_regulation_versions(as_of, language)"], stereo="M5 public facade (minimum shared contract)", kind="interface"),
     cls("ContentValidator", [], ["validate(kind, content): ValidationReport"], kind="service"),
     cls("ReferenceRepository", [], ["get(id)", "compare_and_set_status(id, from, to, expected)", "archive_published(kind, key)", "replace_content(id, doc)"], stereo="repository", kind="repo"),
     cls("ReferenceVersion", ["status", "row_version", "verified_by_name", "verification_evidence", "source_citation", "is_synthetic"], ["allowed_actions(): set"], stereo="aggregate root"),
     cls("ReferenceContent", ["grading | curriculum | regulation document"], [], stereo="import = edit = export format", kind="value"),
     cls("SeedCommand", ["profile: dev | demo"], ["run()  (dev: 'DEV SEED - NOT HUMAN VERIFIED')"], stereo="CLI", kind="boundary"),
     assoc("AdminReferenceRouter", "ReferenceService", kind="dep"),
     assoc("ReferenceService", "ContentValidator", kind="dep"),
     assoc("ReferenceService", "ReferenceRepository", kind="dep"),
     assoc("ReferencePublic", "ReferenceRepository", kind="dep"),
     assoc("ReferenceRepository", "ReferenceVersion", kind="dep", label="persists"),
     assoc("ReferenceVersion", "ReferenceContent", "1", "1", kind="comp"),
     assoc("SeedCommand", "ReferenceService", kind="dep"),
     assoc("ReferenceService", "ReferenceVersion", kind="dep", label="drives lifecycle (SM-01)"),
     note("n3", "Repository pattern: every query is scoped (student-owned data by student_id;\\nreference data by status = published for non-admin callers).\\nPublished content is immutable (database trigger).")]
graph("CD-03-reference-management", "CD-03 Academic reference management classes (M5)", B)

# ============ CD-04 timetable, planner and workflow ============
B = [cls("TimetableChangeWorkflow", [], ["create_slot(student, data): SlotWriteResult", "update_slot(student, id, expected, data): SlotWriteResult", "delete_slot(student, id, expected)"], stereo="W1 application workflow (PA-13)", kind="service"),
     cls("TimetablePublic", [], ["save_slot(student, data, expected)", "delete_slot(student, id, expected)", "list_slots(student, period)", "busy_intervals(student, period, weekday)"], stereo="M4 public", kind="interface"),
     cls("ConflictDetector", [], ["find_conflicts(slots): Conflict[]"], stereo="L3 domain, pure", kind="engine"),
     cls("PlannerPublic", [], ["get_next_sessions(student, n)", "affected_saved_plan_ids(student, period)"], stereo="M10 public", kind="interface"),
     cls("PlannerService", [], ["create / generate / save / revise / delete", "add / edit / remove session", "get(plan_id)  (revalidates)"], stereo="M10 service", kind="service"),
     cls("Planner", [], ["plan(start, end, priorities, availability, classes, other_saved, ...): (sessions, warnings)", "candidates(...)", "_merge(windows)  (PA-11)", "revalidate(sessions, classes)"], stereo="L3 domain, pure", kind="engine"),
     cls("PlanParameters", ["session_minutes", "break_minutes", "max_minutes_per_day", "availability: Window[]", "priorities: Priority[]", "excluded_dates[]"], [], stereo="value object", kind="value"),
     cls("Priority", ["course_record_id", "weight: 1..5", "target_minutes_per_week [0..1]"], [], stereo="value object", kind="value"),
     cls("StudyPlan", ["status: draft | saved", "row_version"], ["revalidation(): Revalidation"]),
     cls("StudySession", ["session_date", "start_time", "end_time", "conflicts_with_timetable: bool (derived)"], []),
     cls("TimetableSlot", ["day_of_week", "start_time", "end_time"], []),
     cls("StudentWriteLock", [], ["acquire(session, student_id)  (pg_advisory_xact_lock)"], stereo="app.core.locks", kind="service"),
     assoc("TimetableChangeWorkflow", "TimetablePublic", kind="dep", label="1. write slot"),
     assoc("TimetableChangeWorkflow", "PlannerPublic", kind="dep", label="2. affected plans"),
     assoc("TimetableChangeWorkflow", "StudentWriteLock", kind="dep"),
     assoc("TimetablePublic", "ConflictDetector", kind="dep"),
     assoc("PlannerPublic", "PlannerService", kind="dep"),
     assoc("PlannerService", "Planner", kind="dep"),
     assoc("PlannerService", "TimetablePublic", kind="dep", label="busy_intervals (M10 -> M4)"),
     assoc("PlannerService", "StudentWriteLock", kind="dep"),
     assoc("StudyPlan", "PlanParameters", "1", "1", kind="comp"),
     assoc("PlanParameters", "Priority", "1", "1..*", kind="comp"),
     assoc("StudyPlan", "StudySession", "1", "0..*", kind="comp"),
     assoc("PlannerService", "StudyPlan", kind="dep", label="manages"),
     assoc("TimetablePublic", "TimetableSlot", kind="dep", label="manages"),
     note("n4", "PA-13: M4 never imports M10. W1 sits above both modules and calls\\ntheir public interfaces in one transaction. No module may import W1.")]
graph("CD-04-timetable-planner-workflow", "CD-04 Timetable, study planner and the W1 workflow (M4, M10, W1)", B)

# ============ CD-05 assistant and AI gateway (Adapter) ============
B = [cls("AssistantService", ["k = 6", "tau = 0.05"], ["answer(question, language): AssistantAnswer"], stereo="M9 service", kind="service"),
     cls("PersonalDataScreen", ["patterns: e-mail, 11 digits, student no."], ["check(text)  ->  422 PERSONAL_DATA_DETECTED"], kind="service"),
     cls("RetrievalService", [], ["search(query, language, k): Candidate[]"], stereo="M7 public", kind="service"),
     cls("Candidate", ["section_id", "section_key", "article_no", "text", "rank", "version stamp"], [], stereo="value object", kind="value"),
     cls("LLMProvider", [], ["generate_structured(messages, json_schema, timeout_s): dict", "health(): ProviderHealth", "warm_up()"], stereo="interface (port)", kind="interface", italic=True),
     cls("OllamaAdapter", ["base_url", "model = qwen3:4b", "num_ctx = 8192", "keep_alive = 30m"], ["POST /api/chat (format = schema, think = false)"], stereo="adapter (default)", kind="external"),
     cls("OpenAICompatibleAdapter", ["base_url", "api_key"], ["POST /v1/chat/completions"], stereo="adapter (contingency only)", kind="external"),
     cls("FakeProvider", ["scripted outputs"], [], stereo="adapter (tests)", kind="external"),
     cls("DisabledProvider", [], ["always raises ProviderUnavailable"], stereo="adapter", kind="external"),
     cls("ProviderUnavailable", ["reason: timeout | error | disabled | output_invalid"], [], stereo="exception", kind="value"),
     cls("ClaimValidator", [], ["validate(output, candidates): ValidationResult", "check_citations()", "check_quotes_verbatim()", "check_numbers()", "check_conflict()"], stereo="deterministic", kind="engine"),
     cls("AnswerBuilder", [], ["build(validated_claims): answer_text, citations"], kind="engine"),
     cls("AssistantAnswer", ["answer_status", "generation_mode", "answer_text [0..1]", "claims[]", "citations[]", "retrieved_passages[]", "checks", "advisory"], [], stereo="value object", kind="value"),
     assoc("AssistantService", "PersonalDataScreen", kind="dep"),
     assoc("AssistantService", "RetrievalService", kind="dep", label="M9 -> M7"),
     assoc("RetrievalService", "Candidate", kind="dep", label="returns"),
     assoc("AssistantService", "LLMProvider", kind="dep", label="M9 -> M8 (only caller)"),
     assoc("OllamaAdapter", "LLMProvider", kind="real"),
     assoc("OpenAICompatibleAdapter", "LLMProvider", kind="real"),
     assoc("FakeProvider", "LLMProvider", kind="real"),
     assoc("DisabledProvider", "LLMProvider", kind="real"),
     assoc("LLMProvider", "ProviderUnavailable", kind="dep", label="raises"),
     assoc("AssistantService", "ClaimValidator", kind="dep"),
     assoc("AssistantService", "AnswerBuilder", kind="dep"),
     assoc("AssistantService", "AssistantAnswer", kind="dep", label="returns"),
     note("n5", "Adapter pattern (ADR-007, ADR-018): M9 depends only on the LLMProvider port.\\nThe adapter is selected by LLM_PROVIDER. Nothing is persisted (PR-17).")]
graph("CD-05-assistant-and-ai-gateway", "CD-05 Assistant, retrieval and AI gateway classes with the Adapter pattern (M7, M8, M9)", B, rankdir="LR")

# ============ State machines ============
def sm_common():
    return ['node [shape=box, style="rounded,filled", fillcolor="#F0F5FA", fontsize=10];',
            'init [shape=circle, width=0.22, label="", style=filled, fillcolor="#102A43"];',
            'final [shape=doublecircle, width=0.18, label="", style=filled, fillcolor="#102A43"];']
B = sm_common() + [
    'draft [label="Draft\\nentry / row_version = 1\\ndo: content editable"];',
    'verified [label="Verified\\ncontent frozen\\nverifier + evidence recorded"];',
    'published [label="Published\\nimmutable; visible to M2, M3, M6, M7\\none per (kind, reference_key)", fillcolor="#E5F2E7"];',
    'archived [label="Archived\\nhistorical; results keep their stamp", fillcolor="#EFEFEF"];',
    'init -> draft [label="create / import / copy"];',
    'draft -> draft [label="edit content [If-Match current]\\n/ row_version++"];',
    'draft -> verified [label="verify [valid content and\\nverifier, evidence, citation, confirmed\\nand If-Match current]"];',
    'verified -> draft [label="return_to_draft [If-Match current]"];',
    'verified -> published [label="publish [If-Match current]\\n/ archive previous published of same key\\n(same transaction)"];',
    'published -> archived [label="archive [If-Match current]\\nor another version of the key is published"];',
    'draft -> final [label="delete [If-Match current]"];',
    note("inv1", "Invalid transitions (rejected, state unchanged):\\n- edit content when not Draft -> 409 (database trigger)\\n- publish when not Verified -> 409\\n- verify when not Draft -> 409\\n- any action with stale If-Match -> 412; without If-Match -> 428\\n- concurrent publish of one key -> 409 (unique index)\\n- student role -> 403\\nEvery accepted transition writes security_event reference_version_changed."),
]
graph("SM-01-reference-version", "SM-01 Academic reference version lifecycle (FR-15, ADR-009, ADR-021)", B, rankdir="TB")

B = sm_common() + [
    'subgraph cluster_draft { label="Draft"; style="rounded"; color="#8899AA";',
    '  editing [label="Editing\\ndo: sessions editable"]; }',
    'subgraph cluster_saved { label="Saved (sessions read-only; revalidated on every read)"; style="rounded"; color="#8899AA";',
    '  valid [label="Valid\\nrevalidation.status = valid", fillcolor="#E5F2E7"];',
    '  stale [label="Stale\\nrevalidation.status =\\nconflicts_with_current_timetable", fillcolor="#FDEBEA"]; }',
    'init -> editing [label="create [period has dates]"];',
    'editing -> editing [label="generate | add/edit/remove session\\n[If-Match current; no overlap inside plan]\\n/ row_version++"];',
    'editing -> valid [label="save [If-Match current and no overlap with classes,\\nother saved sessions or another saved plan\'s dates]"];',
    'valid -> stale [label="timetable slot added or moved\\n(detected on read; W1 reports plan id)"];',
    'stale -> valid [label="timetable change undone\\n(detected on read)"];',
    'valid -> editing [label="revise [If-Match current]"];',
    'stale -> editing [label="revise [If-Match current]\\n(UI offers regenerate)"];',
    'editing -> final [label="delete [If-Match current]"];',
    'valid -> final [label="delete"];',
    note("inv2", "Invalid (state unchanged):\\n- edit sessions while Saved -> 409 (revise first)\\n- save with an overlap -> 422 PLAN_CONFLICT\\n- save when another saved plan overlaps the dates -> 409 PLAN_PERIOD_OVERLAP\\n- duplicate course in priorities -> 422\\n- stale If-Match -> 412; missing -> 428\\nValid/Stale are derived, not stored (ADR-010)."),
]
graph("SM-02-study-plan", "SM-02 Study plan lifecycle (FR-13, FR-14, BR-11, PA-05)", B, rankdir="LR")

B = sm_common() + [
    'active [label="Active\\nidle_expires_at = last request + 30 min\\nabsolute_expires_at = created + 8 h", fillcolor="#E5F2E7"];',
    'idle [label="Idle-expired", fillcolor="#EFEFEF"];',
    'absolute [label="Absolute-expired", fillcolor="#EFEFEF"];',
    'revoked [label="Revoked\\nrevoked_at set", fillcolor="#FDEBEA"];',
    'init -> active [label="login [Origin ok, rate limit ok,\\nactive account, password valid]\\n/ new token + CSRF token (fixation-safe)"];',
    'active -> active [label="authenticated request [now < both expiries]\\n/ slide idle expiry"];',
    'active -> idle [label="after 30 min without a request"];',
    'active -> absolute [label="8 h after creation"];',
    'active -> revoked [label="logout [valid CSRF] | reset-password |\\ndisable-user (admin CLI)"];',
    'idle -> final [label="purge"]; absolute -> final [label="purge"]; revoked -> final [label="purge"];',
    note("inv3", "Any request with a non-active session -> 401 (no state change).\\nLogout with a valid session but missing/wrong CSRF -> 403 (stays Active).\\nLogout without a valid session -> 204, cookies cleared.\\nExpiry is evaluated on each request in current_principal (one place)."),
]
graph("SM-03-auth-session", "SM-03 Authentication session lifecycle (FR-01, PR-05, ADR-005)", B, rankdir="TB")

# ============ Component diagram ============
MOD = [("M1", "Identity and Access", "identity"), ("M2", "Student Profile", "profile"), ("M3", "Academic Records", "records"), ("M4", "Timetable", "timetable"),
       ("M5", "Academic Reference", "reference"), ("M6", "Academic Calculation", "calculation"), ("M7", "Knowledge Retrieval", "retrieval"),
       ("M8", "AI Gateway", "ai_gateway"), ("M9", "Assistant", "assistant"), ("M10", "Study Planner", "planner"), ("M11", "Dashboard", "dashboard"), ("M12", "Security Events", "audit")]
DEPS = {"M1": ["M12"], "M2": ["M5"], "M3": ["M5"], "M4": ["M3", "M5"], "M5": ["M12"], "M6": ["M2", "M3", "M5"], "M7": ["M5"], "M8": [],
        "M9": ["M7", "M8"], "M10": ["M3", "M4", "M5"], "M11": ["M3", "M4", "M6", "M10"], "M12": []}
def depth(k, memo={}):
    if k not in memo:
        memo[k] = 0 if not DEPS[k] else 1 + max(depth(d) for d in DEPS[k])
    return memo[k]
OWNS = {"M1": "user_account, auth_session", "M2": "student_profile", "M3": "course_record, course_attempt, completion_record",
        "M4": "timetable_slot, academic_period", "M5": "reference_version + 10 content tables", "M6": "(no tables; computes)",
        "M7": "(reads published regulation sections via M5)", "M8": "(no tables)", "M9": "(no tables)", "M10": "study_plan, study_session",
        "M11": "(no tables; composes)", "M12": "security_event"}
def comp(nid, title, provides, owns, fill):
    return (f'{nid} [shape=plain, label=<<table border="1" cellborder="0" cellspacing="0" cellpadding="3" color="#334E68" bgcolor="{fill}">'
            f'<tr><td align="left"><font point-size="8" color="#486581">&#171;component&#187;</font></td><td align="right">&#9636;</td></tr>'
            f'<tr><td colspan="2"><b>{h(title)}</b></td></tr>'
            f'<tr><td colspan="2" align="left"><font point-size="8">&#9675;&#8212; {h(provides)}</font></td></tr>'
            f'<tr><td colspan="2" align="left"><font point-size="7.5" color="#52606D">data: {h(owns)}</font></td></tr></table>>];')
B = ['compound=true; newrank=true;',
     'subgraph cluster_client { label="«device» Browser"; style="rounded"; color="#8899AA";',
     '  ' + comp("spa", "React SPA (TypeScript, Vite, Tailwind)", "UI routes; requires REST /api/v1", "none (no persistent student data)", "#E8EEF7") + ' }',
     'subgraph cluster_api { label="«component» Backend API (FastAPI): one deployable, modular monolith"; style="rounded,filled"; fillcolor="#F7FAF7"; color="#8899AA";',
     '  ' + comp("l1", "L1 API layer (routers, Pydantic, CSRF/Origin, ETag, problem+json)", "REST /api/v1 (OpenAPI 0.2.1)", "none", "#E8EEF7"),
     '  ' + comp("w1", "W1 Timetable change workflow", "timetable_change.save_slot()", "none (orchestrates M4 then M10 in one transaction)", "#FFF4E0")]
for k, n, p in MOD:
    fill = {"M6": "#E5F2E7", "M10": "#E5F2E7", "M8": "#FDEBEA", "M9": "#FDEBEA", "M7": "#FDEBEA"}.get(k, "#F0F5FA")
    B.append("  " + comp(k, f"{k} {n}", f"{p}.public", OWNS[k], fill))
layers = {}
for k, _, _ in MOD:
    layers.setdefault(depth(k), []).append(k)
top = max(layers)
B.append('  { rank=same; l1; }')
B.append('  { rank=same; w1; ' + " ".join(layers[top]) + '; }')
for d in range(top - 1, -1, -1):
    B.append('  { rank=same; ' + "; ".join(layers[d]) + '; }')
B.append('  l1 -> w1 [style=invis]; l1 -> M11 [style=invis];')
B.append("}")
B += ['db [shape=cylinder, style=filled, fillcolor="#E6F3F5", label="«component»\\nPostgreSQL 16\\n22 tables, FTS\\nprovides: SQL (psycopg 3)"];',
      'olm [shape=component, style=filled, fillcolor="#FDEBEA", label="«component»\\nOllama\\nqwen3:4b | qwen3:8b\\nprovides: HTTP /api/chat (private only)"];',
      'spa -> l1 [style=dashed, arrowhead=vee, penwidth=1.4, label="«use» REST /api/v1\\nHTTPS via Caddy", lhead=cluster_api];',
      'w1 -> M4 [style=dashed, arrowhead=vee, color="#B07A1F", penwidth=1.6, label="1 save slot"];',
      'w1 -> M10 [style=dashed, arrowhead=vee, color="#B07A1F", penwidth=1.6, label="2 affected_saved_plan_ids"];',
      'M8 -> olm [style=dashed, arrowhead=vee, penwidth=1.4, label="«use» only M8\\ncalls the provider"];',
      'M12 -> db [style=dotted, arrowhead=vee, color="#7B8794", ltail=cluster_api, label="«use» SQL: each module\\naccesses only its own tables"];']
for k, ds in DEPS.items():
    for d in ds:
        B.append(f'{k} -> {d} [style=dashed, arrowhead=vee, color="#486581"];')
B.append(note("nc", "Notation: &#9675;&#8212; = provided public interface; dashed arrow = required interface («use»), pointing at the provider.\\nModules are layered by dependency depth: every arrow points downwards, so the 19 module edges are acyclic.\\nW1 (PA-13) calls M4 then M10; no module imports W1, and M4 never calls M10.\\nL1 routers call each module's public service and M1 current_principal()/require_role().\\nChecked by import-linter: 15 contracts (gen/check_importlinter.py)."))
B.append('{ rank=same; db; olm; nc; }')
graph("CMP-01-components", "CMP-01 UML component diagram: provided and required interfaces (ADR-001, PA-01, PA-13)", B, rankdir="TB", extra="splines=true, ranksep=0.55, nodesep=0.35")

# ============ Deployment diagram ============
B = ['compound=true;',
     'subgraph cluster_client { label="«device» Student / admin computer (or the demo machine itself)"; style="rounded"; color="#8899AA";',
     '  browser [shape=box3d, style=filled, fillcolor="#FFFFFF", label="«execution environment»\\nWeb browser"];',
     '  spa_art [shape=note, style=filled, fillcolor="#E8EEF7", label="«artifact»\\nSPA bundle (index.html, JS, CSS)"]; }',
     'subgraph cluster_demo { label="«device» Demo machine: RTX 5070 (8 GB VRAM), 16 GB RAM  (selected demonstration topology, ADR-017 pending)"; style="rounded"; color="#38556C";',
     '  subgraph cluster_docker { label="«execution environment» Docker Engine / Compose project sua  -  private network sua_internal"; style="rounded,filled"; fillcolor="#F4F9F4"; color="#8899AA";',
     '    caddy [shape=box3d, style=filled, fillcolor="#FFFFFF", label="«container» caddy\\nports 443 (80 -> 443)\\nONLY published service\\ntls internal for https://localhost"];',
     '    api [shape=box3d, style=filled, fillcolor="#FFF4E0", label="«container» api\\nuvicorn + FastAPI (Python 3.12)\\nno published port"];',
     '    api_art [shape=note, style=filled, fillcolor="#FFF4E0", label="«artifact»\\nbackend image (app/, alembic/)"];',
     '    dbc [shape=box3d, style=filled, fillcolor="#E6F3F5", label="«container» db\\nPostgreSQL 16\\nno published port\\nvolume pgdata"];',
     '    olc [shape=box3d, style="filled,dashed", fillcolor="#FDEBEA", label="«container» ollama (Option B)\\nGPU reservation, no ports:\\nvolume ollama_models"];',
     '  }',
     '  olh [shape=box3d, style=filled, fillcolor="#FDEBEA", label="«execution environment» Ollama on host (Option A, recommended)\\nbound to 127.0.0.1:11434 (or Docker bridge only)\\nartifacts: qwen3:4b, qwen3:8b"];',
     '  gpu [shape=box3d, style=filled, fillcolor="#FFFFFF", label="«device» NVIDIA GPU\\n8 GB VRAM"];',
     '  bak [shape=note, style=filled, fillcolor="#FFFFFF", label="«artifact»\\npg_dump backups (7-day rotation)"];',
     '}',
     'subgraph cluster_dev { label="«device» Developer laptop (native development option)"; style="rounded,dashed"; color="#8899AA";',
     '  devapi [shape=box3d, style=filled, fillcolor="#FFF4E0", label="uvicorn --reload\\n(native Python)"];',
     '  devol [shape=box3d, style=filled, fillcolor="#FDEBEA", label="Ollama native\\nhttp://127.0.0.1:11434"];',
     '  devdb [shape=box3d, style=filled, fillcolor="#E6F3F5", label="PostgreSQL (Docker)\\n127.0.0.1:5432 only"];',
     '  vite [shape=box3d, style=filled, fillcolor="#E8EEF7", label="Vite dev server\\nhttp://localhost:5173"]; }',
     'browser -> caddy [label="HTTPS 443", arrowhead=none];',
     'spa_art -> browser [style=dashed, arrowhead=vee, label="«deploy»"];',
     'caddy -> api [label="HTTP /api/v1\\n(internal)", arrowhead=none];',
     'api_art -> api [style=dashed, arrowhead=vee, label="«deploy»"];',
     'api -> dbc [label="PostgreSQL protocol 5432\\n(internal)", arrowhead=none];',
     'api -> olh [label="HTTP host.docker.internal:11434\\n(host-gateway, not public)", arrowhead=none];',
     'api -> olc [label="HTTP ollama:11434 (Option B)", style=dashed, arrowhead=none];',
     'olh -> gpu [arrowhead=none]; olc -> gpu [arrowhead=none, style=dashed];',
     'dbc -> bak [style=dashed, arrowhead=vee, label="pg_dump"];',
     'vite -> devapi [label="proxy /api", arrowhead=none]; devapi -> devol [label="HTTP 127.0.0.1:11434", arrowhead=none]; devapi -> devdb [arrowhead=none];',
     note("nd", "Never published: PostgreSQL 5432 and Ollama 11434 (no ports: entries,\\nno OLLAMA_HOST=0.0.0.0, host firewall blocks 11434 from other interfaces).\\nPublic cloud hosting is not required by the brief (PA-15): local-first demo.\\nBackup plan: second laptop with the same compose file + seeded database dump,\\nassistant in degraded mode if no GPU (reported as degraded, not as RAG)."),
     ]
graph("DEP-01-deployment", "DEP-01 UML deployment diagram: demonstration topology and native development option (ADR-007, ADR-017)", B, rankdir="TB")
print("dot sources written")
