"""Generate the ERD (Graphviz) directly from the PostgreSQL catalog so it cannot drift from schema.sql."""
import subprocess, json, sys, html
OUT = sys.argv[1]
PSQL = ["psql", "-h", "/var/tmp", "-p", "5433", "-U", "postgres", "-d", "sua", "-At", "-F", "\t", "-c"]

def q(sql):
    r = subprocess.run(PSQL + [sql], capture_output=True, text=True, check=True).stdout.strip()
    return [l.split("\t") for l in r.splitlines() if l]

cols = q("""select c.table_name, c.column_name, c.data_type, c.is_nullable, c.ordinal_position,
                   coalesce(c.udt_name,'') from information_schema.columns c
            where c.table_schema='public' order by c.table_name, c.ordinal_position""")
pks = {(t, c) for t, c in q("""select tc.table_name, kcu.column_name from information_schema.table_constraints tc
      join information_schema.key_column_usage kcu on tc.constraint_name=kcu.constraint_name and tc.table_schema=kcu.table_schema
      where tc.constraint_type='PRIMARY KEY' and tc.table_schema='public'""")}
fks = q("""select conrelid::regclass::text, confrelid::regclass::text,
            (select string_agg(attname, ',') from pg_attribute where attrelid=conrelid and attnum = any(conkey)),
            contype from pg_constraint where contype='f' and connamespace='public'::regnamespace""")
fkcols = set()
for t, rt, cs, _ in fks:
    for c in cs.split(","): fkcols.add((t, c))

MODULE = {
 "M1 Identity and Access": ["user_account", "auth_session"],
 "M2 Student Profile": ["student_profile"],
 "M3 Academic Records": ["course_record", "course_attempt", "completion_record"],
 "M4 Timetable": ["timetable_slot"],
 "M5 Academic Reference": ["academic_period", "reference_version", "grading_policy", "grade_definition", "curriculum",
                           "curriculum_course", "elective_group", "elective_group_course", "curriculum_requirement",
                           "course_equivalency", "regulation_document", "regulation_section"],
 "M10 Study Planner": ["study_plan", "study_session"],
 "M12 Security Events": ["security_event"],
}
COLOR = {"M1": "#E8EEF7", "M2": "#EAF4EA", "M3": "#FFF4E0", "M4": "#F3E9F7", "M5": "#E6F3F5", "M10": "#FDEBEA", "M12": "#EFEFEF"}
SHORT = {"timestamp with time zone": "timestamptz", "character varying": "varchar", "USER-DEFINED": None,
         "time without time zone": "time", "ARRAY": "array"}
bytable = {}
for t, c, dt, nul, _, udt in cols:
    d = SHORT.get(dt, dt)
    if d is None: d = udt
    bytable.setdefault(t, []).append((c, d, nul))

lines = ['digraph ERD {', 'graph [rankdir=LR, fontname="Helvetica", fontsize=20, labelloc=t, nodesep=0.35, ranksep=1.1, pad=0.3,',
         ' label="AI Smart University Assistant - Physical ERD V0.2 (generated from schema.sql; PK = key, FK = link, * = NOT NULL)"];',
         'node [shape=plain, fontname="Helvetica", fontsize=10]; edge [color="#5A6B7B", arrowhead=crow, arrowtail=tee, dir=both, penwidth=1.1];']
for mod, tables in MODULE.items():
    mid = mod.split()[0]
    lines.append(f'subgraph "cluster_{mid}" {{ label="{mod}"; fontsize=14; style="rounded,filled"; fillcolor="{COLOR[mid]}"; color="#8899AA";')
    for t in tables:
        rows = [f'<tr><td bgcolor="#2F4A66" colspan="3"><font color="white"><b>{t}</b></font></td></tr>']
        for c, d, nul in bytable[t]:
            key = "PK" if (t, c) in pks else ("FK" if (t, c) in fkcols else "")
            star = "*" if nul == "NO" else ""
            rows.append(f'<tr><td align="left">{key}</td><td align="left" port="{c}">{html.escape(c)}{star}</td>'
                        f'<td align="left"><font color="#555555">{html.escape(d)}</font></td></tr>')
        lines.append(f'"{t}" [label=<<table border="0" cellborder="1" cellspacing="0" cellpadding="3" bgcolor="white">{"".join(rows)}</table>>];')
    lines.append("}")
seen = set()
for t, rt, cs, _ in fks:
    if (t, rt, cs) in seen: continue
    seen.add((t, rt, cs))
    one = set(cs.split(",")) == {c for (tt, c) in pks if tt == t}
    lines.append(f'"{rt}" -> "{t}" [tooltip="{t}({cs}) -> {rt}"' + (', arrowhead=tee, label="1:1", fontsize=9' if one else '') + '];')
lines.append("}")
open(OUT, "w").write("\n".join(lines))
print("tables", len(bytable), "fks", len(seen))

# Overview variant: same clusters and edges, table names only
import re as _re
ov = "\n".join(lines).replace("Physical ERD V0.2 (generated from schema.sql; PK = key, FK = link, * = NOT NULL)",
                              "Physical ERD overview V0.2 (tables and foreign keys; crow foot = many, bar = one, 1:1 labelled)")
ov = _re.sub(r'"(\w+)" \[label=<<table.*?</table>>\];',
             lambda m: f'"{m.group(1)}" [label=<<table border="0" cellborder="1" cellspacing="0" cellpadding="4" bgcolor="white"><tr><td bgcolor="#2F4A66"><font color="white"><b>{m.group(1)}</b></font></td></tr></table>>];', ov)
open(OUT.replace("erd.dot", "erd-overview.dot"), "w").write(ov)
