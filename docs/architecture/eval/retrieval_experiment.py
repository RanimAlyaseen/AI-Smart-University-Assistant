"""Retrieval mechanics experiment (PA-06): direct vs paraphrased questions with PostgreSQL full-text search.
Strategies: S1 websearch_to_tsquery (AND semantics, V0.1 design); S2 OR of question lexemes ranked by ts_rank_cd;
S3 = S2 + a small curated synonym expansion. Synthetic corpus only. Usage: python retrieval_experiment.py "<dsn>" set.json"""
import sys, json, psycopg
dsn, path = sys.argv[1], sys.argv[2]; d = json.load(open(path)); K, TAU = 6, 0.05
with psycopg.connect(dsn) as c:
    c.execute("CREATE TEMP TABLE sec (key text, heading text, body text, v tsvector)")
    for s in d["sections"]:
        c.execute("INSERT INTO sec VALUES (%s,%s,%s, setweight(to_tsvector('english',%s),'A') || setweight(to_tsvector('english',%s),'B'))", (s["key"], s["heading"], s["body"], s["heading"], s["body"]))
    def or_query(text):
        lex = [r[0] for r in c.execute("SELECT lexeme FROM unnest(to_tsvector('english', %s))", (text,)).fetchall()]
        return " | ".join(lex) if lex else None
    def expand(q):
        words = q.lower().replace("?", " ").replace(",", " ").split()
        return q + " " + " ".join(d["synonyms_candidate"].get(w, "") for w in words)
    def run(strategy, q):
        if strategy == "S1":
            rows = c.execute("SELECT key, ts_rank_cd(v, websearch_to_tsquery('english',%s)) r FROM sec WHERE v @@ websearch_to_tsquery('english',%s) ORDER BY r DESC, key LIMIT %s", (q, q, K)).fetchall()
        else:
            tq = or_query(expand(q) if strategy == "S3" else q)
            if not tq: return []
            rows = c.execute("SELECT key, ts_rank_cd(v, to_tsquery('english',%s)) r FROM sec WHERE v @@ to_tsquery('english',%s) ORDER BY r DESC, key LIMIT %s", (tq, tq, K)).fetchall()
        return [(k, float(r)) for k, r in rows if r >= TAU]
    res = {}
    for st in ("S1", "S2", "S3"):
        agg = {}
        for item in d["questions"]:
            got = run(st, item["q"]); t = item["type"]; a = agg.setdefault(t, {"n": 0, "top1": 0, "recall_at_6": 0, "returned_any": 0})
            a["n"] += 1; a["returned_any"] += bool(got)
            if item["expected"]:
                keys = [k for k, _ in got]; a["top1"] += bool(keys and keys[0] == item["expected"]); a["recall_at_6"] += item["expected"] in keys
        res[st] = agg
    print(json.dumps(res, indent=1))
    json.dump(res, open(path.replace(".json", "_results.json"), "w"), indent=1)
