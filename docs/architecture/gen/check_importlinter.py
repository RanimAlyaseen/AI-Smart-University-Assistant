"""Executes the generated import-linter contracts against a stub package that mirrors the planned layout.
Pass 1: stub obeys DEPS -> all contracts must be KEPT. Pass 2: each seeded violation must make lint-imports fail."""
import os, sys, shutil, subprocess, tempfile, json, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("ga", os.path.join(HERE, "gen_arch.py"))
sys.argv = ["gen_arch.py", os.path.join(HERE, "..", "diagrams")]
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    ga = importlib.util.module_from_spec(spec); spec.loader.exec_module(ga)
LINT = sys.argv_lint if hasattr(sys, "argv_lint") else os.environ.get("LINT", "lint-imports")
pk = {k: p for k, (n, p) in ga.MODULES.items()}

def build(root, extra=None):
    app = os.path.join(root, "app"); os.makedirs(os.path.join(app, "core"), exist_ok=True)
    for f in ("app/__init__.py", "app/core/__init__.py", "app/core/db.py"): open(os.path.join(root, f), "w").close()
    os.makedirs(os.path.join(app, "modules"), exist_ok=True); open(os.path.join(app, "modules", "__init__.py"), "w").close()
    for k, p in pk.items():
        d = os.path.join(app, "modules", p); os.makedirs(os.path.join(d, "domain"), exist_ok=True)
        open(os.path.join(d, "__init__.py"), "w").close(); open(os.path.join(d, "domain", "__init__.py"), "w").write("")
        for f in ("models", "schemas"): open(os.path.join(d, f + ".py"), "w").write("")
        open(os.path.join(d, "repository.py"), "w").write(f"from app.modules.{p} import models\nimport app.core.db\n")
        deps = "".join(f"from app.modules.{pk[x]} import public as _{pk[x]}\n" for x in ga.DEPS[k])
        open(os.path.join(d, "service.py"), "w").write(f"from app.modules.{p} import repository, domain\n" + deps)
        open(os.path.join(d, "public.py"), "w").write(f"from app.modules.{p} import service\n")
        open(os.path.join(d, "api.py"), "w").write(f"from app.modules.{p} import service, schemas\nfrom app.modules.identity import public as _auth\n")
    wf = os.path.join(app, "workflows"); os.makedirs(wf, exist_ok=True); open(os.path.join(wf, "__init__.py"), "w").close()
    for w, (n, p, d) in ga.WORKFLOWS.items():
        open(os.path.join(root, "app", *p.split(".")) + ".py", "w").write("".join(f"from app.modules.{pk[x]} import public as _{pk[x]}\n" for x in d) + "from app.modules.identity import public as _auth\n")
    for path, line in (extra or []):
        with open(os.path.join(root, path), "a") as fh: fh.write(line + "\n")

def run(extra=None):
    root = tempfile.mkdtemp(); build(root, extra)
    shutil.copy(os.path.join(HERE, "..", "contracts", "importlinter.ini"), os.path.join(root, ".importlinter"))
    r = subprocess.run([LINT, "--no-cache"], cwd=root, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": root})
    shutil.rmtree(root); return r

res = {}
r = run(); kept = r.stdout.count("KEPT"); broken = r.stdout.count("BROKEN")
res["conforming_stub"] = {"exit": r.returncode, "kept": kept, "broken": broken}
VIOL = {
 "M11 imports M8 (AI) directly": [("app/modules/dashboard/service.py", "from app.modules.ai_gateway import public")],
 "M10 imports M11 (would create cycle)": [("app/modules/planner/service.py", "from app.modules.dashboard import public")],
 "M6 imports M3 internals (repository)": [("app/modules/calculation/service.py", "from app.modules.records import repository")],
 "M6 domain imports sqlalchemy-backed db": [("app/modules/calculation/domain/__init__.py", "import app.core.db")],
 "M3 domain imports its own repository (layer)": [("app/modules/records/domain/__init__.py", "from app.modules.records import repository")],
 "M4 imports M10 to report affected plans (PA-13)": [("app/modules/timetable/service.py", "from app.modules.planner import public")],
 "M4 imports the W1 workflow (PA-13)": [("app/modules/timetable/api.py", "from app.workflows import timetable_change")],
 "W1 imports M10 internals (PA-13)": [("app/workflows/timetable_change.py", "from app.modules.planner import repository")],
}
for name, ex in VIOL.items():
    r = run(ex); res[name] = {"exit": r.returncode, "detected": r.returncode != 0}
print(json.dumps(res, indent=1))
ok = res["conforming_stub"]["exit"] == 0 and res["conforming_stub"]["broken"] == 0 and all(v["detected"] for k, v in res.items() if k != "conforming_stub")
json.dump({"result": "PASS" if ok else "FAIL", **res}, open(os.path.join(HERE, "importlinter_check.json"), "w"), indent=1)
sys.exit(0 if ok else 1)
