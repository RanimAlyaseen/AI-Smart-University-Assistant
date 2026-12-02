"""PA-12 measurement: correctness and runtime of graduation allocation, V0.2 (old) vs the current version (V0.2.2).
Usage: python eval/graduation_scalability.py <path-to-old-graduation.py or ''> <out.json>"""
import sys, os, json, time, importlib.util, platform
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "reference_impl")); sys.path.insert(0, os.path.join(HERE, "..", "reference_impl", "tests"))
from decimal import Decimal as D
import sua_domain.graduation as new
from synthetic_curricula import realistic, student

def load_old(path):
    if not path: return None
    spec = importlib.util.spec_from_file_location("old_grad", path); m = importlib.util.module_from_spec(spec); sys.modules["old_grad"] = m; spec.loader.exec_module(m); return m

def flat(mod, n):
    reqs = [mod.Requirement(f"C{i}", "compulsory_course", course_code=f"K{i}") for i in range(n)]
    cur = mod.Curriculum("v1", {f"K{i}": D(6) for i in range(n)}, tuple(reqs), (), D(6 * n))
    return cur, [mod.CourseOutcome(f"K{i}", "completed", D(6), "eligible") for i in range(n)], [], "estimated_satisfied"

def run(mod, cur, outs, recs, expect, reps=5):
    best = None
    for _ in range(reps):
        t0 = time.perf_counter(); a = mod.assess(cur, outs, recs, "satisfied"); dt = time.perf_counter() - t0
        best = dt if best is None else min(best, dt)
    limit = sum(1 for _, w in a.requirements.values() if w == "allocation_search_limit")
    return {"status": a.status, "expected": expect, "correct": a.status == expect, "search_limit_requirements": limit, "best_of_5_ms": round(best * 1000, 2)}

old = load_old(sys.argv[1] if len(sys.argv) > 1 else "")
cases = []
for n in (16, 18, 20, 40, 60):
    cases.append((f"{n} completed compulsory courses (flat)", lambda m, n=n: flat(m, n)))
def real(n, complete):
    def f(m):
        cur, pool = realistic(n_compulsory=n)
        if complete == "clean": outs, recs = student(pool, n, n, pool[:10], use_eq=False); return cur, outs, recs, "estimated_satisfied"
        if complete: outs, recs = student(pool, n, n, pool[:10]); return cur, outs, recs, "unresolved"   # SYN101 only via provisional equivalency
        outs, recs = student(pool, n, n - 5, pool[:4], unresolved=pool[4:7], internship=False); return cur, outs, recs, "unresolved"
    return f
for n in (40, 60):
    cases.append((f"realistic {n}+16+1 courses, overlapping tracks, all requirements met", real(n, "clean")))
    cases.append((f"realistic {n}+16+1 courses, overlapping tracks, equivalencies, complete", real(n, True)))
    cases.append((f"realistic {n}+16+1 courses, 5 missing, 3 unresolved electives", real(n, False)))
res = {"python": platform.python_version(), "machine": platform.machine(), "cases": []}
for name, mk in cases:
    row = {"case": name}
    cur, outs, recs, exp = mk(new); row["current"] = run(new, cur, outs, recs, exp)
    if old is not None:
        try:
            cur, outs, recs, exp = mk(old); row["v0_2"] = run(old, cur, outs, recs, exp, reps=1)
        except Exception as e:
            row["v0_2"] = {"error": type(e).__name__}
    res["cases"].append(row); print(json.dumps(row))
json.dump(res, open(sys.argv[2], "w"), indent=1)
ok = all(r["current"]["correct"] and r["current"]["search_limit_requirements"] == 0 for r in res["cases"])
print("current all correct:", ok); sys.exit(0 if ok else 1)
