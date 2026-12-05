"""Real-model RAG evaluation (Blueprint 7.6.3 MEAS-03/04, checklist section 5).

Runs every question of an evaluation set through the real pipeline (PostgreSQL full-text
retrieval -> Ollama -> M9 checks) and writes one JSON result file. Nothing here grades
semantic correctness: every answered item is listed for human review, and the known numeric
limitation (the checks cannot tell which noun a number belongs to) is measured with the
`multi_number` and `single_number` items: each expected number must appear in the answer.

Usage (from backend/, Ollama running, a disposable PostgreSQL 16):
    TEST_POSTGRES_URL=postgresql+psycopg://postgres@127.0.0.1:55432/postgres \
    python tests/eval/run_rag_eval.py [--set tests/eval/rag_eval_set.synthetic.json]
        [--model qwen3:4b] [--runs 3]

The evaluation set holds `sections` (key, article_no, heading, body) and `questions` (id,
question, category, expected_section or null, expected_numbers or null). Results are marked
provisional unless the set has "verified": true.
"""

from __future__ import annotations

import argparse
import datetime
import json
import logging
import os
import statistics
import subprocess
import sys
import time
import urllib.request
import uuid
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # backend/
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # backend/tests

from test_retrieval import _DDL, _Source, _version  # noqa: E402

from app.modules.ai_gateway.public import LLMSettings  # noqa: E402
from app.modules.ai_gateway.public import configure as configure_llm  # noqa: E402
from app.modules.ai_gateway.service import build_provider  # noqa: E402
from app.modules.assistant.domain import numbers_in_order  # noqa: E402
from app.modules.assistant.service import answer_question  # noqa: E402
from app.modules.retrieval.public import RetrievalSettings  # noqa: E402
from app.modules.retrieval.public import configure as configure_retrieval  # noqa: E402

HERE = Path(__file__).resolve().parent


class _Attempts(logging.Handler):
    """Reads `attempts` from M8's own log record (no prompt or output is in it)."""

    def __init__(self) -> None:
        super().__init__()
        self.last: int | None = None

    def emit(self, record: logging.LogRecord) -> None:
        if record.msg.startswith("llm_generation"):
            self.last = int(record.args[-2])  # (..., attempts, latency_ms)


def _git_commit() -> str:
    run = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    return run.stdout.strip()


def _model_digest(base_url: str, model: str) -> str | None:
    with urllib.request.urlopen(f"{base_url}/api/tags", timeout=5) as resp:
        tags = json.load(resp)["models"]
    return next((m["digest"] for m in tags if m["name"] == model), None)


def _load(engine, eval_set: dict, version) -> None:
    with engine.begin() as conn:
        conn.execute(text(_DDL))
        for order, s in enumerate(eval_set["sections"]):
            conn.execute(
                text(
                    "INSERT INTO regulation_section (reference_version_id, section_key,"
                    " article_no, heading, body, display_order)"
                    " VALUES (CAST(:v AS uuid), :k, :a, :h, :b, :o)"
                ),
                {
                    "v": version.reference_version_id,
                    "k": s["key"],
                    "a": s.get("article_no"),
                    "h": s.get("heading"),
                    "b": s["body"],
                    "o": order,
                },
            )


def _row(item: dict, answer, latency_s: float, attempts: int | None) -> dict:
    claims_numbers = [n for c in answer.claims for n in numbers_in_order(c.text)]
    expected = item.get("expected_numbers")
    cited = [c.section_key for c in answer.citations]
    return {
        "id": item["id"],
        "category": item["category"],
        "status": answer.answer_status,
        "mode": answer.generation_mode,
        "degradation_reason": answer.degradation_reason,
        "expected_section": item.get("expected_section"),
        "expected_section_cited": item.get("expected_section") in cited,
        "cited": cited,
        "failed_checks": [k for k, v in answer.checks.model_dump().items() if v == "failed"],
        "answer_text": answer.answer_text,
        "claim_numbers": claims_numbers,
        "expected_numbers": expected,
        "expected_numbers_present": (
            None
            if expected is None or answer.answer_status != "answered"
            else set(expected) <= set(claims_numbers)
        ),
        "needs_human_review": answer.answer_status in ("answered", "conflicting_evidence"),
        "attempts": attempts,
        "latency_s": round(latency_s, 2),
    }


def _summary(rows: list[dict]) -> dict:
    by: dict[str, dict] = {}
    for r in rows:
        b = by.setdefault(r["category"], {"n": 0, "answered": 0, "answered_expected_section": 0})
        b["n"] += 1
        b["answered"] += r["status"] == "answered"
        b["answered_expected_section"] += r["status"] == "answered" and r["expected_section_cited"]
    numeric = [r for r in rows if r["expected_numbers_present"] is not None]
    generated = [r for r in rows if r["attempts"] is not None]
    latencies = sorted(r["latency_s"] for r in rows if r["mode"] != "none")
    statuses: dict[str, set] = {}
    for r in rows:
        statuses.setdefault(r["id"], set()).add(r["status"])
    return {
        "by_category": by,
        "unanswerable_answered": sum(
            r["status"] == "answered" for r in rows if r["category"] == "unanswerable"
        ),
        "numeric_items_answered": len(numeric),
        "numeric_items_expected_numbers_present": sum(
            r["expected_numbers_present"] for r in numeric
        ),
        "numeric_items_withheld_by_checks": sum(
            r["status"] == "insufficient_evidence" and "numeric_consistency" in r["failed_checks"]
            for r in rows
            if r["expected_numbers"]
        ),
        "first_try_valid_rate": (
            round(sum(r["attempts"] == 1 for r in generated) / len(generated), 3)
            if generated
            else None
        ),
        "degraded": sum(r["status"] == "degraded_cited_passages" for r in rows),
        "latency_p50_s": statistics.median(latencies) if latencies else None,
        "latency_p95_s": latencies[min(len(latencies) - 1, int(0.95 * len(latencies)))]
        if latencies
        else None,
        "deterministic_across_runs": all(len(s) == 1 for s in statuses.values()),
        "answered_items_for_human_review": sum(r["needs_human_review"] for r in rows),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--set", default=str(HERE / "rag_eval_set.synthetic.json"))
    parser.add_argument("--model", default=os.environ.get("LLM_MODEL", "qwen3:4b"))
    parser.add_argument("--runs", type=int, default=3)
    args = parser.parse_args()
    pg_url = os.environ.get("TEST_POSTGRES_URL")
    if not pg_url:
        parser.error("TEST_POSTGRES_URL is required (a disposable PostgreSQL 16)")
    eval_set = json.loads(Path(args.set).read_text("utf-8"))
    settings = LLMSettings(model=args.model)
    digest = _model_digest(settings.base_url, args.model)
    if digest is None:
        parser.error(f"model {args.model} is not installed in Ollama at {settings.base_url}")

    attempts = _Attempts()
    logging.getLogger("app.ai_gateway").addHandler(attempts)
    logging.getLogger("app.ai_gateway").setLevel(logging.INFO)
    schema = f"rag_eval_{uuid.uuid4().hex[:8]}"
    admin = create_engine(pg_url)
    with admin.begin() as conn:
        conn.execute(text(f"CREATE SCHEMA {schema}"))
    engine = create_engine(pg_url, connect_args={"options": f"-c search_path={schema}"})
    version = _version(language=eval_set.get("language", "en"))
    rows: list[dict] = []
    try:
        _load(engine, eval_set, version)
        configure_retrieval(_Source([version]), RetrievalSettings())
        configure_llm(build_provider(settings), settings)
        with Session(engine) as db:
            answer_question(db, eval_set["questions"][0]["question"])  # warm-up, not scored
            for run in range(1, args.runs + 1):
                for item in eval_set["questions"]:
                    attempts.last = None
                    started = time.monotonic()
                    answer = answer_question(db, item["question"])
                    row = _row(item, answer, time.monotonic() - started, attempts.last)
                    rows.append({"run": run, **row})
    finally:
        configure_llm(None)
        configure_retrieval()
        engine.dispose()
        with admin.begin() as conn:
            conn.execute(text(f"DROP SCHEMA {schema} CASCADE"))
        admin.dispose()

    label = eval_set.get("label", Path(args.set).stem)
    result = {
        "run_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "commit": _git_commit(),
        "model": args.model,
        "model_digest": digest,
        "eval_set": label,
        "verified_eval_set": bool(eval_set.get("verified")),
        "provisional": not eval_set.get("verified"),
        "known_limitation": (
            "Checks confirm numbers occur in the cited text, with counts and order, but not "
            "which noun a number belongs to. Answered items need human review."
        ),
        "summary": _summary(rows),
        "rows": rows,
    }
    out = (
        HERE
        / "results"
        / (f"rag_eval_{datetime.date.today()}_{args.model.replace(':', '-')}_{label}.json")
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1, ensure_ascii=False), "utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "rows"}, indent=1))
    print(f"written: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
