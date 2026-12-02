"""Representative requests against the running mock; every 2xx body is validated against the contract schema."""
import sys, json, urllib.request, yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012
spec = yaml.safe_load(open(sys.argv[1])); B = sys.argv[2]
reg = Registry().with_resource("urn:spec", Resource.from_contents(spec, default_specification=DRAFT202012))
def call(method, path, headers=None, body=None):
    req = urllib.request.Request(B + path, method=method, headers=headers or {}, data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req) as r: return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e: return e.code, dict(e.headers), e.read()
def schema_ok(name, raw):
    return not list(Draft202012Validator({"$ref": f"urn:spec#/components/schemas/{name}"}, registry=reg).iter_errors(json.loads(raw)))
CS = {"X-CSRF-Token": "t", "Content-Type": "application/json"}
T = [
 ("GET /health", lambda: call("GET", "/health"), lambda s, h, b: s == 200 and schema_ok("Health", b)),
 ("GET /me/gpa example=complete_gpa_unavailable_partial_estimate_shown", lambda: call("GET", "/me/gpa?scope=cumulative", {"Prefer": "example=complete_gpa_unavailable_partial_estimate_shown"}),
  lambda s, h, b: s == 200 and schema_ok("GpaResult", b) and json.loads(b)["gpa"] is None),
 ("POST /assistant/questions example=conflicting_evidence", lambda: call("POST", "/assistant/questions", {**CS, "Prefer": "example=conflicting_evidence"}, {"question": "Which grade counts?"}),
  lambda s, h, b: s == 200 and schema_ok("AssistantAnswer", b) and json.loads(b)["answer_status"] == "conflicting_evidence"),
 ("POST /assistant/questions without CSRF -> 403", lambda: call("POST", "/assistant/questions", {"Content-Type": "application/json"}, {"question": "x"}), lambda s, h, b: s == 403),
 ("PATCH /me/study-plans/{id} without If-Match -> 428", lambda: call("PATCH", "/me/study-plans/00000000-0000-4000-8000-000000000001", CS, {}), lambda s, h, b: s == 428),
 ("PATCH /me/study-plans/{id} with weak ETag -> 412", lambda: call("PATCH", "/me/study-plans/00000000-0000-4000-8000-000000000001", {**CS, "If-Match": 'W/"3"'}, {}), lambda s, h, b: s == 412),
 ("PATCH /me/study-plans/{id} with strong ETag -> 200 + ETag", lambda: call("PATCH", "/me/study-plans/00000000-0000-4000-8000-000000000001", {**CS, "If-Match": '"3"'}, {}),
  lambda s, h, b: s == 200 and h.get("ETag") == '"1"' and schema_ok("StudyPlan", b)),
 ("GET /me/graduation-assessment", lambda: call("GET", "/me/graduation-assessment"), lambda s, h, b: s == 200 and schema_ok("GraduationAssessment", b)),
 ("GET /me/dashboard", lambda: call("GET", "/me/dashboard"), lambda s, h, b: s == 200 and schema_ok("Dashboard", b)),
 ("POST /auth/logout -> 204", lambda: call("POST", "/auth/logout", CS), lambda s, h, b: s == 204),
]
ok = 0
for name, f, check in T:
    s, h, b = f(); good = check(s, h, b); ok += good; print("PASS" if good else "FAIL", name, s)
print(f"{ok}/{len(T)} passed"); json.dump({"passed": ok, "total": len(T)}, open(sys.argv[3], "w")); sys.exit(0 if ok == len(T) else 1)
