"""Architecture traceability matrix V0.1 (Phase 3).

One data table drives three outputs so they cannot drift:
  * Architecture_Traceability_Matrix_V0.1.xlsx
  * build/trace_fr.md and build/trace_nfr.md (included in the SAD)
Run: /usr/bin/python3 build/trace.py   (from the p3 folder)
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DIAG = os.path.join(ROOT, "diagrams", "uml") if os.path.isdir(os.path.join(ROOT, "diagrams", "uml")) else os.path.join(ROOT, "diagrams")
DOCS = os.path.join(ROOT, "docs") if os.path.isdir(os.path.join(ROOT, "docs")) else ROOT

COLS = ["ID", "Requirement (BA V1.1)", "Modules", "Domain services and classes", "Database entities",
        "API operations (/api/v1)", "UML diagrams", "Patterns", "Test cases", "Evidence status"]

FR = [
 ("FR-01", "Secure sign in and sign out", "M1, M12", "AuthService, OriginGuard, CsrfGuard, PasswordHasher, LoginRateLimiter, AdminCli",
  "user_account, auth_session, security_event", "POST /auth/login; POST /auth/logout; GET /auth/session",
  "CD-01, SD-01, SM-03, CMP-01", "Repository (UserRepository, SessionRepository)",
  "TC-01, TC-21, ATC-SEC-01 to 03, SEC-01", "Contract checked (SEC-01); application tests not written"),
 ("FR-02", "Add, edit and remove own course records", "M3 (uses M5)", "RecordsService, CourseRecordRepository",
  "course_record, academic_period", "GET, POST /me/course-records; GET, PATCH, DELETE /me/course-records/{id}",
  "CD-00, CD-02, SD-02", "Repository (CourseRecordRepository)",
  "TC-02, TC-17, ATC-CON-01, ATC-CON-02, smoke 8", "Schema tests executed; application tests not written"),
 ("FR-03", "Record grades and credits", "M3, M5", "RecordsService, GradeFacts (via M5 grading scheme)",
  "course_attempt, grade_definition", "POST /me/course-records/{id}/attempts; PATCH, DELETE /me/attempts/{id}",
  "CD-00, CD-02, SD-02", "Repository", "TC-03, TC-36, smoke 6, 10", "Schema tests executed"),
 ("FR-04", "Display weekly timetable", "M4", "TimetablePublic.list_slots", "timetable_slot",
  "GET /me/timetable", "CD-04, CMP-01", "Repository", "TC-04", "Not yet implemented"),
 ("FR-05", "Manage class time slots", "W1, M4", "TimetableChangeWorkflow, TimetablePublic.save_slot, StudentWriteLock",
  "timetable_slot", "POST /me/timetable/slots; PATCH, DELETE /me/timetable/slots/{id}",
  "CD-04, SD-04, CMP-01", "Repository", "TC-05, TC-22, ATC-CON-04, ORCH-01, smoke 9", "Contract checked (ORCH-01); schema tests executed"),
 ("FR-06", "Detect timetable conflicts", "M4", "ConflictDetector.find_conflicts (L3, pure)", "timetable_slot",
  "SlotWriteResult.conflicts in slot POST and PATCH; GET /me/timetable", "CD-04, SD-04", "none",
  "TC-06, TC-22", "Algorithm specified; not implemented"),
 ("FR-07", "Calculate semester and cumulative GPA", "M6 (uses M2, M3, M5)", "CalculationService, GpaEngine, RepeatPolicy, RoundingPolicy, PolicyFactory",
  "course_attempt, grade_definition, grading_policy", "GET /me/gpa", "CD-02, SD-02", "Strategy (RepeatPolicy, RoundingPolicy)",
  "TC-07, TC-23, G-01 to G-09, G-02b, G-02c, SEM-01, SEM-02", "Reference code tests pass; grade facts await Faisal"),
 ("FR-08", "Handle missing and special grades", "M6, M3", "GpaEngine, GradeFacts, GpaResult, PartialEstimate",
  "course_attempt, grade_definition", "GET /me/gpa (status unavailable, partial_estimate)", "CD-02, SD-02",
  "Strategy", "TC-08, TC-24, smoke 1, 2", "Reference code and schema tests pass"),
 ("FR-09", "Track graduation requirements", "M6 (uses M2, M3, M5)", "GraduationEngine, AllocationUnit, GraduationAssessment",
  "curriculum, curriculum_course, elective_group, elective_group_course, curriculum_requirement, course_equivalency, completion_record, student_profile",
  "GET /me/graduation-assessment; GET, POST /me/completion-records; PATCH /me/profile", "CD-00, CD-02, SD-03",
  "Strategy (policies), Repository", "TC-09, TC-25, TC-26, TC-27, SEM-11 to 13, PA-12 tests, PA-17/PA-18 tests", "Reference code tests pass (65); curriculum synthetic"),
 ("FR-10", "Submit natural-language university questions", "M9", "AssistantService, PersonalDataScreen",
  "none (nothing stored, PR-17)", "POST /assistant/questions", "CD-05, SD-06", "Adapter", "TC-10", "Not yet implemented"),
 ("FR-11", "Provide regulation-grounded AI answers with sources", "M9, M7, M8", "RetrievalService, LLMProvider, OllamaAdapter, ClaimValidator, AnswerBuilder",
  "regulation_document, regulation_section", "POST /assistant/questions (status answered)", "CD-05, SD-06, DEP-01",
  "Adapter (LLMProvider)", "TC-11, SEM-03 to 06, MEAS-05 to 07", "Contract checked; real-model quality NOT EXECUTED"),
 ("FR-12", "Disclose insufficient evidence", "M9, M8", "AssistantService, ClaimValidator, FakeProvider, DisabledProvider",
  "regulation_section", "POST /assistant/questions (insufficient_evidence, conflicting_evidence, degraded_cited_passages)",
  "CD-05, SD-06", "Adapter", "TC-12, TC-18, TC-28, SEM-07 to 10 (incl. clarification_needed)", "Contract checked; application not written"),
 ("FR-13", "Generate personalized study plans", "M10 (uses M3, M4, M5)", "PlannerService, Planner (L3), PlanParameters, Priority",
  "study_plan, study_session", "POST /me/study-plans; POST /me/study-plans/{id}/generate", "CD-04, SD-05, SM-02",
  "Repository", "TC-13, P-01 to P-16", "Reference code tests pass (P-11 to P-16 new)"),
 ("FR-14", "Review, revise and save study plans", "M10", "PlannerService, StudentWriteLock",
  "study_plan, study_session", "PATCH, DELETE /me/study-plans/{id}; POST, PATCH, DELETE .../sessions; POST .../save; POST .../revise",
  "CD-04, SD-05, SM-02", "Repository", "TC-14, TC-29, ATC-CON-03, CT-02, CT-03, smoke 12 to 14", "Schema tests executed"),
 ("FR-15", "Manage academic reference information", "M5, M12", "ReferenceService, ContentValidator, ReferenceRepository, ReferencePublic",
  "reference_version and the 10 content tables, academic_period", "/admin/reference-versions (list, create, import, get, patch, delete, content, validate, verify, return-to-draft, publish, archive); /admin/academic-periods",
  "CD-03, SD-07, SM-01", "Repository", "TC-15, TC-30, CT-05, smoke 3 to 5", "Schema tests executed"),
 ("FR-16", "Display student dashboard", "M11 (uses M3, M4, M6, M10)", "DashboardService (composition only)",
  "none (reads through public interfaces)", "GET /me/dashboard", "SD-08, CMP-01", "none", "TC-16, TC-31", "Not yet implemented"),
]

NFR = [
 ("NFR-01", "Security", "M1, all routers", "CsrfGuard, OriginGuard, require_role, ownership-scoped repositories",
  "auth_session, composite FKs", "All 37 unsafe operations (CSRF); x-roles on every operation", "CD-01, SD-01, SM-03",
  "Repository", "TC-15, TC-17, TC-21, ATC-SEC-01 to 03, SEC-01, QAS-01", "Contract checked"),
 ("NFR-02", "Privacy", "M8, M9", "PersonalDataScreen, payload minimiser", "none stored", "POST /assistant/questions",
  "CD-05, SD-06, DEP-01", "Adapter", "TC-33, TC-34, QAS-07, ENV-02", "Designed; ENV-02 NOT EXECUTED"),
 ("NFR-03", "Accuracy", "M4, M6, M10", "GpaEngine, GraduationEngine, ConflictDetector, Planner", "-", "GET /me/gpa, /me/graduation-assessment",
  "CD-02, CD-04, SD-02, SD-03", "Strategy", "TC-07 to TC-09, golden cases, QAS-02", "Reference code tests pass"),
 ("NFR-04", "Usability", "Frontend", "React SPA", "-", "-", "CMP-01", "none", "TC-35", "Planned (Ghina)"),
 ("NFR-05", "Performance", "All", "-", "indexes (Blueprint 5.5)", "non-AI operations", "DEP-01", "none", "TC-19, QAS-11", "NOT EXECUTED"),
 ("NFR-06", "Reliability", "All, M8", "problem+json errors, ProviderUnavailable fallback", "transactions, constraints", "all",
  "SD-04, SD-06", "Adapter", "TC-18, TC-36, QAS-06, QAS-10", "Schema tests executed"),
 ("NFR-07", "Maintainability", "M5", "ReferenceService, PolicyFactory", "reference_version", "/admin/reference-versions...",
  "CD-02, CD-03, SM-01, SD-07", "Strategy, Repository", "TC-30, QAS-03", "Designed"),
 ("NFR-08", "AI transparency", "M9", "ClaimValidator, AnswerBuilder", "regulation_section", "POST /assistant/questions",
  "SD-06", "Adapter", "TC-11, TC-12, TC-28, QAS-04, QAS-05", "Contract checked; model NOT EXECUTED"),
 ("NFR-09", "Compatibility", "Frontend", "React SPA", "-", "-", "DEP-01", "none", "TC-37", "Planned"),
 ("NFR-10", "Availability", "Platform", "/health, warm_up()", "-", "GET /health", "DEP-01", "Adapter", "TC-18, TC-38, QAS-06, ENV-01, ENV-04, ENV-05", "Planned (rehearsal 5 Dec); ENV checks NOT EXECUTED"),
 ("NFR-11", "Scalability", "All", "-", "-", "non-AI operations", "DEP-01", "none", "TC-19, QAS-11", "NOT EXECUTED"),
 ("NFR-12", "Accessibility", "Frontend", "React SPA", "-", "-", "-", "none", "TC-39", "Planned (Ghina)"),
 ("NFR-13", "Data integrity", "M3, M4, M5, M10", "validators, row_version, exclusion constraints", "CHECK and exclusion constraints, 33 FKs",
  "all writes (422, 409, 412, 428)", "CD-00, SM-01, SM-02", "Repository", "TC-03, TC-05, TC-36, CT-01 to 05, QAS-13", "Schema tests executed"),
 ("NFR-14", "Recoverability", "Platform", "pg_dump / restore", "all tables", "-", "DEP-01", "none", "TC-20, QAS-12, ENV-07", "NOT EXECUTED"),
]


def md_table(rows, cols_idx):
    head = "| " + " | ".join(COLS[i] for i in cols_idx) + " |"
    sep = "|" + "---|" * len(cols_idx)
    body = ["| " + " | ".join(r[i].replace("|", "/") for i in cols_idx) + " |" for r in rows]
    return "\n".join([head, sep] + body) + "\n"


def main():
    # Coverage checks: every FR and NFR present once, every UML id exists as a diagram file
    assert [r[0] for r in FR] == [f"FR-{i:02d}" for i in range(1, 17)]
    assert [r[0] for r in NFR] == [f"NFR-{i:02d}" for i in range(1, 15)]
    diag = set(os.path.splitext(f)[0].split("-")[0] + "-" + os.path.splitext(f)[0].split("-")[1]
               for f in os.listdir(DIAG) if f.endswith(".svg") and f[:2] in ("CD", "SD", "SM", "CM", "DE"))
    for r in FR + NFR:
        for d in [x.strip() for x in r[6].split(",") if x.strip() not in ("-", "")]:
            assert d in diag, (r[0], d, sorted(diag))
    open(os.path.join(HERE, "trace_fr_a.md"), "w").write(md_table(FR, [0, 1, 2, 3, 4]))
    open(os.path.join(HERE, "trace_fr_b.md"), "w").write(md_table(FR, [0, 5, 6, 7, 8, 9]))
    open(os.path.join(HERE, "trace_nfr.md"), "w").write(md_table(NFR, [0, 1, 2, 6, 7, 8, 9]))
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill
    wb = Workbook()
    for title, rows in (("Functional", FR), ("Non-functional", NFR)):
        ws = wb.active if title == "Functional" else wb.create_sheet()
        ws.title = title
        ws.append(COLS)
        for r in rows:
            ws.append(list(r))
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="334E68")
        widths = [9, 30, 18, 38, 34, 44, 22, 24, 34, 32]
        for i, w in enumerate(widths):
            ws.column_dimensions[chr(65 + i)].width = w
        for row in ws.iter_rows(min_row=1):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = "B2"
    ws = wb.create_sheet("Read me")
    for line in [
        "Architecture traceability matrix V0.2 (Phase 3, 29 Nov 2026). Generated by uml-src/trace.py; the SAD tables come from the same data.",
        "Requirement IDs and names are from BA V1.1 (unchanged). Module, entity and operation names match schema.sql V0.2, openapi.yaml 0.2.2 and Blueprint 4.3.",
        "Test IDs: TC = BA V1.1 test cases; ATC = architecture test cases (application level, not yet written); CT = executed database concurrency tests;",
        "SEM, SEC, CON, ORCH = executed specification checks; G, P = executable domain specifications (reference_impl); MEAS = model measurements and ENV = environment checks (both NOT EXECUTED).",
        "'Evidence status' never means implemented: no application code exists yet.",
    ]:
        ws.append([line])
    ws.column_dimensions["A"].width = 160
    out = os.path.join(DOCS, "Architecture_Traceability_Matrix_V0.2.xlsx")
    wb.save(out)
    print("FR rows", len(FR), "NFR rows", len(NFR), "->", out)


if __name__ == "__main__":
    main()
