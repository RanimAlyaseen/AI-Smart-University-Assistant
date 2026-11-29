"""Development seed workflow (V0.2, PA-09): the minimum M5 path that lets every developer work independently.
1. Load each reference import document (database/import-formats/*.json) as a DRAFT version (one transaction each).
2. In the dev profile only, mark it verified with verified_by_name = 'DEV SEED - NOT HUMAN VERIFIED' and publish it.
3. Load synthetic students (seed/synthetic/demo-students.json) with records, attempts, slots and completion records.
Real verification is a human action through the admin API (ADR-021); this script refuses to run unless APP_ENV=development.
Usage: APP_ENV=development python tools/seed_dev.py "<dsn>" <package root>
This is a reference workflow for the backend's `app.cli seed --profile dev`; it is not the application."""
import os, sys, json, glob, uuid
import psycopg
if os.environ.get("APP_ENV") != "development": sys.exit("refusing: APP_ENV must be 'development'")
dsn, root = sys.argv[1], sys.argv[2]
DEV = "DEV SEED - NOT HUMAN VERIFIED"
def load_reference(cur, doc):
    m, c = doc["metadata"], doc["content"]; vid = str(uuid.uuid4())
    cur.execute("""INSERT INTO reference_version (id, kind, reference_key, version_label, is_synthetic, effective_from, effective_to, source_url, source_citation)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""", (vid, m["kind"], m["reference_key"], m["version_label"], m.get("is_synthetic", False),
                   m.get("effective_from"), m.get("effective_to"), m.get("source_url"), m.get("source_citation")))
    k = c["kind"]
    if k == "grading_scheme":
        p = c["policy"]
        cur.execute("INSERT INTO grading_policy VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)", (vid, p["repeat_policy"], p["repeat_policy_status"], p["semester_repeat_policy"],
                    p["semester_repeat_policy_status"], p["rounding_mode"], p["rounding_decimals"], p["rounding_status"], p["source_ref"]))
        for g in c["grades"]:
            cur.execute("""INSERT INTO grade_definition (reference_version_id, letter_code, description, coefficient, coefficient_status, gpa_inclusion, gpa_inclusion_status,
                           completion_classification, completion_classification_status, earned_credit, earned_credit_status, source_ref)
                           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""", (vid, g["letter_code"], g["description"], g["coefficient"], g["coefficient_status"],
                           g["gpa_inclusion"], g["gpa_inclusion_status"], g["completion_classification"], g["completion_classification_status"],
                           g["earned_credit"], g["earned_credit_status"], g["source_ref"]))
    elif k == "curriculum":
        h = c["curriculum"]
        cur.execute("INSERT INTO curriculum VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)", (vid, h["program_code"], h["program_name"], h["language"], h["cohort_label"],
                    h["required_total_ects"], h["min_graduation_gpa"], h["total_ects_status"], h["min_gpa_status"]))
        for x in c["courses"]:
            cur.execute("INSERT INTO curriculum_course (reference_version_id, course_code, title, ects, recommended_semester, course_type) VALUES (%s,%s,%s,%s,%s,%s)",
                        (vid, x["course_code"], x["title"], x["ects"], x.get("recommended_semester"), x["course_type"]))
        gid = {}
        for g in c["elective_groups"]:
            gid[g["group_code"]] = str(uuid.uuid4())
            cur.execute("INSERT INTO elective_group (id, reference_version_id, group_code, name, required_ects, required_course_count) VALUES (%s,%s,%s,%s,%s,%s)",
                        (gid[g["group_code"]], vid, g["group_code"], g["name"], g.get("required_ects"), g.get("required_course_count")))
            for cc in g["course_codes"]:
                cur.execute("INSERT INTO elective_group_course VALUES (%s,%s,%s)", (vid, gid[g["group_code"]], cc))
        for r in c["requirements"]:
            cur.execute("""INSERT INTO curriculum_requirement (reference_version_id, requirement_code, requirement_type, course_code, elective_group_id, description,
                           evaluation_order, interpretation_status, source_ref) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                        (vid, r["requirement_code"], r["requirement_type"], r.get("course_code"), gid.get(r.get("group_code")), r["description"],
                         r.get("evaluation_order", 100), r["interpretation_status"], r["source_ref"]))
        for e in c.get("equivalencies", []):
            cur.execute("INSERT INTO course_equivalency (reference_version_id, from_course_code, to_course_code, interpretation_status, source_ref) VALUES (%s,%s,%s,%s,%s)",
                        (vid, e["from_course_code"], e["to_course_code"], e["interpretation_status"], e["source_ref"]))
    elif k == "regulation":
        d = c["document"]
        cur.execute("INSERT INTO regulation_document VALUES (%s,%s,%s,%s,%s,%s,%s)", (vid, d["title"], d["language"], d.get("document_url"), d.get("effective_date"),
                    d.get("retrieved_at"), d["is_controlling_text"]))
        for s in c["sections"]:
            cur.execute("INSERT INTO regulation_section (reference_version_id, section_key, article_no, heading, page_ref, body, display_order) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                        (vid, s["section_key"], s.get("article_no"), s.get("heading"), s.get("page_ref"), s["body"], s["display_order"]))
    cur.execute("UPDATE reference_version SET status='verified', verified_at=now(), verified_by_name=%s, verification_evidence='seed', source_citation=coalesce(source_citation,'seed') WHERE id=%s", (DEV, vid))
    cur.execute("UPDATE reference_version SET status='archived', archived_at=now() WHERE kind=%s AND reference_key=%s AND status='published'", (m["kind"], m["reference_key"]))
    cur.execute("UPDATE reference_version SET status='published', published_at=now() WHERE id=%s", (vid,))
    return vid

with psycopg.connect(dsn) as conn:
    out = {}
    for f in sorted(glob.glob(f"{root}/database/import-formats/*.json")):
        with conn.transaction():
            out[os.path.basename(f)] = load_reference(conn.cursor(), json.load(open(f)))
    seed = json.load(open(f"{root}/seed/synthetic/demo-students.json")); cur = conn.cursor()
    with conn.transaction():
        per = {}
        for p in seed["academic_periods"]:
            per[p["key"]] = cur.execute("""INSERT INTO academic_period (academic_year, term, start_date, end_date, dates_are_synthetic) VALUES (%s,%s,%s,%s,%s)
                                           ON CONFLICT (academic_year, term) DO UPDATE SET start_date = EXCLUDED.start_date RETURNING id""",
                                        (p["academic_year"], p["term"], p["start_date"], p["end_date"], p["dates_are_synthetic"])).fetchone()[0]
        order = {k: i for i, k in enumerate(per)}
        n = {"students": 0, "courses": 0, "attempts": 0, "slots": 0, "completions": 0}
        for s in seed["students"]:
            sid = cur.execute("INSERT INTO user_account (email, password_hash, role) VALUES (%s, '!disabled-until-cli-sets-password', 'student') RETURNING id", (s["email"],)).fetchone()[0]
            cv = cur.execute("SELECT id FROM reference_version WHERE kind='curriculum' AND reference_key=%s AND status='published'", (s["curriculum_reference_key"],)).fetchone()[0]
            cur.execute("INSERT INTO student_profile (student_id, display_name, curriculum_version_id) VALUES (%s,%s,%s)", (sid, s["display_name"], cv)); n["students"] += 1
            for c in s["courses"]:
                rid = cur.execute("INSERT INTO course_record (student_id, course_code, course_title, entry_source) VALUES (%s,%s,%s,'catalogue') RETURNING id",
                                  (sid, c["course_code"], c["title"])).fetchone()[0]; n["courses"] += 1
                for i, a in enumerate(sorted(c["attempts"], key=lambda a: order[a["period"]]), 1):
                    cur.execute("""INSERT INTO course_attempt (student_id, course_record_id, academic_period_id, attempt_no, ects, grade_state, letter_grade)
                                   VALUES (%s,%s,%s,%s,%s,%s,%s)""", (sid, rid, per[a["period"]], i, a["ects"], "graded" if a["letter"] else "pending", a["letter"])); n["attempts"] += 1
                for sl in c.get("slots", []):
                    cur.execute("""INSERT INTO timetable_slot (student_id, course_record_id, academic_period_id, day_of_week, start_time, end_time)
                                   VALUES (%s,%s,%s,%s,%s,%s)""", (sid, rid, per[sl["period"]], sl["day_of_week"], sl["start_time"], sl["end_time"])); n["slots"] += 1
            for cr in s["completion_records"]:
                cur.execute("INSERT INTO completion_record (student_id, curriculum_version_id, requirement_code, requirement_type, status) VALUES (%s,%s,%s,%s,%s)",
                            (sid, cv, cr["requirement_code"], cr["requirement_type"], cr["status"])); n["completions"] += 1
    pub = conn.execute("SELECT kind, reference_key, version_label, verified_by_name FROM reference_version WHERE status='published' AND reference_key NOT LIKE 'RACE-%%' ORDER BY kind").fetchall()
    conflicts = conn.execute("""SELECT count(*) FROM timetable_slot a JOIN timetable_slot b ON a.student_id=b.student_id AND a.academic_period_id=b.academic_period_id
                                AND a.day_of_week=b.day_of_week AND a.id < b.id AND a.start_time < b.end_time AND b.start_time < a.end_time""").fetchone()[0]
    print(json.dumps({"published": [list(map(str, r)) for r in pub], "loaded": n, "timetable_conflicts_seeded": conflicts}, indent=1))
