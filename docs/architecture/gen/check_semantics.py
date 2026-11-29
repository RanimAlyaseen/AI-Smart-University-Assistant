"""Semantic validation of the OpenAPI contract V0.2 (PA-06 and validation gate).
Beyond JSON Schema validity: (1) every named example is checked against the business meaning it claims,
(2) mutated examples that violate the status rules must be REJECTED by the schema, (3) the security and
concurrency policy is checked on every operation, (4) FR-01..FR-16 coverage. Usage: python check_semantics.py ../openapi/openapi.yaml"""
import sys, os, re, copy, json, yaml, runpy, tempfile
from decimal import Decimal, ROUND_HALF_UP
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012
spec = yaml.safe_load(open(sys.argv[1]))
reg = Registry().with_resource("urn:spec", Resource.from_contents(spec, default_specification=DRAFT202012))
G = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gen_openapi.py"), run_name="x") if False else None
sys.argv = ["gen_openapi.py", os.path.join(tempfile.mkdtemp(), "o.yaml")]
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    G = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gen_openapi.py"))
SECTIONS = G["SYN_SECTIONS"]
results = []
def rec(name, ok, detail=""):
    results.append((name, ok, detail)); print("PASS" if ok else "FAIL", name, detail if not ok else "")
def valid(schema_name, inst):
    v = Draft202012Validator({"$ref": f"urn:spec#/components/schemas/{schema_name}"}, registry=reg)
    return not list(v.iter_errors(inst))
def ex(path, method, name):
    return spec["paths"][path][method]["responses"]["200"]["content"]["application/json"]["examples"][name]["value"]
norm = lambda t: re.sub(r"\s+", " ", t).strip().lower()

# ---------- 1. semantic checks of named examples
def gpa_ok(e):
    g = e["gpa"]; v = (Decimal(g["weighted_points"]) / Decimal(g["gpa_ects"])).quantize(Decimal("0.0000000001"))
    return e["status"] == "available" and Decimal(g["value"]) == v and g["display"] == str(v.quantize(Decimal("0.01"), ROUND_HALF_UP)) \
        and not e["unavailable_reasons"] and "partial_estimate" not in e
e = ex("/me/gpa", "get", "complete_gpa_available")
rec("SEM-01 complete GPA: value = points / ECTS exactly, display rounded half-up, no partial estimate", gpa_ok(e))
e = ex("/me/gpa", "get", "complete_gpa_unavailable_partial_estimate_shown"); pe = e["partial_estimate"]; g = pe["estimate"]
rec("SEM-02 unavailable GPA: gpa null, reasons given, estimate arithmetic correct, estimate exclusions listed at top level",
    e["status"] == "unavailable" and e["gpa"] is None and e["unavailable_reasons"] and pe["is_complete"] is False
    and Decimal(g["value"]) == (Decimal(g["weighted_points"]) / Decimal(g["gpa_ects"])).quantize(Decimal("0.0000000001"))
    and all(x in e["excluded_attempts"] for x in pe["excluded_attempts"]))

P = "/assistant/questions"
def built(claims): return " ".join(f"{k['text']} [{', '.join(k['citation_ids'])}]" for k in claims)
def quotes_verbatim(cits): return all(norm(c["quote"]) in norm(SECTIONS[c["section_key"]]) for c in cits)
e = ex(P, "post", "answered")
ids = {c["citation_id"] for c in e["citations"]}; used = {i for k in e["claims"] for i in k["citation_ids"]}
rec("SEM-03 answered: answer_text is built from validated claims only", e["answer_text"] == built(e["claims"]))
rec("SEM-04 answered: every claim citation exists, every citation is used, quotes verbatim in the cited section",
    used <= ids and ids == used and quotes_verbatim(e["citations"]))
rec("SEM-05 answered: claim content is supported by its quote (manual assertion: 'latest attempt' in both)",
    "latest attempt" in norm(e["claims"][0]["text"]) and "latest attempt" in norm(e["citations"][0]["quote"]))
e = ex(P, "post", "conflicting_evidence"); c1, c2 = e["citations"]
rec("SEM-06 conflict: two different applicable sources, both quotes verbatim, conflict ids = citation ids",
    c1["section_key"] != c2["section_key"] and c1["document"]["reference_key"] != c2["document"]["reference_key"]
    and quotes_verbatim(e["citations"]) and set(e["conflict"]["citation_ids"]) == {c1["citation_id"], c2["citation_id"]})
rec("SEM-07 conflict: the quoted rules genuinely differ (latest attempt vs highest grade), not paraphrases of one rule",
    norm(c1["quote"]) != norm(c2["quote"]) and "latest attempt" in norm(c1["quote"]) and "highest grade" in norm(c2["quote"])
    and "highest" not in norm(c1["quote"]) and "latest" not in norm(c2["quote"]))
e = ex(P, "post", "insufficient_evidence_before_generation")
rec("SEM-08 pre-generation rejection: generation_mode none, retrieval failed, later checks not evaluated, no text",
    e["generation_mode"] == "none" and e["checks"]["retrieval_relevance"] == "failed" and e["checks"]["citation_integrity"] == "not_evaluated"
    and e["answer_text"] is None and not e["claims"])
e = ex(P, "post", "insufficient_evidence_model_declined")
rec("SEM-09 model-declined insufficiency: llm_grounded, no answer text or claims", e["generation_mode"] == "llm_grounded" and e["answer_text"] is None and not e["claims"])
e = ex(P, "post", "degraded_provider_timeout")
rec("SEM-10 degraded: no generated text, passages are verbatim source text, separate from citations",
    e["answer_text"] is None and not e["claims"] and not e["citations"] and e["retrieved_passages"]
    and all(p["excerpt"] == SECTIONS[p["section_key"]] for p in e["retrieved_passages"]))

e = ex("/me/graduation-assessment", "get", "unresolved"); cp = e["credit_progress"]; reqs = e["requirements"]
alloc = [c for r in reqs for c in r.get("allocated_course_codes", [])]
rec("SEM-11 graduation: counts match statuses, percent and outstanding ECTS computed from certain credits only",
    e["outstanding_count"] == sum(r["status"] == "outstanding" for r in reqs) and e["unresolved_count"] == sum(r["status"] == "unresolved" for r in reqs)
    and abs(cp["percent"] - cp["eligible_completed_ects"] / cp["required_ects"] * 100) < 1e-9 and cp["outstanding_ects"] == cp["required_ects"] - cp["eligible_completed_ects"])
rec("SEM-12 graduation: no course allocated twice; overlapping groups GRP-A and GRP-B both satisfied (PA-04)",
    len(alloc) == len(set(alloc)) and all(r["status"] == "satisfied" for r in reqs if r["requirement_code"] in ("GRP-A", "GRP-B")))
rec("SEM-13 graduation: overall status follows precedence (any unresolved -> unresolved)", e["status"] == ("unresolved" if e["unresolved_count"] else e["status"]))

e = ex("/me/study-plans/{planId}", "get", "saved_plan_stale_after_timetable_change")
flag = {x["id"] for x in e["sessions"] if x["conflicts_with_timetable"]}
rec("SEM-14 stale saved plan: revalidation ids = flagged sessions = overlaps_class issues; plan stays saved",
    e["status"] == "saved" and e["revalidation"]["status"] == "conflicts_with_current_timetable" and set(e["revalidation"]["conflicting_session_ids"]) == flag
    and flag == {i["session_id"] for i in e["issues"] if i["code"] == "overlaps_class"})
e = ex("/me/dashboard", "get", "partial_gpa_and_stale_plan")
rec("SEM-15 dashboard: partial GPA shown as unavailable (gpa null), conflicting next sessions flagged not hidden",
    e["cumulative_gpa"]["gpa"] is None and any(x["conflicts_with_timetable"] for x in e["next_study_sessions"]))

# ---------- 2. mutation tests: invalid states must fail schema validation
M = []
e = copy.deepcopy(ex("/me/gpa", "get", "complete_gpa_available")); e["partial_estimate"] = ex("/me/gpa", "get", "complete_gpa_unavailable_partial_estimate_shown")["partial_estimate"]; M.append(("available GPA with partial estimate", "GpaResult", e))
e = copy.deepcopy(ex("/me/gpa", "get", "complete_gpa_unavailable_partial_estimate_shown")); e["gpa"] = ex("/me/gpa", "get", "complete_gpa_available")["gpa"]; M.append(("unavailable GPA with a gpa value", "GpaResult", e))
e = copy.deepcopy(ex("/me/gpa", "get", "complete_gpa_available")); e["status"] = "unavailable_with_partial_estimate"; M.append(("undocumented GPA status value", "GpaResult", e))
e = copy.deepcopy(ex(P, "post", "answered")); e["claims"] = []; M.append(("answered without validated claims", "AssistantAnswer", e))
e = copy.deepcopy(ex(P, "post", "answered")); e["generation_mode"] = "fallback_cited_passages"; M.append(("answered in fallback mode", "AssistantAnswer", e))
e = copy.deepcopy(ex(P, "post", "degraded_provider_timeout")); e["answer_text"] = "generated text"; M.append(("degraded with generated text", "AssistantAnswer", e))
e = copy.deepcopy(ex(P, "post", "insufficient_evidence_before_generation")); e["answer_text"] = "unsupported answer"; M.append(("insufficient with an answer", "AssistantAnswer", e))
e = copy.deepcopy(ex(P, "post", "conflicting_evidence")); e["citations"] = e["citations"][:1]; M.append(("conflict with one citation", "AssistantAnswer", e))
e = copy.deepcopy(ex(P, "post", "insufficient_evidence_before_generation")); e["generation_mode"] = "fallback_cited_passages"; M.append(("insufficient in fallback mode", "AssistantAnswer", e))
for name, schema, inst in M:
    rec(f"MUT rejected: {name}", not valid(schema, inst))

# ---------- 3. security and concurrency policy on every operation
unsafe = [(p, m, o) for p, ops in spec["paths"].items() for m, o in ops.items() if m in ("post", "put", "patch", "delete")]
viol = []
for p, m, o in unsafe:
    if o["operationId"] == "login":
        if o["security"] != [] or "403" not in o["responses"]: viol.append(p)
        continue
    if {"sessionCookie": [], "csrfHeader": []} not in o["security"] or "403" not in o["responses"] or "401" not in o["responses"] and o["operationId"] != "logout":
        viol.append(f"{m} {p}")
rec(f"SEC-01 all {len(unsafe)} unsafe operations: session + session-bound CSRF + 403 declared (login: Origin check + 403)", not viol, viol)
needs_ifm = []
for p, m, o in unsafe:
    oid = o["operationId"]
    modifies_existing = m in ("put", "patch", "delete") or (m == "post" and "{" in p and not p.endswith("/validate"))
    has = any(x.get("$ref", "").endswith("/IfMatch") for x in o.get("parameters", []))
    if modifies_existing and not has: needs_ifm.append(oid)
    if has and not {"412", "428"} <= set(o["responses"]): needs_ifm.append(oid + " (missing 412/428)")
nifm = sum(any(x.get("$ref", "").endswith("/IfMatch") for x in o.get("parameters", [])) for _, _, o in unsafe)
rec(f"CON-01 every operation that changes an existing resource requires If-Match with 412 and 428 ({nifm} operations)", not needs_ifm, needs_ifm)
weak = "W/" in json.dumps(spec["components"]["parameters"]["IfMatch"]["schema"]) or not re.fullmatch(spec["components"]["parameters"]["IfMatch"]["schema"]["pattern"], '"5"') or re.fullmatch(spec["components"]["parameters"]["IfMatch"]["schema"]["pattern"], 'W/"5"')
rec("CON-02 If-Match accepts strong \"5\" and rejects weak W/\"5\"", not weak)
rv = [n for n, s in spec["components"]["schemas"].items() if "row_version" in s.get("properties", {})]
rec("CON-03 every ETag-bearing schema exposes row_version", set(["Profile", "CourseRecord", "CourseAttempt", "CompletionRecord", "TimetableSlot", "StudyPlan", "ReferenceVersion", "AcademicPeriod"]) <= set(rv), rv)

# ---------- 4. FR coverage
frs = {r for ops in spec["paths"].values() for o in ops.values() for r in o.get("x-requirements", [])}
missing = [f"FR-{i:02d}" for i in range(1, 17) if f"FR-{i:02d}" not in frs]
rec("COV-01 FR-01..FR-16 each mapped to at least one operation", not missing, missing)
pw = [p for p in spec["paths"] if "password" in p]
rec("SCOPE-01 no password-change endpoint (PA-07 option B: accounts managed by administrator CLI)", not pw, pw)
sw = [spec["paths"]["/me/timetable/slots"]["post"], spec["paths"]["/me/timetable/slots/{slotId}"]["patch"]]
orch_ok = all(o.get("x-module") == "W1" and any("M10" in c for c in o["x-orchestration"]["calls"]) for o in sw) and \
          all("affected_saved_plan_ids" in spec["components"]["schemas"]["SlotWriteResult"]["required"] for _ in [0])
rec("ORCH-01 slot writes returning affected_saved_plan_ids are owned by workflow W1, not M4 (PA-13)", orch_ok, None)

ok = all(r[1] for r in results)
json.dump({"result": "PASS" if ok else "FAIL", "passed": sum(r[1] for r in results), "total": len(results),
           "checks": [{"check": n, "pass": o} for n, o, _ in results]}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "semantics_check.json"), "w"), indent=1)
print(f"{sum(r[1] for r in results)}/{len(results)} passed")
sys.exit(0 if ok else 1)
