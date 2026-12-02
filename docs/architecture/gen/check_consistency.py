"""Cross-artifact identifier consistency V0.2: database CHECK enums vs OpenAPI enums (explicit pairs),
grade-fact columns in schema / API / import file, module dependency table vs generator. Usage: python check_consistency.py <p2 root>"""
import re, sys, os, json, yaml, importlib.util, io, contextlib
root = sys.argv[1]
spec = yaml.safe_load(open(f"{root}/openapi/openapi.yaml", encoding="utf-8")); sql = open(f"{root}/database/schema.sql", encoding="utf-8").read()
S = spec["components"]["schemas"]
def db_enum(table, col):
    body = re.search(rf"CREATE TABLE {table} \((.*?)\n\);", sql, re.S).group(1)
    m = re.search(rf"^\s+{col}\s+text[^\n]*?CHECK \({col} IN \(([^)]*)\)\)", body, re.M)
    return sorted(v.strip().strip("'") for v in m.group(1).split(","))
def api_enum(schema, prop):
    p = S[schema]["properties"][prop]
    if "$ref" in p: p = S[p["$ref"].split("/")[-1]]
    e = p.get("enum") or next((x.get("enum") for x in p.get("anyOf", []) if "enum" in x), None)
    return sorted(x for x in e if x is not None)
PAIRS = [("user_account", "role", "UserSummary", "role"), ("reference_version", "kind", "ReferenceVersion", "kind"),
         ("reference_version", "status", "ReferenceVersion", "status"), ("grade_definition", "coefficient_status", "GradeDefinition", "coefficient_status"),
         ("grade_definition", "gpa_inclusion", "GradeDefinition", "gpa_inclusion"), ("grade_definition", "gpa_inclusion_status", "GradeDefinition", "gpa_inclusion_status"),
         ("grade_definition", "completion_classification", "GradeDefinition", "completion_classification"),
         ("grade_definition", "completion_classification_status", "GradeDefinition", "completion_classification_status"),
         ("grade_definition", "earned_credit", "GradeDefinition", "earned_credit"), ("grade_definition", "earned_credit_status", "GradeDefinition", "earned_credit_status"),
         ("grading_policy", "repeat_policy_status", "GradingPolicy", "repeat_policy_status"), ("grading_policy", "rounding_mode", "GradingPolicy", "rounding_mode"),
         ("curriculum", "language", "CurriculumHeader", "language"), ("curriculum", "total_ects_status", "CurriculumHeader", "total_ects_status"),
         ("curriculum_course", "course_type", "CurriculumCourse", "course_type"), ("course_record", "entry_source", "CourseRecord", "entry_source"),
         ("course_attempt", "grade_state", "CourseAttempt", "grade_state"), ("course_attempt", "data_origin", "CourseAttempt", "data_origin"),
         ("completion_record", "requirement_type", "CompletionRecord", "requirement_type"), ("completion_record", "status", "CompletionRecord", "status"),
         ("completion_record", "evidence_origin", "CompletionRecord", "evidence_origin"), ("academic_period", "term", "AcademicPeriod", "term"),
         ("study_plan", "status", "StudyPlan", "status"), ("study_session", "origin", "StudySession", "origin")]
out = []
for t, c, s, p in PAIRS:
    d, a = db_enum(t, c), api_enum(s, p); out.append({"pair": f"{t}.{c} = {s}.{p}", "ok": d == a, "db": d, "api": a})
# grade facts: schema columns = API required = import file keys
cols = {"coefficient", "coefficient_status", "gpa_inclusion", "gpa_inclusion_status", "completion_classification", "completion_classification_status", "earned_credit", "earned_credit_status"}
body = re.search(r"CREATE TABLE grade_definition \((.*?)\n\);", sql, re.S).group(1)
dbcols = {m for m in re.findall(r"^\s+(\w+)\s", body, re.M)}
imp = json.load(open(f"{root}/database/import-formats/grading-scheme.ba-v1.1-provisional.json"))["content"]["grades"]
out.append({"pair": "grade facts: schema.sql columns, OpenAPI GradeDefinition, import file", "ok": cols <= dbcols and cols <= set(S["GradeDefinition"]["required"]) and all(cols <= set(g) for g in imp) and "interpretation_status" not in dbcols})
# dependency graph
spec_ = importlib.util.spec_from_file_location("ga", os.path.join(os.path.dirname(os.path.abspath(__file__)), "gen_arch.py"))
sys.argv = ["x", f"{root}/diagrams"]
with contextlib.redirect_stdout(io.StringIO()):
    ga = importlib.util.module_from_spec(spec_); spec_.loader.exec_module(ga)
# PA-14: the blueprint is found in any of the package layouts (sandbox root, project folder, ZIP docs/), else the check FAILS loudly
BP_NAME = "Architecture_Foundation_and_Technical_Blueprint_V0.2.md"
BP_CANDIDATES = [os.path.join(root, *p, BP_NAME) for p in ((), ("source-markdown",), ("docs", "source-markdown"), ("docs",))]
bp_path = next((p for p in BP_CANDIDATES if os.path.exists(p)), None)
if bp_path is None: print("FAIL blueprint markdown not found; looked in:", BP_CANDIDATES)
bp = open(bp_path, encoding="utf-8").read() if bp_path else ""
rows = dict(re.findall(r"^\| (M\d+) \| ((?:M\d+(?:, )?)+|none) \|$", bp, re.M))
rows = {k: v for k, v in rows.items() if k in ga.DEPS}
table_ok = bool(rows) and all(sorted(ga.DEPS[k]) == sorted([] if v == "none" else v.split(", ")) for k, v in rows.items()) and len(rows) == 12
out.append({"pair": "blueprint dependency table = gen_arch.DEPS (19 edges)", "ok": table_ok and sum(len(v) for v in ga.DEPS.values()) == 19})
ini = open(f"{root}/contracts/importlinter.ini").read()
out.append({"pair": "importlinter.ini generated from the same DEPS (19 edges)", "ok": "V0.2, 19 edges" in ini and "w1-boundary" in ini and "may use only M1.public, M3.public, M4.public, M6.public, M10.public" in ini})
for o in out: print("PASS" if o["ok"] else "FAIL", o["pair"], "" if o["ok"] else o)
json.dump({"result": "PASS" if all(o["ok"] for o in out) else "FAIL", "checks": out}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "consistency_check.json"), "w"), indent=1)
print(f"{sum(o['ok'] for o in out)}/{len(out)} passed")
sys.exit(0 if all(o["ok"] for o in out) else 1)
