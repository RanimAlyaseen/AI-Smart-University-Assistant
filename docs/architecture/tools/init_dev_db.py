"""Create the development database and apply database/schema.sql (PA-22). Cross-platform (Windows, macOS, Linux).

Usage:  python tools/init_dev_db.py [--db sua_dev] [--reset]
Environment:
  SUA_PG_ADMIN_DSN  libpq DSN of a role that may create databases, e.g. "host=localhost port=5432 user=postgres dbname=postgres"
                    (the password can come from PGPASSWORD or the DSN)
Behaviour:
  * creates the database if it does not exist;
  * refuses to apply the schema to a database that already has tables, unless --reset is given
    (--reset drops and recreates the database: development only, APP_ENV must be 'development');
  * prints the number of tables and foreign keys, and exits 1 on any error.
Run this BEFORE tools/seed_dev.py. The application will later use Alembic migrations instead (Ahmad)."""
import os, sys, argparse
import psycopg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def dsn_for(admin, db):
    return " ".join([kv for kv in admin.split() if not kv.startswith("dbname=")] + [f"dbname={db}"])

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--db", default="sua_dev"); ap.add_argument("--reset", action="store_true")
    a = ap.parse_args()
    admin = os.environ.get("SUA_PG_ADMIN_DSN")
    if not admin: sys.exit("set SUA_PG_ADMIN_DSN (see the docstring)")
    if not a.db.replace("_", "").isalnum(): sys.exit("database name must be letters, digits and _ only")
    with psycopg.connect(admin, autocommit=True) as c:
        exists = c.execute("SELECT 1 FROM pg_database WHERE datname = %s", (a.db,)).fetchone() is not None
        if exists and a.reset:
            if os.environ.get("APP_ENV") != "development": sys.exit("refusing --reset: APP_ENV must be 'development'")
            c.execute(f'DROP DATABASE "{a.db}" WITH (FORCE)'); exists = False
        if not exists:
            c.execute(f'CREATE DATABASE "{a.db}"'); print(f"created database {a.db}")
    with psycopg.connect(dsn_for(admin, a.db), autocommit=True) as c:
        n = c.execute("SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'").fetchone()[0]
        if n:
            sys.exit(f"database {a.db} already has {n} tables; use --reset (development only) to recreate it")
        sql = open(os.path.join(ROOT, "database", "schema.sql"), encoding="utf-8").read()
        sql = "\n".join(l for l in sql.splitlines() if not l.startswith("\\"))          # drop psql meta-commands
        res = c.pgconn.exec_(sql.encode("utf-8"))
        if res.status not in (psycopg.pq.ExecStatus.COMMAND_OK, psycopg.pq.ExecStatus.TUPLES_OK, psycopg.pq.ExecStatus.EMPTY_QUERY):
            sys.exit("schema.sql failed: " + res.error_message.decode("utf-8", "replace").strip())
        t = c.execute("SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public' AND table_type = 'BASE TABLE'").fetchone()[0]
        f = c.execute("SELECT count(*) FROM pg_constraint WHERE contype = 'f'").fetchone()[0]
    print(f"schema applied to {a.db}: {t} tables, {f} foreign keys")
    if (t, f) != (22, 33): sys.exit("unexpected table or foreign key count (expected 22, 33)")

if __name__ == "__main__":
    main()
