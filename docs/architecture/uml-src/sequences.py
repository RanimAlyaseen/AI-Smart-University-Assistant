"""UML sequence diagrams SD-01..SD-08 (SAD V0.1, Section 5). Editable source: change the steps, then run
    python diagrams/uml/src/build_uml.py
Participants: (id, label, kind) with kind in actor | boundary | control | entity | database | external.
Designed behaviour from Blueprint V0.2 / OpenAPI 0.2.1. To be reconciled with the implemented code before submission."""
from seq_render import Seq

SD = []

SD.append(Seq("SD-01", "Authentication and session creation (FR-01, PR-05, ADR-005)", [
    ("u", "Student", "actor"), ("spa", "React SPA\nLoginPage", "boundary"), ("r", "M1 identity\napi router", "boundary"),
    ("s", "M1 AuthService", "control"), ("repo", "UserRepository\nSessionRepository", "entity"), ("aud", "M12\naudit.public", "control"),
    ("db", "PostgreSQL", "database")], [
    ("call", "u", "spa", "enter e-mail, password"),
    ("call", "spa", "r", "POST /api/v1/auth/login {email, password}"),
    ("alt", [("Origin != APP_ORIGIN and Sec-Fetch-Site != same-origin, or body not JSON", [
                ("ret", "r", "spa", "403 ORIGIN_REJECTED")]),
             ("origin accepted", [
                ("call", "r", "s", "authenticate(email, password, client_ip)"),
                ("alt", [("more than 20 attempts from this IP in 15 min", [("ret", "s", "r", "RateLimited")]),
                         ("within limit", [
                            ("call", "s", "repo", "find_user_by_email(lower(email))"),
                            ("call", "repo", "db", "SELECT user_account"),
                            ("ret", "db", "repo", "row | none"),
                            ("ret", "repo", "s", "UserAccount | None"),
                            ("alt", [("unknown e-mail", [("self", "s", "verify against dummy Argon2id hash (equal timing)")]),
                                     ("disabled, locked_until > now, or wrong password", [
                                        ("self", "s", "Argon2id verify"),
                                        ("call", "s", "repo", "register_failure(): count+1; lock 15 min on 5th"),
                                        ("ret", "repo", "s", "ok"),
                                        ("call", "s", "aud", "record(login_failed | account_locked)"),
                                        ("ret", "aud", "s", "ok")]),
                                     ("password valid and account active", [
                                        ("self", "s", "new 256-bit session token + CSRF token"),
                                        ("call", "s", "repo", "create_session(sha256(token), sha256(csrf), idle 30 min, absolute 8 h)"),
                                        ("call", "repo", "db", "INSERT auth_session; reset failed_login_count"),
                                        ("ret", "db", "repo", "ok"),
                                        ("ret", "repo", "s", "AuthSession"),
                                        ("call", "s", "aud", "record(login_succeeded)"),
                                        ("ret", "aud", "s", "ok")])]),
                            ("ret", "s", "r", "Principal | InvalidCredentials")])]),
                ("alt", [("InvalidCredentials (any cause)", [("ret", "r", "spa", "401 INVALID_CREDENTIALS (same body)")]),
                         ("RateLimited", [("ret", "r", "spa", "429 RATE_LIMITED")]),
                         ("Principal", [("ret", "r", "spa", "200 SessionInfo; Set-Cookie sua_session (HttpOnly), sua_csrf")])])])]),
    ("ret", "spa", "u", "dashboard or generic error message"),
    ("opt", "any later request", [
        ("call", "spa", "r", "GET /api/v1/auth/session (cookie)"),
        ("call", "r", "s", "current_principal(cookie)"),
        ("call", "s", "repo", "find_session(sha256(token))"),
        ("ret", "repo", "s", "AuthSession"),
        ("alt", [("revoked, idle_expires_at or absolute_expires_at passed", [("ret", "s", "r", "Unauthenticated -> 401")]),
                 ("valid", [("call", "s", "repo", "touch(last_seen_at, idle_expires_at = now + 30 min)"), ("ret", "repo", "s", "ok"),
                            ("ret", "s", "r", "Principal(user_id, role)")])]),
        ("ret", "r", "spa", "200 SessionInfo | 401")])],
    "Login CSRF is handled by the Origin check; every later unsafe request also needs X-CSRF-Token bound to the session."))

SD.append(Seq("SD-02", "Course record management and GPA calculation (FR-02, FR-03, FR-07, FR-08)", [
    ("u", "Student", "actor"), ("spa", "React SPA", "boundary"), ("r", "M3 records\napi router", "boundary"),
    ("s", "M3 RecordsService", "control"), ("ref", "M5\nreference.public", "control"), ("db", "PostgreSQL", "database"),
    ("c", "M6\nCalculationService", "control"), ("eng", "GpaEngine (L3)\nRepeatPolicy strategy", "entity")], [
    ("call", "u", "spa", "add attempt: period, ECTS, grade"),
    ("call", "spa", "r", "POST /me/course-records/{id}/attempts  If-Match: \"4\", X-CSRF-Token"),
    ("call", "r", "s", "add_attempt(principal.student_id, record_id, expected=4, data)"),
    ("call", "s", "db", "pg_advisory_xact_lock(student)"),
    ("ret", "db", "s", "locked"),
    ("call", "s", "ref", "get_grading_scheme()"),
    ("ret", "ref", "s", "GradingSchemeDTO (published)"),
    ("alt", [("letter not in the published scheme, ECTS <= 0, duplicate period", [("ret", "s", "r", "ValidationError -> 422")]),
             ("valid", [
                ("call", "s", "db", "UPDATE course_record SET ... WHERE id AND student_id AND row_version = 4"),
                ("ret", "db", "s", "0 rows | row_version 5"),
                ("alt", [("0 rows and record exists for this student", [("ret", "s", "r", "Stale -> 412 PRECONDITION_FAILED")]),
                         ("0 rows and no such record for this student", [("ret", "s", "r", "NotFound -> 404")]),
                         ("updated", [("call", "s", "db", "INSERT course_attempt (trigger bumps record to 6)"),
                                      ("ret", "db", "s", "attempt"),
                                      ("ret", "s", "r", "CourseAttempt, record ETag \"6\"")])])])]),
    ("ret", "r", "spa", "201 CourseAttempt | 412 | 404 | 422"),
    ("call", "spa", "r", "GET /me/gpa?scope=cumulative"),
    ("note", "r", "routed to M6 calculation api"),
    ("call", "r", "c", "compute_gpa(student_id, cumulative)"),
    ("call", "c", "s", "records.public.list_attempts(student_id)"),
    ("ret", "s", "c", "attempts (all kept, BR-07)"),
    ("call", "c", "ref", "get_grading_scheme()"),
    ("ret", "ref", "c", "grade facts with per-fact status, policies"),
    ("call", "c", "eng", "compute_gpa(attempts, scheme, policy, scope)"),
    ("self", "eng", "select attempts by repeat policy; Decimal arithmetic"),
    ("alt", [("every fact and policy used is verified", [("ret", "eng", "c", "status=available, gpa=points/ECTS")]),
             ("a provisional or unresolved fact or policy affects the result", [
                ("ret", "eng", "c", "status=unavailable, gpa=null, partial_estimate{value, exclusions, provisional_facts}")])]),
    ("ret", "c", "r", "GpaResult + advisory + grading_scheme stamp"),
    ("ret", "r", "spa", "200 GpaResult"),
    ("ret", "spa", "u", "GPA card, or 'unavailable' with a separate estimate panel")],
    "The engine is pure (no I/O). Display rounding is separate from the exact Decimal value (PA-03)."))

SD.append(Seq("SD-03", "Graduation assessment (FR-09, PA-04, PA-12, PA-17, PA-18)", [
    ("u", "Student", "actor"), ("spa", "React SPA", "boundary"), ("c", "M6\nCalculationService", "control"),
    ("p", "M2\nprofile.public", "control"), ("ref", "M5\nreference.public", "control"), ("rec", "M3\nrecords.public", "control"),
    ("g", "GpaEngine (L3)", "entity"), ("ge", "GraduationEngine (L3)", "entity")], [
    ("call", "u", "spa", "open graduation page"),
    ("call", "spa", "c", "GET /me/graduation-assessment (via M6 router)"),
    ("call", "c", "p", "get_pinned_curriculum_version_id(student_id)"),
    ("ret", "p", "c", "version_id | none"),
    ("alt", [("no curriculum pinned, or version not published/archived", [("ret", "c", "spa", "200 status=unavailable (no_curriculum_selected)")]),
             ("curriculum pinned", [
                ("call", "c", "ref", "get_curriculum(version_id)"),
                ("ret", "ref", "c", "CurriculumDTO: courses, groups, requirements, equivalencies"),
                ("call", "c", "rec", "list_attempts(student_id)"),
                ("ret", "rec", "c", "attempts"),
                ("call", "c", "rec", "list_completions(student_id, version_id)"),
                ("ret", "rec", "c", "records for this version; others flagged"),
                ("call", "c", "g", "compute_gpa(...) then meets_minimum(gpa, min_gpa)"),
                ("ret", "g", "c", "satisfied | outstanding | unresolved"),
                ("call", "c", "ge", "assess(curriculum, outcomes, completions, gpa_check)"),
                ("self", "ge", "exclude credit = not_eligible (ineligible ECTS, PA-17)"),
                ("self", "ge", "map equivalencies to canonical codes; ignore duplicate credit"),
                ("self", "ge", "split eligibility graph into components (PA-12)"),
                ("loop", "each component", [
                    ("alt", [("one requirement, or every course fits only one requirement", [("self", "ge", "assign directly")]),
                             ("overlapping groups", [("self", "ge", "exact memoised search (node budget)")])])]),
                ("self", "ge", "one witness maximising (met if unresolved count, met with certain only)"),
                ("self", "ge", "status of each requirement read from the witness (PA-18)"),
                ("ret", "ge", "c", "requirements + allocated_course_codes, credit_progress, ignored records"),
                ("ret", "c", "spa", "200 GraduationAssessment: estimated_satisfied | outstanding | unresolved")])]),
    ("ret", "spa", "u", "requirement list, progress bar from certain credits only")],
    "A partial GPA estimate can never satisfy the minimum GPA. Budget exhaustion gives 'unresolved' for that component only. No course is allocated twice."))

SD.append(Seq("SD-04", "Timetable change and conflict detection (FR-05, FR-06, BR-04, PA-13)", [
    ("u", "Student", "actor"), ("spa", "React SPA", "boundary"), ("w", "W1 Timetable\nchange workflow", "control"),
    ("t", "M4\nTimetableService", "control"), ("rec", "M3\nrecords.public", "control"), ("cd", "ConflictDetector\n(L3, pure)", "entity"),
    ("pl", "M10\nplanner.public", "control"), ("db", "PostgreSQL", "database")], [
    ("call", "u", "spa", "add class Mon 09:00-11:00"),
    ("call", "spa", "w", "POST /me/timetable/slots  X-CSRF-Token"),
    ("call", "w", "db", "BEGIN; pg_advisory_xact_lock(student)"),
    ("ret", "db", "w", "locked"),
    ("call", "w", "t", "timetable.public.save_slot(student_id, data)"),
    ("call", "t", "rec", "get_owned_course_record(student_id, course_record_id)"),
    ("ret", "rec", "t", "record | NotFound"),
    ("alt", [("record not owned", [("ret", "t", "w", "NotFound -> 404")]),
             ("end <= start, or period missing", [("ret", "t", "w", "ValidationError -> 422")]),
             ("valid", [
                ("call", "t", "db", "INSERT timetable_slot (composite FK enforces ownership)"),
                ("ret", "db", "t", "slot"),
                ("call", "t", "cd", "find_conflicts(slots of period and weekday)"),
                ("ret", "cd", "t", "conflicts [(a,b) where a.start < b.end and b.start < a.end]"),
                ("ret", "t", "w", "slot, conflicts"),
                ("call", "w", "pl", "affected_saved_plan_ids(student_id, period_id)"),
                ("self", "pl", "revalidate saved plans against the current slots"),
                ("ret", "pl", "w", "plan ids whose sessions now overlap a class"),
                ("call", "w", "db", "COMMIT"),
                ("ret", "db", "w", "ok")])]),
    ("ret", "w", "spa", "201 SlotWriteResult {slot, conflicts, affected_saved_plan_ids} | 404 | 422"),
    ("ret", "spa", "u", "grid highlights conflicts; banner: 'saved plan needs review'")],
    "Conflicts are flagged, not rejected (BR-04). W1 is the orchestration boundary: M4 never calls M10, so no cycle."))

SD.append(Seq("SD-05", "Study plan generation, revision and saving (FR-13, FR-14, BR-11, PA-05)", [
    ("u", "Student", "actor"), ("spa", "React SPA", "boundary"), ("s", "M10\nPlannerService", "control"),
    ("ref", "M5\nreference.public", "control"), ("t", "M4\ntimetable.public", "control"), ("rec", "M3\nrecords.public", "control"),
    ("eng", "Planner (L3, pure)", "entity"), ("db", "PostgreSQL", "database")], [
    ("call", "spa", "s", "POST /me/study-plans {period, dates, priorities}"),
    ("ret", "s", "spa", "201 StudyPlan(draft), ETag \"1\""),
    ("call", "u", "spa", "Generate"),
    ("call", "spa", "s", "POST /me/study-plans/{id}/generate  If-Match: \"1\""),
    ("call", "s", "db", "lock student; compare-and-update plan row_version = 1"),
    ("ret", "db", "s", "ok | 0 rows"),
    ("alt", [("0 rows (stale)", [("ret", "s", "spa", "412 PRECONDITION_FAILED")]),
             ("duplicate course in priorities", [("ret", "s", "spa", "422 duplicate_course_priority")]),
             ("current version", [
                ("call", "s", "ref", "get_period(period_id)"),
                ("ret", "ref", "s", "PeriodDTO"),
                ("opt", "period has no dates", [("ret", "s", "spa", "422 PERIOD_DATES_REQUIRED")]),
                ("call", "s", "t", "busy_intervals(student, period)"),
                ("ret", "t", "s", "weekly class slots"),
                ("call", "s", "rec", "list_current_courses(student, period)"),
                ("ret", "rec", "s", "courses"),
                ("call", "s", "eng", "plan(dates, priorities, availability, classes, other saved sessions)"),
                ("self", "eng", "merge availability windows (PA-11); subtract busy time"),
                ("self", "eng", "explicit targets first, then weights; chronological placement"),
                ("ret", "eng", "s", "sessions, warnings (unmet_target, insufficient_time)"),
                ("call", "s", "db", "replace draft sessions (bumps plan to \"2\")"),
                ("ret", "db", "s", "ok"),
                ("ret", "s", "spa", "200 StudyPlan, ETag \"2\", warnings")])]),
    ("ret", "spa", "u", "proposed sessions and warnings"),
    ("opt", "student edits a session", [
        ("call", "spa", "s", "PATCH .../sessions/{sid}  If-Match: \"2\""),
        ("ret", "s", "spa", "200, ETag \"3\" | 412 | 422 PLAN_CONFLICT (overlap)")]),
    ("call", "u", "spa", "Save"),
    ("call", "spa", "s", "POST /me/study-plans/{id}/save  If-Match: \"3\""),
    ("call", "s", "db", "lock; validate sessions vs classes and other saved sessions"),
    ("alt", [("session overlaps a class or another saved session", [("ret", "db", "s", "conflict"), ("ret", "s", "spa", "422 PLAN_CONFLICT")]),
             ("another saved plan overlaps these dates (exclusion constraint)", [("ret", "db", "s", "exclusion_violation"), ("ret", "s", "spa", "409 PLAN_PERIOD_OVERLAP")]),
             ("valid", [("ret", "db", "s", "status = saved, row_version 4"), ("ret", "s", "spa", "200 StudyPlan(saved), ETag \"4\"")])]),
    ("ret", "spa", "u", "saved, or the conflict to fix"),
    ("opt", "later revision", [
        ("call", "spa", "s", "POST /me/study-plans/{id}/revise  If-Match: \"4\""),
        ("ret", "s", "spa", "200 StudyPlan(draft), ETag \"5\"")])],
    "The AI is never involved (ADR-008). Every read of a saved plan revalidates it against the current timetable."))

SD.append(Seq("SD-06", "Regulation question answering with RAG (FR-10 to FR-12, ADR-007, ADR-014)", [
    ("u", "Student", "actor"), ("spa", "React SPA", "boundary"), ("a", "M9\nAssistantService", "control"),
    ("rt", "M7\nretrieval.public", "control"), ("db", "PostgreSQL\n(FTS)", "database"), ("gw", "M8 LLMProvider\nOllamaAdapter", "control"),
    ("ol", "Ollama\nqwen3 (local)", "external"), ("v", "ClaimValidator\n(deterministic)", "entity")], [
    ("call", "u", "spa", "ask a question"),
    ("call", "spa", "a", "POST /assistant/questions {question, language}  X-CSRF-Token"),
    ("alt", [("e-mail, 11-digit or student-number pattern", [("ret", "a", "spa", "422 PERSONAL_DATA_DETECTED (nothing sent to the model)")]),
             ("question accepted", [
                ("call", "a", "rt", "search(question, language, k=6)"),
                ("call", "rt", "db", "OR query over lexemes; published, in-force versions only; ts_rank_cd"),
                ("ret", "db", "rt", "ranked sections"),
                ("ret", "rt", "a", "candidates >= tau"),
                ("alt", [("no candidate >= tau", [("ret", "a", "spa", "200 insufficient_evidence, generation_mode=none")]),
                         ("candidates S1..S6", [
                            ("call", "a", "gw", "generate_structured(messages, output_schema, timeout=30 s)"),
                            ("call", "gw", "ol", "POST /api/chat {format: schema, stream: false, temperature 0, think false}"),
                            ("alt", [("timeout, connection refused, model missing, invalid JSON after retry", [
                                        ("ret", "ol", "gw", "error / no response"),
                                        ("ret", "gw", "a", "ProviderUnavailable(reason)"),
                                        ("ret", "a", "spa", "200 degraded_cited_passages: retrieved_passages P1..P3, no generated text")]),
                                     ("valid JSON", [
                                        ("ret", "ol", "gw", "{status, claims[], conflict?}"),
                                        ("ret", "gw", "a", "model output"),
                                        ("alt", [("model status = clarification_needed (ambiguous question)", [
                                                    ("ret", "a", "spa", "200 clarification_needed, llm_grounded, clarification_question; no claims, citations or passages")]),
                                                 ("model returned claims, or insufficient", [
                                                    ("call", "a", "v", "validate(claims, supplied sections)"),
                                                    ("ret", "v", "a", "citation integrity, verbatim quotes, numbers, conflict check"),
                                                    ("alt", [("any check fails, or model says insufficient", [("ret", "a", "spa", "200 insufficient_evidence, generation_mode=llm_grounded")]),
                                                             ("verified conflict between two applicable sections", [("ret", "a", "spa", "200 conflicting_evidence + both citations")]),
                                                             ("all claims valid", [("self", "a", "answer_text = join(claim [C1, C2])"),
                                                                                   ("ret", "a", "spa", "200 answered, llm_grounded, citations, advisory")])])])])])])])])])]),
    ("ret", "spa", "u", "answer with citations, a clarification question, or an insufficiency / degraded banner")],
    "Only the question and public excerpts reach the model. Nothing is stored (PR-17). Only 'answered' with llm_grounded counts for FR-11."))

SD.append(Seq("SD-07", "Academic reference verification and publication (FR-15, ADR-009, ADR-021)", [
    ("ad", "Administrator", "actor"), ("spa", "React SPA\nadmin pages", "boundary"), ("r", "M5 admin\napi router", "boundary"),
    ("s", "M5\nReferenceService", "control"), ("val", "ContentValidator", "entity"), ("db", "PostgreSQL", "database"), ("aud", "M12\naudit.public", "control")], [
    ("call", "ad", "spa", "compare draft with the official source; Verify"),
    ("call", "spa", "r", "POST /admin/reference-versions/{id}/verify  If-Match: \"7\" {verifier, evidence, citation, confirmed}"),
    ("note", "r", "require_role(admin); students get 403"),
    ("call", "r", "s", "verify(id, expected=7, evidence)"),
    ("call", "s", "val", "validate(content)"),
    ("ret", "val", "s", "report (errors, provisional and unresolved counts)"),
    ("alt", [("validation errors, or confirmation missing", [("ret", "s", "r", "422")]),
             ("valid", [
                ("call", "s", "db", "UPDATE reference_version SET status='verified', verified_* WHERE id AND status='draft' AND row_version=7"),
                ("ret", "db", "s", "1 row | 0 rows"),
                ("alt", [("0 rows, version changed", [("ret", "s", "r", "412")]),
                         ("0 rows, not a draft", [("ret", "s", "r", "409 INVALID_STATE_TRANSITION")]),
                         ("1 row", [("call", "s", "aud", "record(reference_version_changed, verified)"), ("ret", "aud", "s", "ok"),
                                    ("ret", "s", "r", "ReferenceVersion(verified), ETag \"8\"")])])])]),
    ("ret", "r", "spa", "200 | 409 | 412 | 422"),
    ("call", "ad", "spa", "Publish"),
    ("call", "spa", "r", "POST /admin/reference-versions/{id}/publish  If-Match: \"8\""),
    ("call", "r", "s", "publish(id, expected=8)"),
    ("call", "s", "db", "BEGIN; archive current published version of the same key"),
    ("call", "s", "db", "UPDATE status='published' WHERE status='verified' AND row_version=8"),
    ("alt", [("not verified", [("ret", "db", "s", "0 rows"), ("ret", "s", "r", "409 (publishing unverified content is rejected)")]),
             ("concurrent publish of the same key", [("ret", "db", "s", "unique_violation (one published per key)"), ("ret", "s", "r", "409")]),
             ("ok", [("ret", "db", "s", "COMMIT"), ("call", "s", "aud", "record(reference_version_changed, published)"), ("ret", "aud", "s", "ok"),
                     ("ret", "s", "r", "ReferenceVersion(published)")])]),
    ("ret", "r", "spa", "200 | 409 | 412")],
    "Published content is immutable in the database. Corrections use a new draft version (copy), then verify and publish again."))

SD.append(Seq("SD-08", "Dashboard composition (FR-16)", [
    ("u", "Student", "actor"), ("spa", "React SPA\nDashboardPage", "boundary"), ("d", "M11\nDashboardService", "control"),
    ("rec", "M3\nrecords.public", "control"), ("t", "M4\ntimetable.public", "control"), ("c", "M6\ncalculation.public", "control"),
    ("pl", "M10\nplanner.public", "control")], [
    ("call", "u", "spa", "sign in / open dashboard"),
    ("call", "spa", "d", "GET /me/dashboard"),
    ("call", "d", "rec", "list_current_courses(student, current period)"),
    ("ret", "rec", "d", "courses"),
    ("call", "d", "t", "list_slots(student, period) + find_conflicts()"),
    ("ret", "t", "d", "conflict count"),
    ("call", "d", "c", "compute_gpa(student, cumulative)"),
    ("ret", "c", "d", "GpaResult"),
    ("call", "d", "c", "assess_graduation(student)"),
    ("ret", "c", "d", "status + credit progress"),
    ("call", "d", "pl", "get_next_sessions(student, n=5)"),
    ("ret", "pl", "d", "sessions with conflicts_with_timetable flag; stale-plan flag"),
    ("alt", [("GPA unavailable", [("self", "d", "gpa widget: value null, partial estimate labelled")]),
             ("GPA available", [("self", "d", "gpa widget: value")])]),
    ("ret", "d", "spa", "200 Dashboard + advisory + reference stamps"),
    ("ret", "spa", "u", "cards; nothing stored (ADR-010)")],
    "M11 only reads public interfaces (M3, M4, M6, M10) and stores nothing."))
