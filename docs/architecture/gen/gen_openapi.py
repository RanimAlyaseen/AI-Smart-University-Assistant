"""Generates openapi.yaml (OpenAPI 3.1). Single source for the API contract V0.2 (PA-02, PA-03, PA-05 to PA-08)."""
import sys, yaml, copy

OUT = sys.argv[1]
R = lambda name: {"$ref": f"#/components/schemas/{name}"}
RESP = lambda name: {"$ref": f"#/components/responses/{name}"}
PARAM = lambda name: {"$ref": f"#/components/parameters/{name}"}
UUID = {"type": "string", "format": "uuid"}
TS = {"type": "string", "format": "date-time"}
DATE = {"type": "string", "format": "date"}
TIME = {"type": "string", "pattern": "^([01][0-9]|2[0-3]):[0-5][0-9]$", "description": "Local time HH:MM (Europe/Istanbul)"}
COURSE_CODE = {"type": "string", "pattern": "^[A-Z]{2,5}[0-9]{3,4}[A-Z]?$", "examples": ["SWE307"]}
LETTER = {"type": "string", "pattern": "^[A-ZÇĞİÖŞÜ]{1,4}$", "examples": ["BB"]}
ECTS = {"type": "number", "exclusiveMinimum": 0, "maximum": 30, "multipleOf": 0.5}
INTERP = {"type": "string", "enum": ["verified", "provisional", "unresolved"]}
def nullable(s):
    s = copy.deepcopy(s); t = s.get("type")
    if not t: return {"anyOf": [s, {"type": "null"}]}
    s["type"] = [t, "null"]
    if "enum" in s: s["enum"] = s["enum"] + [None]
    return s
def obj(props, required=None, extra=False, desc=None):
    o = {"type": "object", "properties": props, "additionalProperties": extra}
    if required: o["required"] = required
    if desc: o["description"] = desc
    return o
def arr(item, **kw): a = {"type": "array", "items": item}; a.update(kw); return a
def enum(*v, **kw): e = {"type": "string", "enum": list(v)}; e.update(kw); return e

S = {}  # schemas
# ---------------------------------------------------------------- common
S["Problem"] = obj({
    "type": {"type": "string", "format": "uri-reference", "examples": ["https://sua.example/problems/validation-failed"]},
    "title": {"type": "string"}, "status": {"type": "integer"},
    "code": enum("VALIDATION_FAILED", "UNAUTHENTICATED", "SESSION_EXPIRED", "CSRF_FAILED", "FORBIDDEN", "NOT_FOUND",
                 "CONFLICT", "STATE_TRANSITION_INVALID", "REFERENCE_VERSION_NOT_EDITABLE", "PRECONDITION_FAILED",
                 "PRECONDITION_REQUIRED", "ORIGIN_REJECTED", "INVALID_CREDENTIALS", "RATE_LIMITED", "PERIOD_DATES_REQUIRED",
                 "PLAN_CONFLICT", "PLAN_PERIOD_OVERLAP", "PERSONAL_DATA_DETECTED", "INTERNAL_ERROR"),
    "detail": {"type": "string"},
    "errors": arr(R("FieldError")),
    "trace_id": {"type": "string"}},
    ["type", "title", "status", "code"], desc="RFC 9457 problem details (media type application/problem+json). Never contains stack traces, SQL or secrets.")
S["FieldError"] = obj({"field": {"type": "string", "examples": ["body.ects"]}, "code": {"type": "string", "examples": ["greater_than"]},
                       "message": {"type": "string"}}, ["field", "code", "message"])
S["Advisory"] = obj({"is_advisory": {"type": "boolean", "const": True},
                     "notice": {"type": "string", "examples": ["Advisory estimate. Not an official university record or decision."]}},
                    ["is_advisory", "notice"], desc="Attached to every calculation and AI response (BR-12, BR-14, PR-18).")
S["ReferenceStamp"] = obj({"reference_version_id": UUID, "kind": enum("grading_scheme", "curriculum", "regulation"),
                           "reference_key": {"type": "string"}, "version_label": {"type": "string"},
                           "status": enum("published", "archived"), "is_synthetic": {"type": "boolean"}},
                          ["reference_version_id", "kind", "reference_key", "version_label", "status", "is_synthetic"],
                          desc="Identifies the exact reference version used for a result (BR-13, UC-03).")
# ---------------------------------------------------------------- M1
S["LoginRequest"] = obj({"email": {"type": "string", "format": "email", "maxLength": 254},
                         "password": {"type": "string", "minLength": 1, "maxLength": 128}}, ["email", "password"])
S["UserSummary"] = obj({"id": UUID, "email": {"type": "string"}, "role": enum("student", "admin"),
                        "is_synthetic": {"type": "boolean"}}, ["id", "email", "role", "is_synthetic"])
S["SessionInfo"] = obj({"user": R("UserSummary"), "csrf_token": {"type": "string", "description": "Session-bound CSRF token (only its SHA-256 is stored in auth_session). Send it in X-CSRF-Token on every unsafe method. Also delivered in the readable cookie sua_csrf. Rotates with the session."},
                        "idle_expires_at": TS, "absolute_expires_at": TS}, ["user", "csrf_token", "idle_expires_at", "absolute_expires_at"])
# ---------------------------------------------------------------- M5 read models
S["AcademicPeriod"] = obj({"id": UUID, "academic_year": {"type": "string", "pattern": "^[0-9]{4}-[0-9]{4}$"},
                           "term": enum("fall", "spring", "summer"), "start_date": nullable(DATE), "end_date": nullable(DATE),
                           "dates_are_synthetic": {"type": "boolean"}, "row_version": {"type": "integer", "minimum": 1}},
                          ["id", "academic_year", "term", "start_date", "end_date", "dates_are_synthetic", "row_version"])
S["AcademicPeriodWrite"] = obj({"academic_year": {"type": "string", "pattern": "^[0-9]{4}-[0-9]{4}$"}, "term": enum("fall", "spring", "summer"),
                                "start_date": nullable(DATE), "end_date": nullable(DATE), "dates_are_synthetic": {"type": "boolean"}},
                               ["academic_year", "term"])
S["CurriculumSummary"] = obj({"reference": R("ReferenceStamp"), "program_code": {"type": "string"}, "program_name": {"type": "string"},
                              "language": enum("en", "tr"), "cohort_label": {"type": "string"},
                              "required_total_ects": {"type": "number"}, "min_graduation_gpa": {"type": "number"}},
                             ["reference", "program_code", "program_name", "language", "cohort_label", "required_total_ects", "min_graduation_gpa"])
S["CurriculumCourse"] = obj({"course_code": COURSE_CODE, "title": {"type": "string"}, "ects": {"type": "number"},
                             "recommended_semester": nullable({"type": "integer"}), "course_type": enum("compulsory", "elective", "other"),
                             "elective_group_codes": arr({"type": "string"})},
                            ["course_code", "title", "ects", "course_type"])
S["GradeDefinition"] = obj({"letter_code": LETTER, "description": nullable({"type": "string"}),
                            "coefficient": nullable({"type": "number", "minimum": 0, "maximum": 4}),
                            "coefficient_status": enum("verified", "provisional", "unresolved", "not_applicable"),
                            "gpa_inclusion": enum("included", "excluded", "unresolved"), "gpa_inclusion_status": INTERP,
                            "completion_classification": enum("passed", "conditional_pass", "failed", "in_progress", "withdrawn", "exempt", "unresolved"),
                            "completion_classification_status": INTERP,
                            "earned_credit": enum("eligible", "not_eligible", "unresolved"), "earned_credit_status": INTERP,
                            "source_ref": {"type": "string", "minLength": 1}},
                           ["letter_code", "coefficient", "coefficient_status", "gpa_inclusion", "gpa_inclusion_status", "completion_classification",
                            "completion_classification_status", "earned_credit", "earned_credit_status", "source_ref"],
                           desc="Four independent facts per grade code, each with its own verification status (C-03, PA-03). coefficient_status = not_applicable iff coefficient is null; an unresolved value always has status unresolved (enforced by the database). GPA uses coefficient and GPA inclusion; graduation uses completion classification and earned credit.")
S["GradingPolicy"] = obj({"repeat_policy": enum("latest_attempt"), "repeat_policy_status": INTERP,
                          "semester_repeat_policy": enum("as_received"), "semester_repeat_policy_status": INTERP,
                          "rounding_mode": enum("half_up", "half_even", "truncate"), "rounding_decimals": {"type": "integer", "minimum": 0, "maximum": 4},
                          "rounding_status": INTERP, "source_ref": {"type": "string", "minLength": 1}},
                         ["repeat_policy", "repeat_policy_status", "semester_repeat_policy", "semester_repeat_policy_status",
                          "rounding_mode", "rounding_decimals", "rounding_status", "source_ref"])
S["GradingSchemeView"] = obj({"reference": R("ReferenceStamp"), "policy": R("GradingPolicy"), "grades": arr(R("GradeDefinition"))},
                             ["reference", "policy", "grades"])
# ---------------------------------------------------------------- M2
S["Profile"] = obj({"student_id": UUID, "display_name": nullable({"type": "string", "maxLength": 80}),
                    "curriculum": {"anyOf": [R("CurriculumSummary"), {"type": "null"}]},
                    "curriculum_is_superseded": {"type": "boolean", "description": "True when the pinned version is archived (a newer one is published)."},
                    "weekly_study_hours_target": nullable({"type": "integer", "minimum": 0, "maximum": 80}),
                    "updated_at": TS, "row_version": {"type": "integer", "minimum": 1}},
                   ["student_id", "display_name", "curriculum", "curriculum_is_superseded", "weekly_study_hours_target", "updated_at", "row_version"])
S["ProfileUpdate"] = obj({"display_name": nullable({"type": "string", "maxLength": 80}),
                          "curriculum_version_id": nullable(UUID),
                          "weekly_study_hours_target": nullable({"type": "integer", "minimum": 0, "maximum": 80})},
                         desc="Partial update. curriculum_version_id must reference a published curriculum version.")
# ---------------------------------------------------------------- M3
S["CourseAttempt"] = obj({"id": UUID, "course_record_id": UUID, "academic_period_id": UUID, "attempt_no": {"type": "integer", "minimum": 1, "maximum": 10},
                          "ects": ECTS, "grade_state": enum("pending", "graded"), "letter_grade": nullable(LETTER),
                          "data_origin": enum("student_entered", "verified"), "updated_at": TS, "row_version": {"type": "integer", "minimum": 1}},
                         ["id", "course_record_id", "academic_period_id", "attempt_no", "ects", "grade_state", "letter_grade", "data_origin", "updated_at", "row_version"])
S["CourseAttemptWrite"] = obj({"academic_period_id": UUID, "ects": ECTS, "grade_state": enum("pending", "graded"), "letter_grade": nullable(LETTER)},
                              ["academic_period_id", "ects", "grade_state"],
                              desc="letter_grade required iff grade_state = graded; it must exist in the published grading scheme, otherwise 422 (FR-03). attempt_no is assigned by the server in period order.")
S["CourseRecord"] = obj({"id": UUID, "course_code": COURSE_CODE, "course_title": {"type": "string"},
                         "entry_source": enum("catalogue", "manual"),
                         "matches_curriculum": {"type": "boolean", "description": "Course code exists in the student's pinned curriculum version."},
                         "attempts": arr(R("CourseAttempt")), "updated_at": TS,
                         "row_version": {"type": "integer", "minimum": 1, "description": "Also incremented when any of its attempts changes."}},
                        ["id", "course_code", "course_title", "entry_source", "matches_curriculum", "attempts", "updated_at", "row_version"])
S["CourseRecordCreate"] = obj({"course_code": COURSE_CODE, "course_title": {"type": "string", "minLength": 1, "maxLength": 160},
                               "entry_source": enum("catalogue", "manual"),
                               "first_attempt": R("CourseAttemptWrite")}, ["course_code", "course_title", "entry_source"])
S["CourseRecordUpdate"] = obj({"course_title": {"type": "string", "minLength": 1, "maxLength": 160}})
S["CompletionRecord"] = obj({"id": UUID, "curriculum_version_id": UUID, "requirement_code": {"type": "string"}, "requirement_type": enum("internship", "capstone", "practical", "other"),
                             "status": enum("incomplete", "in_progress", "completed", "unresolved"), "completed_on": nullable(DATE),
                             "evidence_origin": enum("student_entered", "verified"), "note": nullable({"type": "string", "maxLength": 500}), "updated_at": TS,
                             "applies_to_pinned_curriculum": {"type": "boolean", "description": "False when declared for another curriculum version; such records are ignored by graduation assessment (PA-04)."},
                             "row_version": {"type": "integer", "minimum": 1}},
                            ["id", "curriculum_version_id", "requirement_code", "requirement_type", "status", "completed_on", "evidence_origin", "note", "updated_at", "applies_to_pinned_curriculum", "row_version"])
S["CompletionRecordWrite"] = obj({"requirement_code": {"type": "string", "pattern": "^[A-Za-z0-9_-]{1,32}$"},
                                  "requirement_type": enum("internship", "capstone", "practical", "other"),
                                  "status": enum("incomplete", "in_progress", "completed", "unresolved"),
                                  "completed_on": nullable(DATE), "note": nullable({"type": "string", "maxLength": 500})},
                                 ["requirement_code", "requirement_type", "status"],
                                 desc="completed_on required when status = completed. The server binds the record to the student's currently pinned curriculum version; requirement_code must exist there as a non-course requirement (422 otherwise). Updating a record re-binds it to the pinned version after the same check.")
# ---------------------------------------------------------------- M4
S["TimetableSlot"] = obj({"id": UUID, "course_record_id": UUID, "course_code": COURSE_CODE, "academic_period_id": UUID,
                          "day_of_week": {"type": "integer", "minimum": 1, "maximum": 7, "description": "ISO 8601, 1 = Monday"},
                          "start_time": TIME, "end_time": TIME, "location": nullable({"type": "string", "maxLength": 80}),
                          "has_conflict": {"type": "boolean"}, "row_version": {"type": "integer", "minimum": 1}},
                         ["id", "course_record_id", "course_code", "academic_period_id", "day_of_week", "start_time", "end_time", "location", "has_conflict", "row_version"])
S["TimetableSlotWrite"] = obj({"course_record_id": UUID, "academic_period_id": UUID, "day_of_week": {"type": "integer", "minimum": 1, "maximum": 7},
                               "start_time": TIME, "end_time": TIME, "location": nullable({"type": "string", "maxLength": 80})},
                              ["course_record_id", "academic_period_id", "day_of_week", "start_time", "end_time"],
                              desc="end_time must be later than start_time (422, FR-05). Overlaps are saved and flagged, not rejected (13.2).")
S["Conflict"] = obj({"slot_a_id": UUID, "slot_b_id": UUID, "day_of_week": {"type": "integer"},
                     "overlap_start": TIME, "overlap_end": TIME}, ["slot_a_id", "slot_b_id", "day_of_week", "overlap_start", "overlap_end"],
                    desc="Conflict iff same student, period and day and start_a < end_b and start_b < end_a (BR-04). Adjacent slots never conflict.")
S["TimetableView"] = obj({"academic_period_id": UUID, "slots": arr(R("TimetableSlot")), "conflicts": arr(R("Conflict"))},
                         ["academic_period_id", "slots", "conflicts"])
S["SlotWriteResult"] = obj({"slot": R("TimetableSlot"), "conflicts": arr(R("Conflict")),
                            "affected_saved_plan_ids": arr(UUID, description="Saved plans with sessions that now overlap a class (PA-05). The change is saved; the plans show revalidation.status = conflicts_with_current_timetable.")},
                           ["slot", "conflicts", "affected_saved_plan_ids"])
# ---------------------------------------------------------------- M6
S["ExcludedAttempt"] = obj({"attempt_id": UUID, "course_code": COURSE_CODE, "letter_grade": nullable(LETTER),
                            "reason": enum("grade_pending", "grade_code_unknown", "gpa_inclusion_unresolved", "coefficient_unresolved",
                                           "repeat_policy_unresolved", "excluded_by_rule", "superseded_by_later_attempt")},
                           ["attempt_id", "course_code", "reason"])
S["GpaValue"] = obj({"value": {"type": "string", "pattern": "^[0-4]\\.[0-9]{10}$", "description": "Exact quotient to 10 decimal places, decimal string (no float). Eligibility checks compare this value with Decimal arithmetic."},
                     "display": {"type": "string", "examples": ["3.07"], "description": "Rounded by the grading policy for display only; never used for eligibility (PA-03)."}, "weighted_points": {"type": "number"}, "gpa_ects": {"type": "number"}},
                    ["value", "display", "weighted_points", "gpa_ects"])
S["PartialGpaEstimate"] = obj({"estimate": R("GpaValue"), "excluded_attempts": arr(R("ExcludedAttempt")),
                               "provisional_facts_used": arr({"type": "string", "examples": ["AA.coefficient", "repeat_policy"]},
                                                             description="Provisional (stated but unverified) facts and policies applied in the estimate. Unresolved facts are never applied."),
                               "warning": {"type": "string", "examples": ["Partial estimate only. Not a complete GPA and never used for graduation assessment."]},
                               "is_complete": {"type": "boolean", "const": False}}, ["estimate", "excluded_attempts", "provisional_facts_used", "warning", "is_complete"],
                              desc="Labelled estimate, separate from the GPA. Never used by graduation assessment.")
S["GpaResult"] = obj({
    "scope": enum("cumulative", "semester"), "academic_period_id": nullable(UUID),
    "status": enum("available", "unavailable"),
    "gpa": {"anyOf": [R("GpaValue"), {"type": "null"}], "description": "Complete advisory GPA. Null unless status = available."},
    "unavailable_reasons": arr(enum("no_published_grading_scheme", "no_eligible_credits", "unresolved_grade_affects_gpa",
                                    "unverified_grade_rule_affects_gpa", "unverified_repeat_policy_affects_gpa")),
    "partial_estimate": {"allOf": [R("PartialGpaEstimate")],
                         "description": "Optional. Present only when status = unavailable and at least one attempt can be estimated from verified or provisional facts (C-03, PA-03). Absent otherwise."},
    "excluded_attempts": arr(R("ExcludedAttempt"), description="Attempts not counted, with reasons (also when available, e.g. pending grades)."),
    "provisional_policies": arr(enum("rounding", "repeat_policy", "semester_repeat_policy"), description="Policies applied that are provisional; display only (e.g. rounding) does not block availability."),
    "grading_scheme": {"anyOf": [R("ReferenceStamp"), {"type": "null"}]}, "advisory": R("Advisory")},
    ["scope", "status", "gpa", "unavailable_reasons", "excluded_attempts", "provisional_policies", "grading_scheme", "advisory"])
S["GpaResult"]["allOf"] = [
    {"if": {"properties": {"status": {"const": "available"}}},
     "then": {"properties": {"gpa": R("GpaValue"), "unavailable_reasons": {"maxItems": 0}}, "not": {"required": ["partial_estimate"]}},
     "else": {"properties": {"gpa": {"type": "null"}, "unavailable_reasons": {"minItems": 1}}}}]
S["GpaResult"]["description"] = "status is available or unavailable only. gpa is null when unavailable. partial_estimate is a separate optional object (PA-03)."
S["RequirementResult"] = obj({
    "requirement_code": {"type": "string"},
    "requirement_type": enum("compulsory_course", "elective_group", "internship", "capstone", "practical", "other", "total_ects", "min_gpa"),
    "description": {"type": "string"}, "status": enum("satisfied", "outstanding", "unresolved"),
    "required": nullable({"type": "string", "examples": ["240 ECTS"]}), "achieved": nullable({"type": "string", "examples": ["180 ECTS"]}),
    "evidence_origin": nullable(enum("student_entered", "verified", "derived")),
    "reason": nullable({"type": "string", "examples": ["depends_on_unresolved_course", "allocation_search_limit", "complete_gpa_required", "rounding_may_affect_threshold", "requirement_not_verified", "alternative_allocations_possible"]}),
    "allocated_course_codes": arr(COURSE_CODE, description="Student course codes used for this requirement in the reported allocation (one deterministic optimal allocation, PA-18). Each course appears in at most one requirement; the requirement status is computed from exactly these courses. A course with confirmed ineligible credit never appears (PA-17). Empty when the allocation search limit was reached.")},
    ["requirement_code", "requirement_type", "description", "status"])
S["GraduationAssessment"] = obj({
    "status": enum("estimated_satisfied", "outstanding", "unresolved", "unavailable"),
    "unavailable_reason": nullable(enum("no_curriculum_selected", "curriculum_not_available", "no_published_grading_scheme")),
    "credit_progress": {"anyOf": [obj({"eligible_completed_ects": {"type": "number", "description": "Certain credits only (verified completion, credit and match)."},
                                       "unresolved_ects": {"type": "number", "description": "Credits that may count once open facts are resolved; never included in percent."},
                                       "required_ects": {"type": "number"},
                                       "percent": {"type": "number"}, "outstanding_ects": {"type": "number"}},
                                      ["eligible_completed_ects", "unresolved_ects", "required_ects", "percent", "outstanding_ects"]), {"type": "null"}]},
    "cumulative_gpa_status": enum("available", "unavailable"),
    "requirements": arr(R("RequirementResult")),
    "ignored_completion_records": arr(obj({"completion_record_id": UUID, "requirement_code": {"type": "string"},
                                           "reason": enum("declared_for_other_curriculum_version", "requirement_not_in_curriculum")},
                                          ["completion_record_id", "requirement_code", "reason"])),
    "outstanding_count": {"type": "integer"}, "unresolved_count": {"type": "integer"},
    "curriculum": {"anyOf": [R("ReferenceStamp"), {"type": "null"}]}, "grading_scheme": {"anyOf": [R("ReferenceStamp"), {"type": "null"}]},
    "advisory": R("Advisory")},
    ["status", "unavailable_reason", "credit_progress", "cumulative_gpa_status", "requirements", "ignored_completion_records", "outstanding_count", "unresolved_count",
     "curriculum", "grading_scheme", "advisory"],
    desc="Section 37 statuses. Never estimated_satisfied while any condition is unresolved; uses only the complete GPA (C-03). Course requirements use an exact bounded allocation, so overlapping elective groups never produce a false outstanding result (PA-04).")
# ---------------------------------------------------------------- M9
S["AssistantQuestion"] = obj({"question": {"type": "string", "minLength": 5, "maxLength": 1000},
                              "language": enum("en", default="en")}, ["question"])
S["Citation"] = obj({"citation_id": {"type": "string", "examples": ["C1"]}, "section_id": UUID, "section_key": {"type": "string", "examples": ["ART-30"]},
                     "article_no": nullable({"type": "string"}), "heading": nullable({"type": "string"}),
                     "quote": {"type": "string", "maxLength": 400, "description": "Verbatim excerpt verified to occur in the section text."},
                     "document_title": {"type": "string"}, "document": R("ReferenceStamp"),
                     "source_url": nullable({"type": "string"}), "retrieval_score": {"type": "number"}},
                    ["citation_id", "section_id", "section_key", "quote", "document_title", "document", "retrieval_score"])
S["Claim"] = obj({"claim_id": {"type": "string", "pattern": "^K[0-9]{1,2}$"}, "text": {"type": "string", "minLength": 1, "maxLength": 600},
                  "citation_ids": arr({"type": "string", "pattern": "^C[0-9]{1,2}$"}, minItems=1, uniqueItems=True)},
                 ["claim_id", "text", "citation_ids"],
                 desc="One atomic statement proposed by the model and accepted only after every check passed for each of its citations.")
S["RetrievedPassage"] = obj({"passage_id": {"type": "string", "pattern": "^P[0-9]{1,2}$"}, "section_id": UUID, "section_key": {"type": "string"},
                             "article_no": nullable({"type": "string"}), "heading": nullable({"type": "string"}),
                             "excerpt": {"type": "string", "maxLength": 1200, "description": "Verbatim text from the section (no generated text)."},
                             "document_title": {"type": "string"}, "document": R("ReferenceStamp"), "retrieval_score": {"type": "number"}},
                            ["passage_id", "section_id", "section_key", "excerpt", "document_title", "document", "retrieval_score"],
                            desc="Retrieved source text shown in degraded mode. It is NOT an answer and NOT a citation of a generated claim.")
S["GroundingChecks"] = obj({
    "retrieval_relevance": enum("passed", "failed"), "source_status": enum("passed", "failed"),
    "applicability": enum("passed", "failed"), "evidence_sufficiency": enum("passed", "failed", "not_evaluated"),
    "citation_integrity": enum("passed", "failed", "not_evaluated"), "quote_support": enum("passed", "failed", "not_evaluated"),
    "numeric_consistency": enum("passed", "failed", "not_evaluated"), "conflict_check": enum("none_detected", "conflict_detected", "not_evaluated")},
    ["retrieval_relevance", "source_status", "applicability", "evidence_sufficiency", "citation_integrity", "quote_support", "numeric_consistency", "conflict_check"],
    desc="Outcome of each safeguard (C-04). Passing all checks does not prove semantic correctness.")
S["AssistantAnswer"] = obj({
    "answer_status": enum("answered", "insufficient_evidence", "conflicting_evidence", "clarification_needed", "degraded_cited_passages"),
    "generation_mode": enum("llm_grounded", "fallback_cited_passages", "none",
                            description="llm_grounded: the local model generated output that was validated (the only mode that satisfies FR-11). fallback_cited_passages: degraded mode, no generation (C-02). none: rejected before generation (no relevant applicable section), the model was not called."),
    "answer_text": nullable({"type": "string", "description": "Constructed by the server from the validated claims only: each claim text followed by its citation markers, joined by a space, e.g. 'Claim text [C1]'. Free text from the model is never displayed (PA-06)."}),
    "claims": arr(R("Claim")),
    "citations": arr(R("Citation"), description="Exactly the citations referenced by claims or by conflict.citation_ids; no unreferenced citations."),
    "retrieved_passages": arr(R("RetrievedPassage"), description="Only in degraded mode; empty otherwise."),
    "conflict": {"anyOf": [obj({"citation_ids": arr({"type": "string"}, minItems=2), "explanation": {"type": "string"}},
                               ["citation_ids", "explanation"]), {"type": "null"}]},
    "clarification_question": nullable({"type": "string"}),
    "degradation_reason": nullable(enum("provider_timeout", "provider_error", "provider_disabled", "output_invalid", "checks_unavailable")),
    "uncertainty_notice": nullable({"type": "string", "examples": ["The approved sources do not answer this question. Contact the Student Affairs Office or your advisor."]}),
    "checks": R("GroundingChecks"), "advisory": R("Advisory")},
    ["answer_status", "generation_mode", "answer_text", "claims", "citations", "retrieved_passages", "conflict", "clarification_question", "degradation_reason", "uncertainty_notice", "checks", "advisory"],
    desc="Nothing in this exchange is persisted (PR-17). Status-specific rules are enforced by the allOf conditions below; cross-references (claim citation_ids, conflict citation_ids) are checked by the backend and by gen/check_semantics.py.")
def _when(status, then): return {"if": {"properties": {"answer_status": {"const": status}}}, "then": then}
NONE_ = {"maxItems": 0}
S["AssistantAnswer"]["allOf"] = [
    _when("answered", {"properties": {"generation_mode": {"const": "llm_grounded"}, "answer_text": {"type": "string", "minLength": 1},
                                      "claims": {"minItems": 1}, "citations": {"minItems": 1}, "retrieved_passages": NONE_,
                                      "conflict": {"type": "null"}, "degradation_reason": {"type": "null"}}}),
    _when("insufficient_evidence", {"properties": {"generation_mode": {"enum": ["none", "llm_grounded"]}, "answer_text": {"type": "null"},
                                                   "claims": NONE_, "citations": NONE_, "retrieved_passages": NONE_, "conflict": {"type": "null"},
                                                   "uncertainty_notice": {"type": "string"}}}),
    _when("conflicting_evidence", {"properties": {"generation_mode": {"const": "llm_grounded"}, "answer_text": {"type": "null"}, "claims": NONE_,
                                                  "citations": {"minItems": 2}, "retrieved_passages": NONE_,
                                                  "conflict": {"type": "object"}, "uncertainty_notice": {"type": "string"}}}),
    _when("clarification_needed", {"properties": {"generation_mode": {"const": "llm_grounded"}, "answer_text": {"type": "null"}, "claims": NONE_,
                                                  "citations": NONE_, "retrieved_passages": NONE_, "clarification_question": {"type": "string"}}}),
    _when("degraded_cited_passages", {"properties": {"generation_mode": {"const": "fallback_cited_passages"}, "answer_text": {"type": "null"},
                                                     "claims": NONE_, "citations": NONE_, "retrieved_passages": {"minItems": 1},
                                                     "degradation_reason": {"type": "string"}, "uncertainty_notice": {"type": "string"}}}),
]
# ---------------------------------------------------------------- M10
S["AvailabilityWindow"] = obj({"day_of_week": {"type": "integer", "minimum": 1, "maximum": 7}, "start_time": TIME, "end_time": TIME},
                              ["day_of_week", "start_time", "end_time"])
S["CoursePriority"] = obj({"course_record_id": UUID, "weight": {"type": "integer", "minimum": 1, "maximum": 5},
                           "target_minutes_per_week": nullable({"type": "integer", "minimum": 0, "maximum": 1800})}, ["course_record_id", "weight"])
S["PlanParameters"] = obj({"availability": arr(R("AvailabilityWindow"), minItems=1, maxItems=28),
                           "priorities": arr(R("CoursePriority"), minItems=1, maxItems=15),
                           "session_minutes": {"type": "integer", "minimum": 30, "maximum": 180, "default": 60},
                           "break_minutes": {"type": "integer", "minimum": 0, "maximum": 60, "default": 15},
                           "max_minutes_per_day": {"type": "integer", "minimum": 30, "maximum": 720, "default": 180},
                           "excluded_dates": arr(DATE, maxItems=60)},
                          ["availability", "priorities"], desc="Planner inputs (resolves RA-12; pending BA confirmation). Each course_record_id may appear once in priorities (422 duplicate_course_priority). Courses with target_minutes_per_week are served first; the remaining time is shared by weight among courses without a target (Blueprint 6.4).")
S["StudySession"] = obj({"id": UUID, "study_plan_id": UUID, "session_date": DATE, "start_time": TIME, "end_time": TIME, "course_record_id": nullable(UUID),
                         "activity": {"type": "string"}, "origin": enum("generated", "manual"),
                         "conflicts_with_timetable": {"type": "boolean", "description": "Recomputed on every read against the current timetable (PA-05)."}},
                        ["id", "study_plan_id", "session_date", "start_time", "end_time", "course_record_id", "activity", "origin", "conflicts_with_timetable"])
S["StudySessionWrite"] = obj({"session_date": DATE, "start_time": TIME, "end_time": TIME, "course_record_id": nullable(UUID),
                              "activity": {"type": "string", "minLength": 1, "maxLength": 200}},
                             ["session_date", "start_time", "end_time", "activity"])
S["PlanIssue"] = obj({"code": enum("overlaps_class", "overlaps_session", "outside_plan_dates", "exceeds_daily_limit", "unmet_target", "outside_availability", "insufficient_time"),
                      "severity": enum("error", "warning"), "session_id": nullable(UUID), "detail": {"type": "string"}},
                     ["code", "severity", "detail"])
S["StudyPlan"] = obj({"id": UUID, "academic_period_id": UUID, "title": {"type": "string"}, "start_date": DATE, "end_date": DATE,
                      "status": enum("draft", "saved"), "parameters": R("PlanParameters"), "sessions": arr(R("StudySession")),
                      "issues": arr(R("PlanIssue")),
                      "revalidation": obj({"status": enum("valid", "conflicts_with_current_timetable"), "checked_at": TS,
                                           "conflicting_session_ids": arr(UUID)}, ["status", "checked_at", "conflicting_session_ids"],
                                          desc="Computed on every read. A saved plan stays saved when the timetable changes; the UI shows a banner and offers Revise (PA-05)."),
                      "row_version": {"type": "integer", "minimum": 1, "description": "Also incremented by any session change."},
                      "generated_at": nullable(TS), "saved_at": nullable(TS), "advisory": R("Advisory")},
                     ["id", "academic_period_id", "title", "start_date", "end_date", "status", "parameters", "sessions", "issues", "revalidation", "row_version", "advisory"])
S["StudyPlanCreate"] = obj({"academic_period_id": UUID, "title": {"type": "string", "minLength": 1, "maxLength": 120},
                            "start_date": DATE, "end_date": DATE, "parameters": R("PlanParameters")},
                           ["academic_period_id", "title", "start_date", "end_date", "parameters"],
                           desc="Plan dates must lie inside the period; the period must have start and end dates (422 PERIOD_DATES_REQUIRED). Max 56 days.")
S["StudyPlanUpdate"] = obj({"title": {"type": "string", "minLength": 1, "maxLength": 120}, "parameters": R("PlanParameters")})
S["StudyPlanSummary"] = obj({"id": UUID, "title": {"type": "string"}, "start_date": DATE, "end_date": DATE, "status": enum("draft", "saved"),
                             "session_count": {"type": "integer"}, "revalidation_status": enum("valid", "conflicts_with_current_timetable")},
                            ["id", "title", "start_date", "end_date", "status", "session_count", "revalidation_status"])
# ---------------------------------------------------------------- M11
S["Dashboard"] = obj({
    "current_period": {"anyOf": [R("AcademicPeriod"), {"type": "null"}]},
    "current_courses": arr(obj({"course_record_id": UUID, "course_code": COURSE_CODE, "course_title": {"type": "string"},
                                "grade_state": enum("pending", "graded"), "letter_grade": nullable(LETTER)},
                               ["course_record_id", "course_code", "course_title", "grade_state"])),
    "cumulative_gpa": R("GpaResult"),
    "timetable_conflict_count": nullable({"type": "integer"}),
    "graduation": obj({"status": enum("estimated_satisfied", "outstanding", "unresolved", "unavailable"),
                       "credit_percent": nullable({"type": "number"}), "outstanding_count": {"type": "integer"}, "unresolved_count": {"type": "integer"}},
                      ["status", "credit_percent", "outstanding_count", "unresolved_count"]),
    "next_study_sessions": arr(R("StudySession"), maxItems=5, description="From saved plans via M10.get_next_sessions (M11 -> M10, PA-01). Sessions conflicting with the current timetable are flagged, not hidden."),
    "advisory": R("Advisory")},
    ["current_period", "current_courses", "cumulative_gpa", "timetable_conflict_count", "graduation", "next_study_sessions", "advisory"],
    desc="Computed on request; nothing stored (ADR-010). Missing data shows as unavailable, never fabricated (UC-09).")
# ---------------------------------------------------------------- M5 admin
S["ReferenceVersion"] = obj({
    "id": UUID, "kind": enum("grading_scheme", "curriculum", "regulation"), "reference_key": {"type": "string"},
    "version_label": {"type": "string"}, "status": enum("draft", "verified", "published", "archived"), "is_synthetic": {"type": "boolean"},
    "effective_from": nullable(DATE), "effective_to": nullable(DATE), "source_url": nullable({"type": "string"}),
    "source_citation": nullable({"type": "string"}), "verified_by_name": nullable({"type": "string"}),
    "verification_evidence": nullable({"type": "string"}), "verified_at": nullable(TS), "published_at": nullable(TS),
    "archived_at": nullable(TS), "supersedes_id": nullable(UUID), "row_version": {"type": "integer"},
    "content_summary": obj({"item_count": {"type": "integer"}, "unresolved_items": {"type": "integer"}, "provisional_items": {"type": "integer"}},
                           ["item_count", "unresolved_items", "provisional_items"]),
    "allowed_actions": arr(enum("edit", "verify", "return_to_draft", "publish", "archive", "delete", "copy"))},
    ["id", "kind", "reference_key", "version_label", "status", "is_synthetic", "row_version", "content_summary", "allowed_actions"])
S["ReferenceVersionCreate"] = obj({"kind": enum("grading_scheme", "curriculum", "regulation"),
                                   "reference_key": {"type": "string", "pattern": "^[A-Za-z0-9._-]{2,64}$"},
                                   "version_label": {"type": "string", "minLength": 1, "maxLength": 64}, "is_synthetic": {"type": "boolean", "default": False},
                                   "copy_from_version_id": nullable(UUID), "effective_from": nullable(DATE), "effective_to": nullable(DATE),
                                   "source_url": nullable({"type": "string", "maxLength": 500}), "source_citation": nullable({"type": "string", "maxLength": 500})},
                                  ["kind", "reference_key", "version_label"], desc="Creates a draft; optionally copies content from an existing version.")
S["ReferenceVersionMetadataUpdate"] = obj({"version_label": {"type": "string", "minLength": 1, "maxLength": 64}, "is_synthetic": {"type": "boolean"},
                                           "effective_from": nullable(DATE), "effective_to": nullable(DATE),
                                           "source_url": nullable({"type": "string", "maxLength": 500}), "source_citation": nullable({"type": "string", "maxLength": 500})})
S["GradingSchemeContent"] = obj({"kind": {"const": "grading_scheme"}, "policy": R("GradingPolicy"), "grades": arr(R("GradeDefinition"), minItems=1, maxItems=40)},
                                ["kind", "policy", "grades"])
S["CurriculumHeader"] = obj({"program_code": {"type": "string", "pattern": "^[A-Za-z0-9-]{3,20}$"}, "program_name": {"type": "string"},
                             "language": enum("en", "tr"), "cohort_label": {"type": "string"},
                             "required_total_ects": {"type": "number", "exclusiveMinimum": 0}, "total_ects_status": INTERP,
                             "min_graduation_gpa": {"type": "number", "minimum": 0, "maximum": 4}, "min_gpa_status": INTERP},
                            ["program_code", "program_name", "language", "cohort_label", "required_total_ects", "total_ects_status", "min_graduation_gpa", "min_gpa_status"])
S["CurriculumContent"] = obj({
    "kind": {"const": "curriculum"}, "curriculum": R("CurriculumHeader"),
    "courses": arr(obj({"course_code": COURSE_CODE, "title": {"type": "string"}, "ects": {"type": "number", "exclusiveMinimum": 0, "maximum": 60},
                        "recommended_semester": nullable({"type": "integer", "minimum": 1, "maximum": 12}),
                        "course_type": enum("compulsory", "elective", "other")}, ["course_code", "title", "ects", "course_type"]), maxItems=400),
    "elective_groups": arr(obj({"group_code": {"type": "string"}, "name": {"type": "string"},
                                "required_ects": nullable({"type": "number"}), "required_course_count": nullable({"type": "integer"}),
                                "course_codes": arr(COURSE_CODE)}, ["group_code", "name", "course_codes"]), maxItems=50),
    "requirements": arr(obj({"requirement_code": {"type": "string"},
                             "requirement_type": enum("compulsory_course", "elective_group", "internship", "capstone", "practical", "other"),
                             "course_code": nullable(COURSE_CODE), "group_code": nullable({"type": "string"}),
                             "description": {"type": "string"}, "evaluation_order": {"type": "integer"},
                             "interpretation_status": INTERP, "source_ref": {"type": "string", "minLength": 1}},
                            ["requirement_code", "requirement_type", "description", "interpretation_status", "source_ref"]), maxItems=400),
    "equivalencies": arr(obj({"from_course_code": COURSE_CODE, "to_course_code": COURSE_CODE, "interpretation_status": INTERP,
                              "source_ref": {"type": "string"}}, ["from_course_code", "to_course_code", "interpretation_status", "source_ref"]))},
    ["kind", "curriculum", "courses", "elective_groups", "requirements"])
S["RegulationContent"] = obj({
    "kind": {"const": "regulation"},
    "document": obj({"title": {"type": "string"}, "language": enum("en", "tr"), "document_url": nullable({"type": "string"}),
                     "effective_date": nullable(DATE), "retrieved_at": nullable(TS), "is_controlling_text": {"type": "boolean"}},
                    ["title", "language", "is_controlling_text"]),
    "sections": arr(obj({"section_key": {"type": "string", "pattern": "^[A-Za-z0-9._-]{1,32}$"}, "article_no": nullable({"type": "string"}),
                         "heading": nullable({"type": "string"}), "page_ref": nullable({"type": "string"}),
                         "body": {"type": "string", "minLength": 1, "maxLength": 20000}, "display_order": {"type": "integer"}},
                        ["section_key", "body", "display_order"]), minItems=1, maxItems=1000)},
    ["kind", "document", "sections"])
S["ReferenceContent"] = {"oneOf": [R("GradingSchemeContent"), R("CurriculumContent"), R("RegulationContent")],
                         "discriminator": {"propertyName": "kind", "mapping": {
                             "grading_scheme": "#/components/schemas/GradingSchemeContent",
                             "curriculum": "#/components/schemas/CurriculumContent",
                             "regulation": "#/components/schemas/RegulationContent"}},
                         "description": "Import format = edit format = export format (one JSON document per version)."}
S["ReferenceImport"] = obj({"metadata": R("ReferenceVersionCreate"), "content": R("ReferenceContent")}, ["metadata", "content"])
S["ContentValidationReport"] = obj({"valid": {"type": "boolean"}, "errors": arr(R("FieldError")), "warnings": arr(R("FieldError")),
                                    "unresolved_items": {"type": "integer"}, "provisional_items": {"type": "integer"}},
                                   ["valid", "errors", "warnings", "unresolved_items", "provisional_items"])
S["VerifyRequest"] = obj({"verified_by_name": {"type": "string", "minLength": 2, "maxLength": 120},
                          "verification_evidence": {"type": "string", "minLength": 2, "maxLength": 500, "examples": ["FF-06_Grade_Coefficients.pdf"]},
                          "source_citation": {"type": "string", "minLength": 2, "maxLength": 500},
                          "confirm_content_matches_source": {"type": "boolean", "const": True}},
                         ["verified_by_name", "verification_evidence", "source_citation", "confirm_content_matches_source"])
S["Health"] = obj({"status": enum("ok", "degraded"), "database": enum("ok", "down"),
                   "llm_provider": enum("ok", "disabled", "unreachable", "model_missing", "not_checked"),
                   "llm_model": nullable({"type": "string", "examples": ["qwen3:4b"]}), "version": {"type": "string"}},
                  ["status", "database", "llm_provider", "llm_model", "version"])

# ---------------------------------------------------------------- examples (V0.2: semantically checked by check_semantics.py)
ADV = {"is_advisory": True, "notice": "Advisory estimate. Not an official university record or decision."}
STAMP_G = {"reference_version_id": "7f1c2b9e-0000-4000-8000-000000000001", "kind": "grading_scheme", "reference_key": "ISU-GRADING",
           "version_label": "synthetic-demo-1", "status": "published", "is_synthetic": True}
STAMP_C = {"reference_version_id": "7f1c2b9e-0000-4000-8000-000000000002", "kind": "curriculum", "reference_key": "SYN-SE-DEMO",
           "version_label": "synthetic-demo-2", "status": "published", "is_synthetic": True}
STAMP_R = {"reference_version_id": "7f1c2b9e-0000-4000-8000-000000000003", "kind": "regulation", "reference_key": "SYN-REG-EN",
           "version_label": "synthetic-demo-1", "status": "published", "is_synthetic": True}
STAMP_R2 = {"reference_version_id": "7f1c2b9e-0000-4000-8000-000000000004", "kind": "regulation", "reference_key": "SYN-FACULTY-DIRECTIVE-EN",
            "version_label": "synthetic-demo-1", "status": "published", "is_synthetic": True}
# Synthetic section texts used by the examples (also loaded by check_semantics.py to verify quotes verbatim)
SYN_SECTIONS = {
    "ART-30": "SYNTHETIC PLACEHOLDER. Article 30. When a student repeats a course, only the grade of the latest attempt is used in the cumulative grade point average; earlier grades remain on the transcript.",
    "DIR-4": "SYNTHETIC PLACEHOLDER. Directive Article 4. When a student repeats a course, the highest grade obtained in any attempt is used in the cumulative grade point average.",
}
# Example 1: complete GPA (G-02): A: BB then CC (6 ECTS), B: AA (5), C: BA (4) -> 46 / 15
EX_GPA_OK = {"scope": "cumulative", "academic_period_id": None, "status": "available",
             "gpa": {"value": "3.0666666667", "display": "3.07", "weighted_points": 46, "gpa_ects": 15},
             "unavailable_reasons": [],
             "excluded_attempts": [{"attempt_id": "5d0e0000-0000-4000-8000-0000000000a1", "course_code": "SWE101", "letter_grade": "BB",
                                    "reason": "superseded_by_later_attempt"}],
             "provisional_policies": ["rounding"], "grading_scheme": STAMP_G, "advisory": ADV}
# Example 2 (G-03): G-01 courses (59 points / 20 ECTS) plus 5 ECTS BI with unresolved GPA inclusion
EX_GPA_UNAV = {"scope": "cumulative", "academic_period_id": None, "status": "unavailable", "gpa": None,
               "unavailable_reasons": ["unresolved_grade_affects_gpa"],
               "partial_estimate": {"estimate": {"value": "2.9500000000", "display": "2.95", "weighted_points": 59, "gpa_ects": 20},
                                    "excluded_attempts": [{"attempt_id": "5d0e0000-0000-4000-8000-0000000000b2", "course_code": "SWE399",
                                                           "letter_grade": "BI", "reason": "gpa_inclusion_unresolved"}],
                                    "provisional_facts_used": [],
                                    "warning": "Partial estimate only. Not a complete GPA and never used for graduation assessment.",
                                    "is_complete": False},
               "excluded_attempts": [{"attempt_id": "5d0e0000-0000-4000-8000-0000000000b2", "course_code": "SWE399",
                                      "letter_grade": "BI", "reason": "gpa_inclusion_unresolved"}],
               "provisional_policies": ["rounding"], "grading_scheme": STAMP_G, "advisory": ADV}
CHECKS_OK = {k: "passed" for k in ["retrieval_relevance", "source_status", "applicability", "evidence_sufficiency", "citation_integrity", "quote_support", "numeric_consistency"]}
CHECKS_OK["conflict_check"] = "none_detected"
NOT_EVAL = {k: "not_evaluated" for k in ["evidence_sufficiency", "citation_integrity", "quote_support", "numeric_consistency", "conflict_check"]}
def cit(cid, key, art, heading, quote, stamp, title, sid, score):
    return {"citation_id": cid, "section_id": sid, "section_key": key, "article_no": art, "heading": heading, "quote": quote,
            "document_title": title, "document": stamp, "source_url": None, "retrieval_score": score}
C1 = cit("C1", "ART-30", "30", "SYNTHETIC: Repeated courses",
         "only the grade of the latest attempt is used in the cumulative grade point average", STAMP_R,
         "Synthetic test regulation (not official text)", "9a9a0000-0000-4000-8000-000000000030", 0.42)
C2 = cit("C2", "DIR-4", "4", "SYNTHETIC: Repeated courses (faculty directive)",
         "the highest grade obtained in any attempt is used in the cumulative grade point average", STAMP_R2,
         "Synthetic faculty directive (not official text)", "9a9a0000-0000-4000-8000-000000000104", 0.39)
K1 = {"claim_id": "K1", "text": "When you repeat a course, only the grade of your latest attempt is used in the cumulative GPA.", "citation_ids": ["C1"]}
EX_ANS = {"answer_status": "answered", "generation_mode": "llm_grounded",
          "answer_text": "When you repeat a course, only the grade of your latest attempt is used in the cumulative GPA. [C1]",
          "claims": [K1], "citations": [C1], "retrieved_passages": [],
          "conflict": None, "clarification_question": None, "degradation_reason": None, "uncertainty_notice": None,
          "checks": CHECKS_OK, "advisory": ADV}
EX_INSUF_PRE = {"answer_status": "insufficient_evidence", "generation_mode": "none", "answer_text": None, "claims": [], "citations": [],
                "retrieved_passages": [], "conflict": None, "clarification_question": None, "degradation_reason": None,
                "uncertainty_notice": "The approved sources do not answer this question. Please contact the Student Affairs Office or your academic advisor.",
                "checks": {**CHECKS_OK, "retrieval_relevance": "failed", **NOT_EVAL}, "advisory": ADV}
EX_INSUF_MODEL = {**EX_INSUF_PRE, "generation_mode": "llm_grounded",
                  "checks": {**CHECKS_OK, "evidence_sufficiency": "failed", "citation_integrity": "not_evaluated", "quote_support": "not_evaluated",
                             "numeric_consistency": "not_evaluated", "conflict_check": "not_evaluated"}}
EX_DEGR = {"answer_status": "degraded_cited_passages", "generation_mode": "fallback_cited_passages", "answer_text": None, "claims": [], "citations": [],
           "retrieved_passages": [{"passage_id": "P1", "section_id": C1["section_id"], "section_key": "ART-30", "article_no": "30",
                                   "heading": C1["heading"], "excerpt": SYN_SECTIONS["ART-30"], "document_title": C1["document_title"],
                                   "document": STAMP_R, "retrieval_score": 0.42}],
           "conflict": None, "clarification_question": None, "degradation_reason": "provider_timeout",
           "uncertainty_notice": "The AI service is unavailable. The passages below were found by search and may be relevant. No answer was generated.",
           "checks": {**CHECKS_OK, **NOT_EVAL}, "advisory": ADV}
EX_CONF = {"answer_status": "conflicting_evidence", "generation_mode": "llm_grounded", "answer_text": None, "claims": [],
           "citations": [C1, C2], "retrieved_passages": [],
           "conflict": {"citation_ids": ["C1", "C2"],
                        "explanation": "Both applicable sources address repeated courses: C1 uses only the latest attempt's grade, C2 uses the highest grade from any attempt. These rules give different results when a later grade is lower."},
           "clarification_question": None, "degradation_reason": None,
           "uncertainty_notice": "The approved sources conflict on this point. Please confirm with the Student Affairs Office.",
           "checks": {**CHECKS_OK, "conflict_check": "conflict_detected"}, "advisory": ADV}
EX_GRAD = {"status": "unresolved", "unavailable_reason": None,
           "credit_progress": {"eligible_completed_ects": 180, "unresolved_ects": 5, "required_ects": 240, "percent": 75.0, "outstanding_ects": 60},
           "cumulative_gpa_status": "available",
           "requirements": [
               {"requirement_code": "TOTAL_ECTS", "requirement_type": "total_ects", "description": "Minimum total ECTS", "status": "outstanding",
                "required": "240 ECTS", "achieved": "180 ECTS (5 ECTS unresolved)", "evidence_origin": "derived", "reason": None, "allocated_course_codes": []},
               {"requirement_code": "INTERNSHIP-1", "requirement_type": "internship", "description": "SYNTHETIC internship requirement",
                "status": "outstanding", "required": None, "achieved": None, "evidence_origin": "student_entered", "reason": "Recorded as in progress",
                "allocated_course_codes": []},
               {"requirement_code": "GRP-A", "requirement_type": "elective_group", "description": "SYNTHETIC one course from group A",
                "status": "satisfied", "required": "1 course", "achieved": "1 course", "evidence_origin": "derived", "reason": None,
                "allocated_course_codes": ["SYN404"]},
               {"requirement_code": "GRP-B", "requirement_type": "elective_group", "description": "SYNTHETIC one course from group B",
                "status": "satisfied", "required": "1 course", "achieved": "1 course", "evidence_origin": "derived", "reason": None,
                "allocated_course_codes": ["SYN403"]},
               {"requirement_code": "C-SYN101", "requirement_type": "compulsory_course", "description": "SYNTHETIC Programming I",
                "status": "unresolved", "required": "SYN101", "achieved": "SYN099 (equivalency not verified)", "evidence_origin": "derived",
                "reason": "depends_on_unresolved_course", "allocated_course_codes": []}],
           "ignored_completion_records": [],
           "outstanding_count": 2, "unresolved_count": 1, "curriculum": STAMP_C, "grading_scheme": STAMP_G, "advisory": ADV}

PLAN_ID = "6b6b0000-0000-4000-8000-000000000001"
EX_SESS = {"id": "6c6c0000-0000-4000-8000-000000000001", "study_plan_id": PLAN_ID, "session_date": "2026-12-01", "start_time": "19:00", "end_time": "20:00",
           "course_record_id": "1a1a0000-0000-4000-8000-000000000001", "activity": "Revise UML sequence diagrams", "origin": "generated", "conflicts_with_timetable": False}
EX_SESS_BAD = {**EX_SESS, "id": "6c6c0000-0000-4000-8000-000000000002", "session_date": "2026-12-02", "start_time": "13:00", "end_time": "14:00",
               "conflicts_with_timetable": True}
EX_PLAN = {"id": PLAN_ID, "academic_period_id": "3c3c0000-0000-4000-8000-000000000001", "title": "Week 10 revision", "start_date": "2026-11-30",
           "end_date": "2026-12-06", "status": "saved",
           "parameters": {"availability": [{"day_of_week": 2, "start_time": "18:00", "end_time": "21:00"}, {"day_of_week": 3, "start_time": "12:00", "end_time": "15:00"}],
                          "priorities": [{"course_record_id": "1a1a0000-0000-4000-8000-000000000001", "weight": 3, "target_minutes_per_week": None}],
                          "session_minutes": 60, "break_minutes": 15, "max_minutes_per_day": 180, "excluded_dates": []},
           "sessions": [EX_SESS, EX_SESS_BAD],
           "issues": [{"code": "overlaps_class", "severity": "error", "session_id": EX_SESS_BAD["id"],
                       "detail": "Wednesday 13:00-14:00 now overlaps the SYN307 class added after this plan was saved."}],
           "revalidation": {"status": "conflicts_with_current_timetable", "checked_at": "2026-11-29T16:00:00Z", "conflicting_session_ids": [EX_SESS_BAD["id"]]},
           "row_version": 7, "generated_at": "2026-11-28T10:00:00Z", "saved_at": "2026-11-28T10:05:00Z", "advisory": ADV}
EX_DASH = {"current_period": {"id": "3c3c0000-0000-4000-8000-000000000001", "academic_year": "2026-2027", "term": "fall", "start_date": "2026-09-21",
                              "end_date": "2027-01-15", "dates_are_synthetic": True, "row_version": 1},
           "current_courses": [{"course_record_id": "1a1a0000-0000-4000-8000-000000000001", "course_code": "SYN307", "course_title": "SYNTHETIC Systems Analysis and Design",
                                "grade_state": "pending", "letter_grade": None}],
           "cumulative_gpa": EX_GPA_UNAV, "timetable_conflict_count": 1,
           "graduation": {"status": "unresolved", "credit_percent": 75.0, "outstanding_count": 2, "unresolved_count": 1},
           "next_study_sessions": [EX_SESS, EX_SESS_BAD], "advisory": ADV}

def J(example=None, schema=None, examples=None):
    c = {"schema": schema}
    if example is not None: c["example"] = example
    if examples: c["examples"] = {k: {"value": v} for k, v in examples.items()}
    return {"application/json": c}

# ---------------------------------------------------------------- paths
P = {}
def op(path, method, op_id, summary, module, roles, fr, tc, ok_code="200", ok=None, body=None, params=None,
       errors=("401", "422"), desc=None, ok_desc="OK", ownership=None, csrf=None, headers=None):
    o = {"operationId": op_id, "summary": summary, "tags": [module],
         "x-module": module.split()[0], "x-roles": roles, "x-requirements": fr, "x-test-cases": tc}
    if ownership: o["x-ownership"] = ownership
    if desc: o["description"] = desc
    unsafe = method in ("post", "put", "patch", "delete")
    if roles == ["public"]:
        o["security"] = []
    else:
        o["security"] = [{"sessionCookie": [], "csrfHeader": []}] if (unsafe if csrf is None else csrf) else [{"sessionCookie": []}]
    if params: o["parameters"] = params
    if body: o["requestBody"] = {"required": True, "content": body}
    resp = {}
    if ok_code == "204": resp["204"] = {"description": ok_desc}
    else:
        resp[ok_code] = {"description": ok_desc, "content": ok}
        if headers: resp[ok_code]["headers"] = headers
    errs = set(errors)
    if params and IFM in params: errs |= {"412", "428"}
    if method in ("post", "put", "patch", "delete"): errs.add("403")
    if ok_code != "204" and headers is None and params and IFM in params: headers = ETAG
    if ok_code != "204" and headers: resp[ok_code]["headers"] = headers
    for e in sorted(errs):
        resp[e] = RESP({"400": "BadRequest", "401": "Unauthenticated", "403": "Forbidden", "404": "NotFound", "409": "Conflict",
                        "412": "PreconditionFailed", "428": "PreconditionRequired", "422": "ValidationFailed", "429": "RateLimited"}[e])
    o["responses"] = resp
    P.setdefault(path, {})[method] = o

ID = lambda n, d: {"name": n, "in": "path", "required": True, "schema": UUID, "description": d}
OWN = "Resource must belong to the current student; otherwise 404 (no existence disclosure). Enforced by ownership-scoped repository (ASR-01)."
IFM = {"$ref": "#/components/parameters/IfMatch"}
ETAG = {"ETag": {"schema": {"type": "string", "pattern": "^\"[1-9][0-9]*\"$", "examples": ["\"5\""]},
                 "description": "Strong ETag: the resource row_version in double quotes, e.g. \"5\" (PA-02). Weak ETags are never issued or accepted."}}

# M1
op("/auth/login", "post", "login", "Sign in and create a revocable server-side session", "M1 Identity and Access", ["public"], ["FR-01", "PR-05"], ["TC-01", "ATC-SEC-01", "ATC-SEC-02", "ATC-SEC-03"],
   ok=J(None, R("SessionInfo")), body=J({"email": "student1@example.test", "password": "synthetic-demo-password"}, R("LoginRequest")),
   errors=("401", "403", "422", "429"),
   desc=("Login CSRF protection (no session exists yet): the request must carry an Origin header equal to APP_ORIGIN (or, if Origin is absent, "
         "Sec-Fetch-Site: same-origin) and Content-Type: application/json; otherwise 403 ORIGIN_REJECTED. On success any existing session cookie is "
         "discarded, a new session id and a new session-bound CSRF token are issued (session fixation protection), and the cookies sua_session "
         "(HttpOnly, SameSite=Lax, Path=/, Secure) and sua_csrf (readable, SameSite=Lax, Path=/, Secure) are set. "
         "Wrong password, unknown e-mail, disabled account and temporarily locked account all return the same 401 INVALID_CREDENTIALS with the same "
         "body and comparable timing (a dummy Argon2id verification runs for unknown e-mails), so the response never reveals whether an account exists "
         "or is locked. Lockout: 5 consecutive failures within 15 min lock the account for 15 min (logged as account_locked; not disclosed). "
         "Rate limit: 20 attempts per 15 min per client IP, 429 regardless of account."))
op("/auth/logout", "post", "logout", "Revoke the current session", "M1 Identity and Access", ["student", "admin"], ["FR-01"], ["TC-01", "TC-21"],
   ok_code="204", errors=(),
   desc=("Requires a valid X-CSRF-Token bound to the current session and an allowed Origin; otherwise 403 CSRF_FAILED and the session stays active. "
         "With no valid session (absent, expired or already revoked cookie) the call is idempotent: 204 and the cookies are cleared. "
         "On success sets auth_session.revoked_at and clears both cookies; any later request with the old cookie returns 401 (TC-21)."))
op("/auth/session", "get", "getSession", "Current session, user and CSRF token", "M1 Identity and Access", ["student", "admin"], ["FR-01"], ["TC-01", "TC-21"],
   ok=J(None, R("SessionInfo")), errors=("401",),
   desc="401 when the session is absent, revoked, idle for more than 30 min or older than 8 h. Each authenticated request extends the idle expiry (written at most once per minute); the absolute expiry never moves.")
# M2
op("/me/profile", "get", "getProfile", "Get own academic profile", "M2 Student Profile", ["student"], ["FR-09", "FR-16", "BDE-02"], ["TC-09", "TC-17"],
   ok=J(None, R("Profile")), errors=("401", "403"), ownership="Implicit: current student only.", headers=ETAG)
op("/me/profile", "patch", "updateProfile", "Update own profile and pin a published curriculum version", "M2 Student Profile", ["student"], ["FR-09", "BDE-02"], ["TC-09"],
   params=[IFM], ok=J(None, R("Profile")), body=J(None, R("ProfileUpdate")), errors=("401", "403", "422"), ownership="Implicit: current student only.")
# M5 read
op("/academic-periods", "get", "listAcademicPeriods", "List academic periods", "M5 Academic Reference", ["student", "admin"], ["FR-02", "FR-05", "BDE-05"], ["TC-02", "TC-04"],
   ok=J(None, arr(R("AcademicPeriod"))), errors=("401",))
op("/curricula", "get", "listPublishedCurricula", "List published curriculum versions for profile selection", "M5 Academic Reference", ["student", "admin"], ["FR-09", "BR-05"], ["TC-09"],
   ok=J(None, arr(R("CurriculumSummary"))), errors=("401",))
op("/curricula/{versionId}/courses", "get", "listCurriculumCourses", "Course catalogue of a published or archived curriculum version", "M5 Academic Reference", ["student", "admin"], ["FR-02", "FR-09"], ["TC-02", "TC-09"],
   params=[ID("versionId", "Curriculum reference_version id"), {"name": "q", "in": "query", "required": False, "schema": {"type": "string", "maxLength": 60}}],
   ok=J(None, arr(R("CurriculumCourse"))), errors=("401", "404"))
op("/grading-schemes/current", "get", "getCurrentGradingScheme", "Published grading scheme (grades, coefficients, inclusion, provisional flags)", "M5 Academic Reference", ["student", "admin"], ["FR-03", "FR-07", "FR-08", "BR-02"], ["TC-03", "TC-07"],
   ok=J(None, R("GradingSchemeView")), errors=("401", "404"))
# M3
op("/me/course-records", "get", "listCourseRecords", "List own course records with attempts", "M3 Academic Records", ["student"], ["FR-02", "FR-03"], ["TC-02", "TC-17"],
   params=[{"name": "periodId", "in": "query", "required": False, "schema": UUID, "description": "Only records with an attempt in this period"}],
   ok=J(None, arr(R("CourseRecord"))), errors=("401", "403"), ownership=OWN)
op("/me/course-records", "post", "createCourseRecord", "Add a course (optionally with its first attempt)", "M3 Academic Records", ["student"], ["FR-02", "FR-03", "BR-03"], ["TC-02", "TC-03"],
   ok_code="201", ok=J(None, R("CourseRecord")), body=J({"course_code": "SWE307", "course_title": "Software Systems Analysis and Design", "entry_source": "catalogue",
                                                        "first_attempt": {"academic_period_id": "3c3c0000-0000-4000-8000-000000000001", "ects": 6, "grade_state": "pending", "letter_grade": None}}, R("CourseRecordCreate")),
   errors=("401", "403", "409", "422"), ownership=OWN, desc="409 CONFLICT if the student already has a record for course_code.")
op("/me/course-records/{recordId}", "get", "getCourseRecord", "Get one own course record", "M3 Academic Records", ["student"], ["FR-02"], ["TC-02", "TC-17"],
   params=[ID("recordId", "Course record id")], ok=J(None, R("CourseRecord")), errors=("401", "403", "404"), ownership=OWN, headers=ETAG)
op("/me/course-records/{recordId}", "patch", "updateCourseRecord", "Edit course title", "M3 Academic Records", ["student"], ["FR-02"], ["TC-02", "TC-17"],
   params=[ID("recordId", "Course record id"), IFM], body=J(None, R("CourseRecordUpdate")), ok=J(None, R("CourseRecord")), errors=("401", "403", "404", "422"), ownership=OWN)
op("/me/course-records/{recordId}", "delete", "deleteCourseRecord", "Remove a course record with its attempts, slots and linked sessions", "M3 Academic Records", ["student"], ["FR-02"], ["TC-02", "TC-17"],
   params=[ID("recordId", "Course record id"), IFM], ok_code="204", errors=("401", "403", "404"), ownership=OWN)
op("/me/course-records/{recordId}/attempts", "post", "createAttempt", "Record another attempt (e.g. a repeat) or a grade", "M3 Academic Records", ["student"], ["FR-03", "FR-08", "BR-06", "BR-07"], ["TC-03", "TC-08", "TC-23"],
   params=[ID("recordId", "Course record id"), IFM], ok_code="201", ok=J(None, R("CourseAttempt")),
   body=J({"academic_period_id": "3c3c0000-0000-4000-8000-000000000002", "ects": 6, "grade_state": "graded", "letter_grade": "CC"}, R("CourseAttemptWrite")),
   errors=("401", "403", "404", "409", "422"), ownership=OWN, desc="If-Match carries the course record's ETag (adding an attempt changes the record). 409 if an attempt already exists for this course in the same period.")
op("/me/attempts/{attemptId}", "patch", "updateAttempt", "Edit an attempt (period, ECTS, grade)", "M3 Academic Records", ["student"], ["FR-03", "BR-03"], ["TC-03", "TC-17"],
   params=[ID("attemptId", "Attempt id"), IFM], body=J(None, R("CourseAttemptWrite")), ok=J(None, R("CourseAttempt")), errors=("401", "403", "404", "409", "422"), ownership=OWN)
op("/me/attempts/{attemptId}", "delete", "deleteAttempt", "Remove an attempt", "M3 Academic Records", ["student"], ["FR-03"], ["TC-02", "TC-17"],
   params=[ID("attemptId", "Attempt id"), IFM], ok_code="204", errors=("401", "403", "404"), ownership=OWN)
op("/me/completion-records", "get", "listCompletionRecords", "List own non-course completion records", "M3 Academic Records", ["student"], ["FR-09", "BDE-14"], ["TC-27", "TC-17"],
   ok=J(None, arr(R("CompletionRecord"))), errors=("401", "403"), ownership=OWN)
op("/me/completion-records", "post", "createCompletionRecord", "Record internship, capstone or practical status (student-declared)", "M3 Academic Records", ["student"], ["FR-09", "BDE-14"], ["TC-27"],
   ok_code="201", ok=J(None, R("CompletionRecord")), body=J(None, R("CompletionRecordWrite")), errors=("401", "403", "409", "422"), ownership=OWN)
op("/me/completion-records/{completionId}", "patch", "updateCompletionRecord", "Update a completion record", "M3 Academic Records", ["student"], ["FR-09"], ["TC-27", "TC-17"],
   params=[ID("completionId", "Completion record id"), IFM], body=J(None, R("CompletionRecordWrite")), ok=J(None, R("CompletionRecord")), errors=("401", "403", "404", "422"), ownership=OWN)
op("/me/completion-records/{completionId}", "delete", "deleteCompletionRecord", "Remove a completion record", "M3 Academic Records", ["student"], ["FR-09"], ["TC-17"],
   params=[ID("completionId", "Completion record id"), IFM], ok_code="204", errors=("401", "403", "404"), ownership=OWN)
# M4
op("/me/timetable", "get", "getTimetable", "Weekly timetable for a period with flagged conflicts", "M4 Timetable", ["student"], ["FR-04", "FR-06", "BR-04"], ["TC-04", "TC-06", "TC-22"],
   params=[{"name": "periodId", "in": "query", "required": True, "schema": UUID}], ok=J(None, R("TimetableView")), errors=("401", "403", "404"), ownership=OWN)
op("/me/timetable/slots", "post", "createSlot", "Add a class time slot", "M4 Timetable", ["student"], ["FR-05", "FR-06"], ["TC-05", "TC-06", "TC-22"],
   ok_code="201", ok=J(None, R("SlotWriteResult")),
   body=J({"course_record_id": "1a1a0000-0000-4000-8000-000000000001", "academic_period_id": "3c3c0000-0000-4000-8000-000000000001",
           "day_of_week": 1, "start_time": "09:00", "end_time": "11:00", "location": "SYNTHETIC room"}, R("TimetableSlotWrite")),
   errors=("401", "403", "404", "422"), ownership=OWN + " course_record_id must also be owned (composite FK, TC-17).")
op("/me/timetable/slots/{slotId}", "patch", "updateSlot", "Modify a slot", "M4 Timetable", ["student"], ["FR-05"], ["TC-05", "TC-17"],
   params=[ID("slotId", "Slot id"), IFM], body=J(None, R("TimetableSlotWrite")), ok=J(None, R("SlotWriteResult")), errors=("401", "403", "404", "422"), ownership=OWN)
op("/me/timetable/slots/{slotId}", "delete", "deleteSlot", "Remove a slot", "M4 Timetable", ["student"], ["FR-05"], ["TC-05", "TC-17"],
   params=[ID("slotId", "Slot id"), IFM], ok_code="204", errors=("401", "403", "404"), ownership=OWN)
# PA-13: slot writes are orchestrated by workflow W1 (app.workflows.timetable_change): M4 validates and stores the
# slot under the per-student lock, then M10 lists saved plans that now conflict. M4 never calls M10.
for _path, _m in (("/me/timetable/slots", "post"), ("/me/timetable/slots/{slotId}", "patch"), ("/me/timetable/slots/{slotId}", "delete")):
    _o = P[_path][_m]
    _o["x-module"] = "W1"
    _o["x-orchestration"] = {"workflow": "W1 Timetable change workflow", "calls": ["M4 timetable.public.save_slot / delete_slot", "M10 planner.public.affected_saved_plan_ids"] if _m != "delete" else ["M4 timetable.public.delete_slot"],
                             "transaction": "one transaction under the per-student advisory lock"}
    if _m == "delete":
        _o["description"] = "Removing a class cannot create a conflict with a saved plan, so no affected plans are reported (W1 calls M4 only)."
# M6
op("/me/gpa", "get", "getGpa", "Advisory semester or cumulative GPA (complete or unavailable, with optional partial estimate)", "M6 Academic Calculation", ["student"],
   ["FR-07", "FR-08", "BR-02", "BR-03", "BR-06", "BR-07", "BR-12"], ["TC-07", "TC-08", "TC-23", "TC-24"],
   params=[{"name": "scope", "in": "query", "required": True, "schema": enum("cumulative", "semester")},
           {"name": "periodId", "in": "query", "required": False, "schema": UUID, "description": "Required when scope = semester"}],
   ok=J(None, R("GpaResult"), examples={"complete_gpa_available": EX_GPA_OK, "complete_gpa_unavailable_partial_estimate_shown": EX_GPA_UNAV}),
   errors=("401", "403", "422"), ownership="Computed only from the current student's attempts.")
op("/me/graduation-assessment", "get", "getGraduationAssessment", "Advisory graduation progress against the pinned curriculum", "M6 Academic Calculation", ["student"],
   ["FR-09", "BR-05", "BR-07", "BR-12", "BR-15"], ["TC-09", "TC-25", "TC-26", "TC-27"],
   ok=J(None, R("GraduationAssessment"), examples={"unresolved": EX_GRAD}), errors=("401", "403"), ownership="Computed only from the current student's records.")
# M9
op("/assistant/questions", "post", "askAssistant", "Ask a regulation question; grounded answer with article citations or explicit uncertainty", "M9 Assistant", ["student"],
   ["FR-10", "FR-11", "FR-12", "BR-08", "BR-09", "NFR-08", "PR-08", "PR-17"], ["TC-10", "TC-11", "TC-12", "TC-18", "TC-28", "TC-33"],
   body=J({"question": "Which grade counts if I repeat a course?", "language": "en"}, R("AssistantQuestion")),
   ok=J(None, R("AssistantAnswer"), examples={"answered": EX_ANS, "insufficient_evidence_before_generation": EX_INSUF_PRE, "insufficient_evidence_model_declined": EX_INSUF_MODEL,
                                                 "conflicting_evidence": EX_CONF, "degraded_provider_timeout": EX_DEGR}),
   errors=("401", "403", "422", "429"),
   desc=("Always 200 for a processed question, including degraded mode. Pipeline: screen -> retrieve (published, applicable sections only) -> if no "
         "candidate passes the rank threshold, insufficient_evidence with generation_mode none (model not called) -> local LLM (Ollama, ADR-007) with a JSON "
         "schema -> validation of every claim, citation and quote -> answer_text built from validated claims only. 422 PERSONAL_DATA_DETECTED when a "
         "best-effort pattern screen finds an e-mail address, an 11-digit number or a student-number pattern; nothing is sent to the model. The screen "
         "reduces accidental disclosure but does not guarantee anonymity (residual risk, Blueprint 9). Rate limit 10 questions per minute per user. "
         "Time budget 30 s for generation; degraded mode on timeout."))
# M10
op("/me/study-plans", "get", "listStudyPlans", "List own study plans", "M10 Study Planner", ["student"], ["FR-13", "FR-14"], ["TC-14", "TC-17"],
   ok=J(None, arr(R("StudyPlanSummary"))), errors=("401", "403"), ownership=OWN)
op("/me/study-plans", "post", "createStudyPlan", "Create a draft plan with planning parameters", "M10 Study Planner", ["student"], ["FR-13", "BR-11"], ["TC-13"],
   ok_code="201", ok=J(None, R("StudyPlan")), body=J(None, R("StudyPlanCreate")), errors=("401", "403", "422"), ownership=OWN, headers=ETAG)
op("/me/study-plans/{planId}", "get", "getStudyPlan", "Get a plan with sessions and validation issues", "M10 Study Planner", ["student"], ["FR-13", "FR-14"], ["TC-14", "TC-17"],
   params=[ID("planId", "Plan id")], ok=J(None, R("StudyPlan"), examples={"saved_plan_stale_after_timetable_change": EX_PLAN}), errors=("401", "403", "404"), ownership=OWN, headers=ETAG,
   desc="Sessions are revalidated against the current timetable on every read (PA-05). A saved plan stays saved; conflicting sessions are flagged and the UI offers Revise.")
op("/me/study-plans/{planId}", "patch", "updateStudyPlan", "Edit title or parameters of a draft plan", "M10 Study Planner", ["student"], ["FR-14"], ["TC-14"],
   params=[ID("planId", "Plan id"), IFM], body=J(None, R("StudyPlanUpdate")), ok=J(None, R("StudyPlan"), examples={"updated": {**EX_PLAN, "status": "draft", "row_version": 8}}), errors=("401", "403", "404", "409", "412", "422"), ownership=OWN, headers=ETAG)
op("/me/study-plans/{planId}", "delete", "deleteStudyPlan", "Delete a plan and its sessions", "M10 Study Planner", ["student"], ["FR-14"], ["TC-17"],
   params=[ID("planId", "Plan id"), IFM], ok_code="204", errors=("401", "403", "404"), ownership=OWN)
op("/me/study-plans/{planId}/generate", "post", "generateStudyPlan", "Deterministically (re)generate sessions of a draft plan", "M10 Study Planner", ["student"], ["FR-13", "BR-11"], ["TC-13", "TC-29"],
   params=[ID("planId", "Plan id"), IFM], ok=J(None, R("StudyPlan")), errors=("401", "403", "404", "409", "412", "422"), ownership=OWN, headers=ETAG,
   desc="Replaces all sessions of the draft. Same inputs always give the same sessions. No AI involvement (ADR-008). 409 if the plan is saved.")
op("/me/study-plans/{planId}/sessions", "post", "addStudySession", "Add a manual session to a draft plan", "M10 Study Planner", ["student"], ["FR-14", "BR-11"], ["TC-14", "TC-29"],
   params=[ID("planId", "Plan id"), IFM], body=J(None, R("StudySessionWrite")), ok_code="201", ok=J(None, R("StudyPlan")), errors=("401", "403", "404", "409", "412", "422"), ownership=OWN, headers=ETAG,
   desc="422 PLAN_CONFLICT when the session overlaps a class slot or another session.")
op("/me/study-plans/{planId}/sessions/{sessionId}", "patch", "updateStudySession", "Edit a session in a draft plan", "M10 Study Planner", ["student"], ["FR-14", "BR-11"], ["TC-14", "TC-29"],
   params=[ID("planId", "Plan id"), ID("sessionId", "Session id"), IFM], body=J(None, R("StudySessionWrite")), ok=J(None, R("StudyPlan")), errors=("401", "403", "404", "409", "412", "422"), ownership=OWN, headers=ETAG)
op("/me/study-plans/{planId}/sessions/{sessionId}", "delete", "deleteStudySession", "Remove a session from a draft plan", "M10 Study Planner", ["student"], ["FR-14"], ["TC-14"],
   params=[ID("planId", "Plan id"), ID("sessionId", "Session id"), IFM], ok=J(None, R("StudyPlan")), errors=("401", "403", "404", "409", "412"), ownership=OWN, headers=ETAG)
op("/me/study-plans/{planId}/save", "post", "saveStudyPlan", "Validate and save a draft plan (draft -> saved)", "M10 Study Planner", ["student"], ["FR-14", "BR-11"], ["TC-14", "TC-29"],
   params=[ID("planId", "Plan id"), IFM], ok=J(None, R("StudyPlan")), errors=("401", "403", "404", "409", "412", "422"), ownership=OWN, headers=ETAG,
   desc=("Runs under the per-student write lock. Rejected with 422 PLAN_CONFLICT while any error-level issue exists (overlap with classes), and with "
         "409 PLAN_PERIOD_OVERLAP when another saved plan of the student overlaps these dates (also guaranteed by a database exclusion constraint)."))
op("/me/study-plans/{planId}/revise", "post", "reviseStudyPlan", "Reopen a saved plan for revision (saved -> draft)", "M10 Study Planner", ["student"], ["FR-14"], ["TC-14"],
   params=[ID("planId", "Plan id"), IFM], ok=J(None, R("StudyPlan")), errors=("401", "403", "404", "409", "412"), ownership=OWN, headers=ETAG)
# M11
op("/me/dashboard", "get", "getDashboard", "Academic dashboard indicators", "M11 Dashboard", ["student"], ["FR-16", "BR-12"], ["TC-16", "TC-31", "TC-17"],
   ok=J(None, R("Dashboard"), examples={"partial_gpa_and_stale_plan": EX_DASH}), errors=("401", "403"), ownership="Composed from the current student's data only.")
# M5 admin
ADM = "M5 Academic Reference"
op("/admin/academic-periods", "post", "createAcademicPeriod", "Create an academic period", ADM, ["admin"], ["FR-15", "BDE-05"], ["TC-30"],
   ok_code="201", ok=J(None, R("AcademicPeriod")), body=J(None, R("AcademicPeriodWrite")), errors=("401", "403", "409", "422"))
op("/admin/academic-periods/{periodId}", "patch", "updateAcademicPeriod", "Edit period dates", ADM, ["admin"], ["FR-15", "BDE-05"], ["TC-30"],
   params=[ID("periodId", "Period id"), IFM], ok=J(None, R("AcademicPeriod")), body=J(None, R("AcademicPeriodWrite")), errors=("401", "403", "404", "422"))
op("/admin/reference-versions", "get", "listReferenceVersions", "List reference versions", ADM, ["admin"], ["FR-15", "BR-13"], ["TC-15", "TC-30"],
   params=[{"name": "kind", "in": "query", "required": False, "schema": enum("grading_scheme", "curriculum", "regulation")},
           {"name": "status", "in": "query", "required": False, "schema": enum("draft", "verified", "published", "archived")}],
   ok=J(None, arr(R("ReferenceVersion"))), errors=("401", "403"))
op("/admin/reference-versions", "post", "createReferenceVersion", "Create a draft (empty or copied from an existing version)", ADM, ["admin"], ["FR-15", "BR-10", "BR-13"], ["TC-15", "TC-30"],
   ok_code="201", ok=J(None, R("ReferenceVersion")), body=J(None, R("ReferenceVersionCreate")), errors=("401", "403", "409", "422"), headers=ETAG)
op("/admin/reference-versions/import", "post", "importReferenceVersion", "Import a draft from a JSON document (import format)", ADM, ["admin"], ["FR-15", "NFR-07"], ["TC-30"],
   ok_code="201", ok=J(None, R("ReferenceVersion")), body=J(None, R("ReferenceImport")), errors=("401", "403", "409", "422"), headers=ETAG,
   desc="Validates the whole document; nothing is stored on any error (single transaction).")
op("/admin/reference-versions/{versionId}", "get", "getReferenceVersion", "Get version metadata, status and allowed actions", ADM, ["admin"], ["FR-15"], ["TC-30"],
   params=[ID("versionId", "Reference version id")], ok=J(None, R("ReferenceVersion")), errors=("401", "403", "404"), headers=ETAG)
op("/admin/reference-versions/{versionId}", "patch", "updateReferenceVersionMetadata", "Edit draft metadata", ADM, ["admin"], ["FR-15"], ["TC-30"],
   params=[ID("versionId", "Reference version id"), IFM], body=J(None, R("ReferenceVersionMetadataUpdate")), ok=J(None, R("ReferenceVersion")),
   errors=("401", "403", "404", "409", "412", "422"), headers=ETAG, desc="409 REFERENCE_VERSION_NOT_EDITABLE unless status = draft.")
op("/admin/reference-versions/{versionId}", "delete", "deleteReferenceVersion", "Delete a draft", ADM, ["admin"], ["FR-15"], ["TC-30"],
   params=[ID("versionId", "Reference version id"), IFM], ok_code="204", errors=("401", "403", "404", "409", "412"))
op("/admin/reference-versions/{versionId}/content", "get", "getReferenceContent", "Get the full content document (also the export format)", ADM, ["admin"], ["FR-15"], ["TC-30"],
   params=[ID("versionId", "Reference version id")], ok=J(None, R("ReferenceContent")), errors=("401", "403", "404"), headers=ETAG)
op("/admin/reference-versions/{versionId}/content", "put", "replaceReferenceContent", "Replace the content of a draft (edit)", ADM, ["admin"], ["FR-15", "NFR-07", "NFR-13"], ["TC-30"],
   params=[ID("versionId", "Reference version id"), IFM], body=J(None, R("ReferenceContent")), ok=J(None, R("ContentValidationReport")),
   errors=("401", "403", "404", "409", "412", "422"), headers=ETAG, desc="Full replacement in one transaction. kind must equal the version kind.")
op("/admin/reference-versions/{versionId}/validate", "post", "validateReferenceVersion", "Dry-run the verification checks", ADM, ["admin"], ["FR-15"], ["TC-30"],
   params=[ID("versionId", "Reference version id")], ok=J(None, R("ContentValidationReport")), errors=("401", "403", "404"))
op("/admin/reference-versions/{versionId}/verify", "post", "verifyReferenceVersion", "Record human verification (draft -> verified)", ADM, ["admin"], ["FR-15", "BR-13"], ["TC-30"],
   params=[ID("versionId", "Reference version id"), IFM], body=J(None, R("VerifyRequest")), ok=J(None, R("ReferenceVersion")),
   errors=("401", "403", "404", "409", "412", "422"), headers=ETAG,
   desc="Requires a valid content report and source citation. Unresolved/provisional items are allowed but reported; engines never treat them as verified facts.")
op("/admin/reference-versions/{versionId}/return-to-draft", "post", "returnReferenceVersionToDraft", "Reopen a verified version for correction (verified -> draft)", ADM, ["admin"], ["FR-15"], ["TC-30"],
   params=[ID("versionId", "Reference version id"), IFM], ok=J(None, R("ReferenceVersion")), errors=("401", "403", "404", "409", "412"), headers=ETAG)
op("/admin/reference-versions/{versionId}/publish", "post", "publishReferenceVersion", "Publish a verified version (verified -> published; previous published -> archived)", ADM, ["admin"], ["FR-15", "BR-10", "BR-13"], ["TC-15", "TC-30"],
   params=[ID("versionId", "Reference version id"), IFM], ok=J(None, R("ReferenceVersion")), errors=("401", "403", "404", "409", "412"), headers=ETAG,
   desc="409 STATE_TRANSITION_INVALID when the version is not verified (unverified publication rejected, FR-15). Atomic supersession.")
op("/admin/reference-versions/{versionId}/archive", "post", "archiveReferenceVersion", "Archive a published version without replacement", ADM, ["admin"], ["FR-15"], ["TC-30"],
   params=[ID("versionId", "Reference version id"), IFM], ok=J(None, R("ReferenceVersion")), errors=("401", "403", "404", "409", "412"), headers=ETAG)
# health
op("/health", "get", "getHealth", "Liveness and dependency status", "Platform", ["public"], ["NFR-10", "R-06"], ["TC-18", "TC-38"],
   ok=J({"status": "degraded", "database": "ok", "llm_provider": "unreachable", "llm_model": "qwen3:4b", "version": "0.2.2"}, R("Health")), errors=())

def problem_resp(desc, code, status):
    return {"description": desc, "content": {"application/problem+json": {"schema": R("Problem"), "example": {
        "type": f"https://sua.example/problems/{code.lower().replace('_', '-')}", "title": desc, "status": status, "code": code,
        "trace_id": "01JD8X0000EXAMPLE"}}}}
responses = {
    "BadRequest": problem_resp("Malformed request", "VALIDATION_FAILED", 400),
    "Unauthenticated": problem_resp("Not signed in, session expired or revoked", "UNAUTHENTICATED", 401),
    "Forbidden": problem_resp("Role not allowed, CSRF token invalid or missing (CSRF_FAILED), or Origin not allowed (ORIGIN_REJECTED)", "FORBIDDEN", 403),
    "NotFound": problem_resp("Not found or not owned by the current user", "NOT_FOUND", 404),
    "Conflict": problem_resp("State conflict (duplicate, invalid transition, not editable)", "STATE_TRANSITION_INVALID", 409),
    "PreconditionFailed": problem_resp("If-Match does not match the current strong ETag (the resource changed since it was read)", "PRECONDITION_FAILED", 412),
    "PreconditionRequired": problem_resp("If-Match header is required for this operation", "PRECONDITION_REQUIRED", 428),
    "ValidationFailed": problem_resp("Request failed validation", "VALIDATION_FAILED", 422),
    "RateLimited": problem_resp("Too many requests", "RATE_LIMITED", 429),
}
responses["ValidationFailed"]["content"]["application/problem+json"]["example"]["errors"] = [
    {"field": "body.end_time", "code": "interval_invalid", "message": "end_time must be later than start_time"}]

spec = {
    "openapi": "3.1.0",
    "info": {"title": "AI Smart University Assistant API", "version": "0.2.2",
             "summary": "Contract-first REST API, V0.2 PROPOSED (pending Principal Architect review). Not implemented.",
             "description": ("Companion to Architecture Foundation and Technical Blueprint V0.2. Requirement IDs refer to Business Analysis V1.1.\n\n"
                             "Conventions: base path /api/v1; JSON (UTF-8); snake_case fields; times HH:MM local (Europe/Istanbul); dates ISO 8601; "
                             "errors application/problem+json (RFC 9457).\n\n"
                             "Security (PA-08): every unsafe method (POST, PUT, PATCH, DELETE) except login requires a valid session and an X-CSRF-Token "
                             "whose SHA-256 matches the token bound to that session, plus an Origin equal to APP_ORIGIN when the header is present; "
                             "failures return 403. Login is protected by the Origin / Sec-Fetch-Site check.\n\n"
                             "Concurrency (PA-02): resources carry row_version and GET/write responses return a strong ETag \"<row_version>\". Every "
                             "operation that modifies, deletes or changes the lifecycle of an existing resource requires If-Match: missing -> 428, "
                             "stale -> 412. Child changes (attempts, study sessions, reference content) increment the parent's row_version.\n\n"
                             "Student resources live under /me and are ownership-scoped; a resource of another student returns 404. "
                             "x-roles, x-requirements, x-test-cases and x-ownership are documentation extensions. "
                             "Every example containing 'SYNTHETIC' is illustrative and not an official university rule or text.\n\n"
                             "Mock server for frontend work: python tools/mock_server.py openapi.yaml (serves the named examples; included in the handoff package). "
                             "Prism (npx @stoplight/prism-cli@5 mock openapi.yaml) is an optional alternative.")},
    "servers": [{"url": "http://localhost:8080/api/v1", "description": "Local Docker Compose (reverse proxy, same origin as the SPA)"}],
    "tags": [{"name": t} for t in ["M1 Identity and Access", "M2 Student Profile", "M3 Academic Records", "M4 Timetable", "M5 Academic Reference",
                                   "M6 Academic Calculation", "M9 Assistant", "M10 Study Planner", "M11 Dashboard", "Platform"]],
    "paths": P,
    "components": {
        "schemas": S, "responses": responses,
        "parameters": {"IfMatch": {"name": "If-Match", "in": "header", "required": True, "schema": {"type": "string", "pattern": "^\"[1-9][0-9]*\"$"},
                                   "description": "Strong ETag from the last read, e.g. \"5\". The server performs an atomic compare-and-update on row_version. Missing -> 428 PRECONDITION_REQUIRED; mismatch -> 412 PRECONDITION_FAILED; W/ values are rejected with 412."}},
        "securitySchemes": {
            "sessionCookie": {"type": "apiKey", "in": "cookie", "name": "sua_session", "description": "Opaque 256-bit token; only its SHA-256 is stored server-side (ADR-005)."},
            "csrfHeader": {"type": "apiKey", "in": "header", "name": "X-CSRF-Token", "description": "Session-bound CSRF token (SHA-256 stored with the session); required on POST, PUT, PATCH, DELETE except login."}}},
}
class D(yaml.SafeDumper): pass
D.ignore_aliases = lambda *a: True
yaml.dump(spec, open(OUT, "w"), Dumper=D, sort_keys=False, allow_unicode=True, width=130)
print("paths", len(P), "operations", sum(len(v) for v in P.values()), "schemas", len(S))
