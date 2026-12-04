"""Single source for module dependencies: generates diagrams and validates that the dependency graph is acyclic."""
import sys, json
OUTDIR = sys.argv[1]

MODULES = {
 "M1":  ("Identity and Access", "identity"),
 "M2":  ("Student Profile", "profile"),
 "M3":  ("Academic Records", "records"),
 "M4":  ("Timetable", "timetable"),
 "M5":  ("Academic Reference", "reference"),
 "M6":  ("Academic Calculation", "calculation"),
 "M7":  ("Knowledge Retrieval", "retrieval"),
 "M8":  ("AI Gateway", "ai_gateway"),
 "M9":  ("Assistant", "assistant"),
 "M10": ("Study Planner", "planner"),
 "M11": ("Dashboard", "dashboard"),
 "M12": ("Security Events", "audit"),
}
# Allowed runtime dependencies (caller -> callee public interface). M1 'current principal' is a request
# dependency used by every router; it is drawn once (dashed) to keep the graph readable.
DEPS = {
 "M1":  ["M12"],
 "M2":  ["M5"],
 "M3":  ["M2", "M5"],   # V0.2.3 (ADR-022): M3 reads the pinned curriculum via M2.public only
 "M4":  ["M3", "M5"],
 "M5":  ["M12"],
 "M6":  ["M2", "M3", "M5"],
 "M7":  ["M5"],
 "M8":  [],
 "M9":  ["M7", "M8"],
 "M10": ["M3", "M4", "M5"],
 "M11": ["M3", "M4", "M6", "M10"],
 "M12": [],
}
# PA-13: application workflows (orchestration boundary). A workflow may call the public interfaces listed; no module
# may import a workflow. W1 owns the timetable slot write use cases: M4 writes the slot, then M10 reports the
# saved plans that now conflict (affected_saved_plan_ids) - so M4 never calls M10 and no cycle is created.
WORKFLOWS = {"W1": ("Timetable change workflow", "workflows.timetable_change", ["M4", "M10"])}

def find_cycle():
    state, stack = {}, []
    def visit(n):
        state[n] = 1; stack.append(n)
        for m in DEPS[n]:
            if state.get(m) == 1: return stack[stack.index(m):] + [m]
            if state.get(m) is None:
                c = visit(m)
                if c: return c
        state[n] = 2; stack.pop(); return None
    for n in DEPS:
        if state.get(n) is None:
            c = visit(n)
            if c: return c
    return None

def topo():
    order, done = [], set()
    def v(n):
        if n in done: return
        for m in DEPS[n]: v(m)
        done.add(n); order.append(n)
    for n in sorted(DEPS, key=lambda x: int(x[1:])): v(n)
    return order

def find_cycle_all():
    g = {**DEPS, **{w: d for w, (_, _, d) in WORKFLOWS.items()}}
    state = {}
    def visit(n, stack):
        state[n] = 1; stack.append(n)
        for m in g[n]:
            if state.get(m) == 1: return stack[stack.index(m):] + [m]
            if state.get(m) is None:
                c = visit(m, stack)
                if c: return c
        state[n] = 2; stack.pop(); return None
    for n in g:
        if state.get(n) is None:
            c = visit(n, [])
            if c: return c
    return None

assert find_cycle_all() is None
assert "M10" not in DEPS["M4"]
assert "M3" not in DEPS["M2"]   # ADR-022: M3 -> M2 is one-way
cyc = find_cycle()
assert cyc is None, f"cycle {cyc}"
assert all(m in MODULES for d in DEPS.values() for m in d)
only_m9_calls_m8 = [k for k, v in DEPS.items() if "M8" in v] == ["M9"]
assert only_m9_calls_m8
report = {"version": "V0.2.3", "acyclic": True, "workflows": {w: d for w, (_, _, d) in WORKFLOWS.items()},
          "workflow_edges": sum(len(d) for _, _, d in WORKFLOWS.values()), "M4_calls_M10": False, "build_order": topo(), "callers_of_M8": ["M9"], "M11_calls_M10": "M10" in DEPS["M11"],
          "edges": sum(len(v) for v in DEPS.values())}
json.dump(report, open(f"{OUTDIR}/../gen/dependency_check.json", "w"), indent=1)
print(report)

FONT = 'fontname="Helvetica"'
# ---------------- module dependency graph ----------------
L = ['digraph Deps {', f'graph [rankdir=TB, {FONT}, fontsize=18, labelloc=t, nodesep=0.5, ranksep=0.7, label="Module dependency graph V0.2.3 (arrow = may call public interface of; validated acyclic; W1 = orchestration, PA-13)"];',
     f'node [shape=box, style="rounded,filled", fillcolor="#F0F5FA", color="#38556C", {FONT}, fontsize=12];', f'edge [color="#506579", {FONT}];']
for k, (n, p) in MODULES.items():
    fill = {"M6": "#E5F2E7", "M10": "#E5F2E7", "M8": "#FDEBEA", "M9": "#FDEBEA", "M7": "#FDEBEA"}.get(k, "#F0F5FA")
    L.append(f'{k} [label="{k}\\n{n}\\n(app.modules.{p})", fillcolor="{fill}"];')
for k, v in DEPS.items():
    for m in v: L.append(f"{k} -> {m};")
for w, (n, p, d) in WORKFLOWS.items():
    L.append(f'{w} [label="{w}\\n{n}\\n(app.{p})", shape=box, style="rounded,filled,bold", fillcolor="#FFF4E0"];')
    for m in d: L.append(f"{w} -> {m} [style=bold, color=\"#B07A1F\"];")
L.append('ROUTERS [shape=note, fillcolor="#FFFFFF", label="All API routers\\nuse M1 current_principal()\\nand require_role()"];')
L.append('ROUTERS -> M1 [style=dashed];')
L.append('legend [shape=plain, label=<<table border="0" cellborder="1" cellspacing="0" cellpadding="4"><tr><td bgcolor="#E5F2E7">pure deterministic domain logic</td></tr><tr><td bgcolor="#FDEBEA">AI / retrieval boundary (only M9 calls M8)</td></tr><tr><td bgcolor="#FFF4E0">application workflow (no module may import it)</td></tr></table>>];')
L.append("}")
open(f"{OUTDIR}/src/module-dependencies.dot", "w").write("\n".join(L))

# ---------------- system context ----------------
C = f'''digraph Context {{
graph [rankdir=TB, {FONT}, fontsize=18, labelloc=t, nodesep=0.8, ranksep=0.9, label="System context V0.2 (C4 level 1 style)"];
node [{FONT}, fontsize=12, shape=box, style="rounded,filled", fillcolor="#F0F5FA", color="#38556C"];
edge [{FONT}, fontsize=10, color="#506579"];
student [label="Student\\n(synthetic demo accounts)", shape=box, fillcolor="#FFFFFF"];
admin [label="Administrator\\n(reference data maintainer)", fillcolor="#FFFFFF"];
sys [label="AI Smart University Assistant\\n\\nAdvisory web application:\\nrecords, timetable, GPA, graduation,\\nregulation assistant, study planner", fillcolor="#2F4A66", fontcolor="white", width=3.2];
llm [label="Local LLM runtime: Ollama\\nQwen3 4B (initial) / 8B (evaluated)\\non the demo machine, no paid API (ADR-007)", fillcolor="#FDEBEA"];
src [label="Official ISU sources\\n(regulations, curricula, calendar)\\nmanually transcribed, no API", fillcolor="#FFF4E0", style="rounded,filled,dashed"];
ois [label="OIS / official records\\nOUT OF SCOPE\\n(no integration, BR-14)", fillcolor="#EFEFEF", style="rounded,filled,dashed", fontcolor="#777777"];
student -> sys [label="HTTPS: manage own records,\\nask questions, plan study"];
admin -> sys [label="HTTPS: draft, edit, verify,\\npublish, archive references"];
sys -> llm [label="HTTP on the private host/Docker network:\\nquestion + approved public excerpts only"];
llm -> sys [label="structured candidate answer\\nwith section citations"];
src -> admin [label="read and transcribe\\n(evidence FF-xx)", style=dashed];
sys -> ois [style=invis];
}}'''
open(f"{OUTDIR}/src/system-context.dot", "w").write(C)

# ---------------- overall architecture / layers ----------------
A = f'''digraph Arch {{
graph [rankdir=TB, {FONT}, fontsize=18, labelloc=t, compound=true, nodesep=0.25, ranksep=0.45, label="Overall architecture V0.2: modular monolith, logical layers and runtime containers"];
node [{FONT}, fontsize=11, shape=box, style="rounded,filled", fillcolor="#F0F5FA", color="#38556C"];
edge [{FONT}, fontsize=10, color="#506579"];
browser [label="Browser (desktop / mobile)", fillcolor="#FFFFFF"];
proxy [label="Caddy reverse proxy (only published port, HTTPS)\\nserves SPA files and /api/v1", fillcolor="#FFFFFF"];
subgraph cluster_fe {{ label="Container 1: Frontend SPA (React + TypeScript + Vite + Tailwind CSS), static files served by Caddy"; style="rounded,filled"; fillcolor="#F7F7FB"; color="#8899AA";
  fe_pages [label="Pages / routes\\n(login, dashboard, records, timetable, GPA,\\ngraduation, assistant, planner, profile, admin)"];
  fe_api [label="Typed API client\\n(generated from openapi.yaml)"];
  fe_pages -> fe_api; }}
subgraph cluster_be {{ label="Container 2: Backend API (Python 3.12, FastAPI, synchronous SQLAlchemy 2.0) - one deployable"; style="rounded,filled"; fillcolor="#F4F9F4"; color="#8899AA";
  l1 [label="L1 API layer: routers, request/response schemas (Pydantic), auth dependencies, CSRF, error mapping", fillcolor="#E8EEF7", width=9];
  l2 [label="L2 Application services (one per module M1-M12): use cases, transactions, ownership and role checks, orchestration", fillcolor="#FFF4E0", width=9];
  l3 [label="L3 Domain: pure deterministic engines and policies (GPA, graduation, conflict detection, planner) - no I/O, no AI", fillcolor="#E5F2E7", width=9];
  l4a [label="L4 Persistence: SQLAlchemy models, ownership-scoped repositories, FTS queries", fillcolor="#E6F3F5"];
  l4b [label="L4 AI integration: M8 LLMProvider port; ollama adapter (default), openai_compatible (contingency), fake, disabled; JSON schema output; timeout", fillcolor="#FDEBEA"];
  l1 -> l2; l2 -> l3; l2 -> l4a; l2 -> l4b [label="only via M9"]; }}
db [label="Container 3: PostgreSQL 16\\n22 tables, FTS (GIN), constraints", shape=cylinder, fillcolor="#E6F3F5"];
llm [label="Ollama (local, not published)\\nqwen3:4b | qwen3:8b", fillcolor="#FDEBEA"];
browser -> proxy [label="HTTPS"]; proxy -> fe_pages [label="static files"];
fe_api -> l1 [label="REST/JSON /api/v1\\nsession cookie + X-CSRF-Token\\n(same origin via reverse proxy)"];
l4a -> db [label="SQL (psycopg 3)"];
l4b -> llm [label="HTTP /api/chat, format = JSON schema,\\n30 s timeout, private network only"];
}}'''
open(f"{OUTDIR}/src/architecture-overview.dot", "w").write(A)

# ---------------- deployment (demo machine) ----------------
DP = f'''digraph Deploy {{
graph [rankdir=LR, {FONT}, fontsize=18, labelloc=t, compound=true, nodesep=0.4, ranksep=0.8, label="Deployment V0.2: demo machine (RTX 5070 8 GB VRAM, 16 GB RAM), Docker Compose, local LLM, zero API cost (ADR-007, ADR-017)"];
node [{FONT}, fontsize=11, shape=box, style="rounded,filled", fillcolor="#F0F5FA", color="#38556C"];
edge [{FONT}, fontsize=10, color="#506579"];
browser [label="Browser\\n(same machine or LAN)", fillcolor="#FFFFFF"];
subgraph cluster_host {{ label="Demo machine (host OS)"; style="rounded,filled"; fillcolor="#FAFAFA"; color="#8899AA";
  subgraph cluster_compose {{ label="Docker Compose project 'sua' (network sua_internal)"; style="rounded,filled"; fillcolor="#F4F9F4"; color="#8899AA";
    caddy [label="caddy\\nports: 443 (and 80 redirect)\\nONLY published service"];
    api [label="api (FastAPI, uvicorn)\\nno published port"];
    db [label="db (PostgreSQL 16)\\nno published port\\nvolume pgdata", shape=cylinder, fillcolor="#E6F3F5"];
    ollama_c [label="Option B: ollama service\\n(NVIDIA Container Toolkit, GPU)\\nno published port, volume ollama_models", fillcolor="#FDEBEA", style="rounded,filled,dashed"];
  }}
  ollama_h [label="Option A (default): Ollama on the host\\nOLLAMA_HOST=127.0.0.1:11434 (Windows/macOS)\\nmodels: qwen3:4b, qwen3:8b", fillcolor="#FDEBEA"];
  gpu [label="NVIDIA RTX 5070\\n8 GB VRAM", shape=component, fillcolor="#FFFFFF"];
}}
browser -> caddy [label="HTTPS"];
caddy -> api [label="/api/v1"];
api -> db [label="SQL"];
api -> ollama_h [label="A: http://host.docker.internal:11434\\n(extra_hosts: host-gateway)"];
api -> ollama_c [label="B: http://ollama:11434", style=dashed];
ollama_h -> gpu; ollama_c -> gpu [style=dashed];
note [shape=note, fillcolor="#FFFFFF", label="Never publish 11434. Do not set OLLAMA_HOST=0.0.0.0 on a machine\\nconnected to a shared network; on Linux use Option B or bind to the\\nDocker bridge address with a host firewall rule."];
}}'''
open(f"{OUTDIR}/src/deployment.dot", "w").write(DP)

# ---------------- import-linter contracts (generated from DEPS so code rules cannot drift from the graph) ----------------
INTERNAL = ["api", "service", "repository", "models", "schemas", "domain"]
pk = {k: p for k, (n, p) in MODULES.items()}
I = ["[importlinter]", "root_package = app", "include_external_packages = True",
     "# GENERATED by gen/gen_arch.py from DEPS (V0.2.3, ADR-022, %d edges) and WORKFLOWS (V0.2.1, PA-13). Do not edit by hand." % sum(len(v) for v in DEPS.values()), ""]
for k in MODULES:
    allowed = set(DEPS[k]) | {"M1"}          # every router may use M1 current_principal()/require_role()
    forb = []
    for o in MODULES:
        if o == k: continue
        if o in allowed:
            forb += [f"app.modules.{pk[o]}.{i}" for i in INTERNAL]   # allowed modules: public interface only
        else:
            forb.append(f"app.modules.{pk[o]}")                    # not allowed at all
    forb.append("app.workflows")                                   # PA-13: modules never import workflows
    I += [f"[importlinter:contract:{k.lower()}-boundary]", f"name = {k} {MODULES[k][0]} may use only " +
          (", ".join(f"{d}.public" for d in sorted(allowed, key=lambda x: int(x[1:])) if d != k) or "nothing"),
          "type = forbidden", "allow_indirect_imports = True", f"source_modules = app.modules.{pk[k]}", "forbidden_modules ="] + [f"    {f}" for f in forb] + [""]
for w, (n, p, d) in WORKFLOWS.items():
    forb = []
    for o in MODULES:
        if o in set(d) | {"M1"}: forb += [f"app.modules.{pk[o]}.{i}" for i in INTERNAL]
        else: forb.append(f"app.modules.{pk[o]}")
    I += [f"[importlinter:contract:{w.lower()}-boundary]", f"name = {w} {n} may use only " + ", ".join(f"{x}.public" for x in ["M1"] + d),
          "type = forbidden", "allow_indirect_imports = True", f"source_modules = app.{p}", "forbidden_modules ="] + [f"    {f}" for f in forb] + [""]
I += ["[importlinter:contract:domain-purity]", "name = L3 domain packages are pure (no persistence, HTTP or AI)", "type = forbidden",
      "source_modules ="] + [f"    app.modules.{pk[k]}.domain" for k in ("M4", "M6", "M10")] + \
     ["forbidden_modules =", "    sqlalchemy", "    fastapi", "    httpx", "    app.core.db"] + [f"    app.modules.{pk[k]}" for k in ("M8",)] + [""]
I += ["[importlinter:contract:module-layers]", "name = Inside each module: api -> service -> repository/domain", "type = layers",
      "containers ="] + [f"    app.modules.{pk[k]}" for k in MODULES] + ["layers =", "    api", "    service", "    repository | domain", "exhaustive = false", ""]
import os
os.makedirs(f"{OUTDIR}/../contracts", exist_ok=True)
open(f"{OUTDIR}/../contracts/importlinter.ini", "w").write("\n".join(I))
