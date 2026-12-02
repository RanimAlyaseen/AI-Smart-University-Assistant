"""Validation gate runner (PA-14). Cross-platform (Linux, macOS, Windows PowerShell). No psql needed.

Configuration (environment variables):
  SUA_PG_ADMIN_DSN  libpq DSN of a PostgreSQL 16 server where the user may CREATE/DROP DATABASE
                    default: "host=localhost port=5432 user=postgres dbname=postgres"
                    (set PGPASSWORD or use a .pgpass / pgpass.conf file for the password)
  SUA_GATE_KEEP_DB  "1" keeps the temporary databases for inspection (default: drop them)
  LINT_IMPORTS      path of the lint-imports executable (default: found on PATH)

Every database item runs in its own freshly created database with a unique name (sua_gate_<id>_<item>), which is
dropped afterwards. The runner prints one line per item, writes gen/gate_result.json and exits 1 if ANY item fails or
errors; it never reports the whole run as passed when one item did not pass.
Usage (from the package root):  python tools/run_gate.py [--skip-db]
"""
import os, sys, subprocess, json, uuid, time, shutil, re
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PY = sys.executable
ADMIN = os.environ.get("SUA_PG_ADMIN_DSN", "host=localhost port=5432 user=postgres dbname=postgres")
RUN_ID = uuid.uuid4().hex[:8]
SKIP_DB = "--skip-db" in sys.argv
ENV = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
results = []

def record(item, kind, ok, detail):
    results.append({"item": item, "kind": kind, "result": ok, "detail": detail})
    print(f"[{ok:^11}] {item}: {detail}", flush=True)

def run_cmd(item, kind, args, expect=None, env=None, cwd=ROOT, timeout=600):
    t0 = time.time()
    try:
        p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, env={**ENV, **(env or {})}, timeout=timeout, encoding="utf-8", errors="replace")
    except Exception as e:
        record(item, kind, "ERROR", f"{type(e).__name__}: {e}"); return None
    out = (p.stdout + p.stderr).strip()
    last = [l for l in out.splitlines() if l.strip()][-1:] or [""]
    ok = p.returncode == 0 and (expect is None or re.search(expect, out) is not None)
    record(item, kind, "PASS" if ok else "FAIL", f"exit={p.returncode}; {last[0][:160]} ({time.time() - t0:.1f}s)")
    return p

def psycopg():
    import psycopg as _p
    return _p

def dsn_for(db):
    parts = [kv for kv in ADMIN.split() if not kv.startswith("dbname=")]
    return " ".join(parts + [f"dbname={db}"])

def create_db(tag):
    pg = psycopg(); name = f"sua_gate_{RUN_ID}_{tag}"
    with pg.connect(ADMIN, autocommit=True) as c:
        c.execute(f'CREATE DATABASE "{name}"')
    return name

def drop_db(name):
    if os.environ.get("SUA_GATE_KEEP_DB") == "1": return
    pg = psycopg()
    with pg.connect(ADMIN, autocommit=True) as c:
        c.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')

def exec_script(db, path):
    """Run a SQL script with the simple-query protocol (multiple statements, DO blocks); collect NOTICE lines."""
    pg = psycopg(); notices = []
    sql = open(path, encoding="utf-8").read()
    sql = "\n".join(l for l in sql.splitlines() if not l.startswith("\\"))          # drop psql meta-commands
    with pg.connect(dsn_for(db), autocommit=True) as c:
        c.add_notice_handler(lambda d: notices.append(d.message_primary))
        res = c.pgconn.exec_(sql.encode("utf-8"))
        if res.status not in (pg.pq.ExecStatus.COMMAND_OK, pg.pq.ExecStatus.TUPLES_OK, pg.pq.ExecStatus.EMPTY_QUERY):
            raise RuntimeError(res.error_message.decode("utf-8", "replace").strip())
    return notices

def db_items():
    try:
        with psycopg().connect(ADMIN, autocommit=True) as c:
            ver = c.execute("SHOW server_version").fetchone()[0]
        record("G0 database server reachable", "Environment", "PASS", f"PostgreSQL {ver}")
    except Exception as e:
        record("G0 database server reachable", "Environment", "ERROR", f"{type(e).__name__}: {str(e).strip()[:160]} (set SUA_PG_ADMIN_DSN)")
        for it in ("G4 database creation", "G5 constraint tests", "G6 concurrency tests", "G7a dev database init", "G7 dev seed load", "G13 retrieval experiment"):
            record(it, "Schema test", "NOT RUN", "database unavailable")
        return
    # G4 + G5 + G6 share one database (G5 rolls back, G6 cleans up)
    db = None
    try:
        db = create_db("schema")
        exec_script(db, os.path.join(ROOT, "database", "schema.sql"))
        with psycopg().connect(dsn_for(db)) as c:
            t = c.execute("select count(*) from information_schema.tables where table_schema='public' and table_type='BASE TABLE'").fetchone()[0]
            f = c.execute("select count(*) from information_schema.table_constraints where table_schema='public' and constraint_type='FOREIGN KEY'").fetchone()[0]
        record("G4 database creation", "Schema test", "PASS" if (t, f) == (22, 33) else "FAIL", f"{t} tables, {f} foreign keys (expected 22, 33)")
        try:
            notes = exec_script(db, os.path.join(ROOT, "database", "schema_smoke_test.sql"))
            n = sum(1 for m in notes if m.startswith("PASS"))
            record("G5 constraint tests", "Schema test", "PASS" if n == 17 else "FAIL", f"{n} of 17 PASS notices")
        except Exception as e:
            record("G5 constraint tests", "Schema test", "FAIL", str(e)[:200])
        run_cmd("G6 concurrency tests", "Schema test", [PY, "database/concurrency_test.py", dsn_for(db), os.path.join("gen", "concurrency_results.json")], expect=r'"passed": 5, "total": 5')
    except Exception as e:
        record("G4 database creation", "Schema test", "FAIL", str(e)[:200])
    finally:
        if db: drop_db(db)
    db = None
    try:
        db = f"sua_gate_{RUN_ID}_seed"           # PA-22: the same path a developer uses (init script, then seed)
        p = run_cmd("G7a dev database init (tools/init_dev_db.py)", "Schema test", [PY, "tools/init_dev_db.py", "--db", db], expect=r"22 tables, 33 foreign keys")
        if p.returncode != 0: raise RuntimeError("init_dev_db failed; seed not attempted")
        run_cmd("G7 import validation + dev seed load", "Spec + schema test", [PY, "tools/seed_dev.py", dsn_for(db), "."], env={"APP_ENV": "development"}, expect=r'"students": 2')
    except Exception as e:
        record("G7 import validation + dev seed load", "Spec + schema test", "FAIL", str(e)[:200])
    finally:
        if db: drop_db(db)
    db = None
    try:
        db = create_db("eval")
        run_cmd("G13 retrieval paraphrase experiment", "Experiment", [PY, "eval/retrieval_experiment.py", dsn_for(db), "eval/retrieval_paraphrase_set.json"])
    except Exception as e:
        record("G13 retrieval paraphrase experiment", "Experiment", "FAIL", str(e)[:200])
    finally:
        if db: drop_db(db)

def main():
    print(f"SUA validation gate, run {RUN_ID}, package {ROOT}")
    validator = shutil.which("openapi-spec-validator")
    run_cmd("G1 OpenAPI structural validation", "Specification", [validator or "openapi-spec-validator", "openapi/openapi.yaml"], expect="OK") if validator else \
        run_cmd("G1 OpenAPI structural validation", "Specification", [PY, "-c", "from openapi_spec_validator import validate; from openapi_spec_validator.readers import read_from_filename as r; validate(r('openapi/openapi.yaml')[0]); print('OK')"], expect="OK")
    run_cmd("G2 JSON Schema example validation", "Specification", [PY, "gen/check_examples.py", "openapi/openapi.yaml"], expect=r"failed 0")
    run_cmd("G3 semantic, mutation, security, concurrency, coverage, orchestration", "Specification", [PY, "gen/check_semantics.py", "openapi/openapi.yaml"])
    if SKIP_DB:
        for it in ("G4", "G5", "G6", "G7a", "G7", "G13"): record(f"{it} (database item)", "Schema test", "NOT RUN", "--skip-db given")
    else:
        db_items()
    run_cmd("G8 executable domain specifications", "Reference code", [PY, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=os.path.join(ROOT, "reference_impl"), expect=r"\d+ passed")
    run_cmd("G9 cycle check (modules + workflows)", "Architecture", [PY, "gen/gen_arch.py", "diagrams"], expect=r"'acyclic': True")
    lint = os.environ.get("LINT_IMPORTS") or shutil.which("lint-imports")
    if lint and os.sep in lint: lint = os.path.abspath(lint)  # relative paths are resolved from the caller's directory
    if lint:
        run_cmd("G10 import-linter contracts + seeded violations", "Architecture", [PY, "gen/check_importlinter.py"], env={"LINT": lint})
    else:
        record("G10 import-linter contracts + seeded violations", "Architecture", "NOT RUN", "lint-imports not found (pip install import-linter or set LINT_IMPORTS)")
    run_cmd("G11 cross-artifact consistency", "Consistency", [PY, "gen/check_consistency.py", "."])
    port = 4010 + int(RUN_ID[:4], 16) % 500
    srv = subprocess.Popen([PY, "tools/mock_server.py", "openapi/openapi.yaml", str(port)], cwd=ROOT, env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(2)
        run_cmd("G12 mock server + representative requests", "Specification", [PY, "tools/mock_smoke.py", "openapi/openapi.yaml", f"http://127.0.0.1:{port}/api/v1", os.path.join("gen", "mock_smoke_result.json")], expect=r"10/10 passed")
    finally:
        srv.terminate()
    run_cmd("G14 graduation scalability measurement (PA-12)", "Reference code", [PY, "eval/graduation_scalability.py", "", os.path.join("eval", "graduation_scalability_results_current.json")], expect="all correct: True")
    counts = {k: sum(1 for r in results if r["result"] == k) for k in ("PASS", "FAIL", "ERROR", "NOT RUN")}
    overall = "PASS" if counts["FAIL"] == counts["ERROR"] == counts["NOT RUN"] == 0 else ("INCOMPLETE" if counts["FAIL"] == counts["ERROR"] == 0 else "FAIL")
    json.dump({"run_id": RUN_ID, "overall": overall, "counts": counts, "items": results}, open(os.path.join(ROOT, "gen", "gate_result.json"), "w"), indent=1)
    print(f"\nOVERALL: {overall}  {counts}")
    sys.exit(0 if overall == "PASS" else 1)

if __name__ == "__main__":
    main()
