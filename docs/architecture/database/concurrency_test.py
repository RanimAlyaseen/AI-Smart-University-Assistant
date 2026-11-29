"""Concurrency tests for schema.sql V0.2 (PA-02, PA-05). Synthetic data only.
Runs real concurrent transactions on two connections against an empty database that has schema.sql loaded.
Usage: python concurrency_test.py "host=localhost port=5432 user=postgres dbname=sua"
Everything is rolled back / cleaned up at the end. Proves database behaviour only, not application code."""
import sys, threading, time, uuid, json
import psycopg
from psycopg import errors
DSN = sys.argv[1]
A, S1, S2, P1 = (str(uuid.uuid4()) for _ in range(4))
results = []
def rec(name, ok, detail=""): results.append({"test": name, "result": "PASS" if ok else "FAIL", "detail": detail}); print(("PASS" if ok else "FAIL"), name, detail)
def conn(): return psycopg.connect(DSN, autocommit=False)

def setup():
    with psycopg.connect(DSN, autocommit=True) as c:
        c.execute("INSERT INTO user_account (id,email,password_hash,role) VALUES (%s,%s,'x','student'),(%s,%s,'x','student')",
                  (S1, f"{S1[:8]}@example.test", S2, f"{S2[:8]}@example.test"))
        c.execute("INSERT INTO academic_period (id, academic_year, term, start_date, end_date) VALUES (%s,'2031-2032','fall','2031-09-20','2032-01-15')", (A,))
        c.execute("INSERT INTO study_plan (id, student_id, academic_period_id, title, start_date, end_date, parameters) VALUES (%s,%s,%s,'P1','2031-11-01','2031-11-07','{}')", (P1, S1, A))

def cleanup():
    with psycopg.connect(DSN, autocommit=True) as c:
        c.execute("DELETE FROM user_account WHERE id IN (%s,%s)", (S1, S2)); c.execute("DELETE FROM academic_period WHERE id=%s", (A,))

def t1_lost_update():
    """Two clients read row_version=1 and both send If-Match "1". Exactly one update may succeed."""
    c1, c2 = conn(), conn(); out = {}
    q = "UPDATE study_plan SET title=%s WHERE id=%s AND student_id=%s AND row_version=%s"
    c1.execute(q, ("from client 1", P1, S1, 1))                      # holds row lock, not committed
    def second(): out["n2"] = c2.execute(q, ("from client 2", P1, S1, 1)).rowcount; c2.commit()
    th = threading.Thread(target=second); th.start(); time.sleep(0.5)
    blocked = th.is_alive(); c1.commit(); th.join(5)
    v = psycopg.connect(DSN).execute("SELECT row_version, title FROM study_plan WHERE id=%s", (P1,)).fetchone()
    rec("CT-01 concurrent If-Match on same version: one wins, the other gets 0 rows (-> 412)",
        blocked and out["n2"] == 0 and v == (2, "from client 1"), f"second blocked={blocked}, second rowcount={out['n2']}, final={v}")
    c1.close(); c2.close()

def t2_overlapping_saves():
    """Two different draft plans of the same student with overlapping dates are saved concurrently."""
    with psycopg.connect(DSN, autocommit=True) as c:
        ids = [str(uuid.uuid4()), str(uuid.uuid4())]
        for i in ids:
            c.execute("INSERT INTO study_plan (id, student_id, academic_period_id, title, start_date, end_date, parameters) VALUES (%s,%s,%s,'X','2031-12-01','2031-12-07','{}')", (i, S1, A))
    c1, c2 = conn(), conn(); out = {}
    q = "UPDATE study_plan SET status='saved', saved_at=now() WHERE id=%s"
    c1.execute(q, (ids[0],))
    def second():
        try: c2.execute(q, (ids[1],)); c2.commit(); out["r"] = "committed"
        except errors.ExclusionViolation: c2.rollback(); out["r"] = "exclusion_violation"
    th = threading.Thread(target=second); th.start(); time.sleep(0.5); blocked = th.is_alive(); c1.commit(); th.join(5)
    n = psycopg.connect(DSN).execute("SELECT count(*) FROM study_plan WHERE student_id=%s AND status='saved' AND start_date='2031-12-01'", (S1,)).fetchone()[0]
    rec("CT-02 concurrent saves of overlapping plans: exactly one saved", out["r"] == "exclusion_violation" and n == 1, f"second={out['r']}, waited={blocked}, saved={n}")
    c1.close(); c2.close()

def t3_overlapping_sessions():
    c1, c2 = conn(), conn(); out = {}
    q = "INSERT INTO study_session (student_id, study_plan_id, session_date, start_time, end_time, activity, origin) VALUES (%s,%s,'2031-11-02',%s,%s,'S','manual')"
    c1.execute(q, (S1, P1, "18:00", "19:00"))
    def second():
        try: c2.execute(q, (S1, P1, "18:30", "19:30")); c2.commit(); out["r"] = "committed"
        except errors.ExclusionViolation: c2.rollback(); out["r"] = "exclusion_violation"
    th = threading.Thread(target=second); th.start(); time.sleep(0.5); c1.commit(); th.join(5)
    rec("CT-03 concurrent overlapping session inserts in one plan: one rejected", out["r"] == "exclusion_violation", out["r"])
    c1.close(); c2.close()

def t4_advisory_lock():
    """Per-student serialisation used by M3/M4/M10 services: pg_advisory_xact_lock(student key)."""
    LOCK = "SELECT pg_advisory_xact_lock(hashtextextended('student:' || %s, 0))"
    c1, c2, c3 = conn(), conn(), conn(); out = {}
    c1.execute(LOCK, (S1,))
    def same():
        t = time.time(); c2.execute(LOCK, (S1,)); out["same_wait"] = time.time() - t; c2.commit()
    def other():
        t = time.time(); c3.execute(LOCK, (S2,)); out["other_wait"] = time.time() - t; c3.commit()
    a, b = threading.Thread(target=same), threading.Thread(target=other); a.start(); b.start(); time.sleep(0.6); c1.commit(); a.join(5); b.join(5)
    rec("CT-04 per-student write lock: same student waits, other student does not",
        out["same_wait"] >= 0.5 and out["other_wait"] < 0.2, f"same waited {out['same_wait']:.2f}s, other waited {out['other_wait']:.3f}s; lock released at commit")
    c1.close(); c2.close(); c3.close()

def t5_publish_race():
    with psycopg.connect(DSN, autocommit=True) as c:
        ids = [str(uuid.uuid4()), str(uuid.uuid4())]; key = "RACE-" + ids[0][:6]
        for n, i in enumerate(ids):
            c.execute("INSERT INTO reference_version (id, kind, reference_key, version_label, status, verified_at, verified_by_name, source_citation, is_synthetic) VALUES (%s,'regulation',%s,%s,'verified',now(),'test','test',true)", (i, key, f"v{n}"))
    c1, c2 = conn(), conn(); out = {}
    q = "UPDATE reference_version SET status='published', published_at=now() WHERE id=%s"
    c1.execute(q, (ids[0],))
    def second():
        try: c2.execute(q, (ids[1],)); c2.commit(); out["r"] = "committed"
        except errors.UniqueViolation: c2.rollback(); out["r"] = "unique_violation"
    th = threading.Thread(target=second); th.start(); time.sleep(0.5); c1.commit(); th.join(5)
    rec("CT-05 concurrent publication of two versions of one key: one published", out["r"] == "unique_violation", out["r"])
    with psycopg.connect(DSN, autocommit=True) as c: c.execute("DELETE FROM reference_version WHERE reference_key=%s AND status <> 'published'", (key,)); c.execute("UPDATE reference_version SET status='archived', archived_at=now() WHERE reference_key=%s", (key,)); c.execute("DELETE FROM reference_version WHERE reference_key=%s", (key,))
    c1.close(); c2.close()

setup()
try:
    for t in (t1_lost_update, t2_overlapping_saves, t3_overlapping_sessions, t4_advisory_lock, t5_publish_race): t()
finally:
    cleanup()
print(json.dumps({"passed": sum(r["result"] == "PASS" for r in results), "total": len(results)}))
json.dump(results, open(sys.argv[2] if len(sys.argv) > 2 else "concurrency_results.json", "w"), indent=1)
sys.exit(0 if all(r["result"] == "PASS" for r in results) else 1)
