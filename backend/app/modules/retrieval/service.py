"""M7 Knowledge Retrieval service (Blueprint V0.2 7.1 steps 2-3)."""

from __future__ import annotations

import importlib
import logging
import os
import threading
from collections.abc import Iterable, Mapping, Sequence
from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.modules.retrieval.domain import expand_with_synonyms, load_synonyms
from app.modules.retrieval.repository import search_sections
from app.modules.retrieval.schemas import (
    SEARCH_CONFIG,
    Language,
    RegulationSource,
    RegulationVersionRef,
    RetrievalSettings,
    RetrievalUnavailable,
    RetrievedSection,
)

logger = logging.getLogger("app.retrieval")


class M5PublicRegulationSource:
    """Calls M5's `reference.public.list_applicable_regulation_versions` once it exists.

    PR #3 does not provide it yet; until then retrieval reports RetrievalUnavailable and
    tests inject a stand-in (checklist section 0: build M7 against a stub of the M5 interface).
    """

    def list_applicable_regulation_versions(
        self, db: Any, as_of: date, language: Language
    ) -> Sequence[RegulationVersionRef]:
        reference_public = importlib.import_module("app.modules.reference.public")
        fn = getattr(reference_public, "list_applicable_regulation_versions", None)
        if fn is None:
            raise RetrievalUnavailable("M5 regulation interface not available")
        return [_to_ref(v) for v in fn(db, as_of=as_of, language=language)]


def _to_ref(v: Any) -> RegulationVersionRef:
    if isinstance(v, RegulationVersionRef):
        return v
    get = v.get if isinstance(v, dict) else lambda k, d=None: getattr(v, k, d)
    status = get("status")
    status = getattr(status, "value", status)  # accept an Enum as well as a string
    return RegulationVersionRef(
        reference_version_id=str(get("reference_version_id") or get("id")),
        reference_key=get("reference_key"),
        version_label=get("version_label"),
        document_title=get("document_title") or get("title"),
        language=get("language"),
        is_synthetic=bool(get("is_synthetic", False)),
        status=str(status).strip().lower() if status is not None else "",
        source_url=get("source_url") or get("document_url"),
    )


_lock = threading.Lock()
_source: RegulationSource = M5PublicRegulationSource()
_settings: RetrievalSettings | None = None


def configure(
    source: RegulationSource | None = None, settings: RetrievalSettings | None = None
) -> None:
    """Install the M5 source and settings (app startup, tests). None restores defaults."""
    global _source, _settings
    with _lock:
        _source = source or M5PublicRegulationSource()
        _settings = settings


def settings_from_env(env: Mapping[str, str] | None = None) -> RetrievalSettings:
    """RETRIEVAL_TOP_K, RETRIEVAL_MIN_RANK, RETRIEVAL_SYNONYMS_FILE (Blueprint 7.5)."""
    env = os.environ if env is None else env
    path = env.get("RETRIEVAL_SYNONYMS_FILE", "").strip()
    return RetrievalSettings(
        top_k=int(env.get("RETRIEVAL_TOP_K", RetrievalSettings.top_k)),
        min_rank=float(env.get("RETRIEVAL_MIN_RANK", RetrievalSettings.min_rank)),
        synonyms=load_synonyms(path) if path else None,
    )


def get_settings() -> RetrievalSettings:
    global _settings
    with _lock:
        if _settings is None:
            _settings = settings_from_env()
        return _settings


def _applicable_versions(
    refs: Iterable[RegulationVersionRef], language: Language
) -> dict[str, RegulationVersionRef]:
    """Only published versions in the requested language reach SQL (draft, archived or a
    missing status are dropped, whatever M5 returns)."""
    kept: dict[str, RegulationVersionRef] = {}
    for v in refs:
        if v.language == language and v.status == "published":
            kept[v.reference_version_id] = v
        else:
            logger.warning(
                "retrieval version_skipped status=%s language=%s",
                (v.status or "missing")[:20],
                v.language,
            )
    return kept


def retrieve(
    db: Session,
    question: str,
    *,
    language: Language = "en",
    as_of: date | None = None,
    source: RegulationSource | None = None,
    settings: RetrievalSettings | None = None,
) -> list[RetrievedSection]:
    """Top-k applicable sections with ts_rank_cd >= tau, best first. Empty means "no evidence".

    Raises RetrievalUnavailable when retrieval cannot run at all.
    """
    settings = settings or get_settings()
    source = source or _source
    if db.get_bind().dialect.name != "postgresql":
        raise RetrievalUnavailable("full-text retrieval requires PostgreSQL")
    versions = _applicable_versions(
        source.list_applicable_regulation_versions(db, as_of or date.today(), language), language
    )
    if not versions:
        logger.info("retrieval no_applicable_versions language=%s", language)
        return []
    rows = search_sections(
        db,
        question=expand_with_synonyms(question, settings.synonyms),
        config=SEARCH_CONFIG[language],
        version_ids=list(versions),
        top_k=settings.top_k,
        min_rank=settings.min_rank,
    )
    # Log counts and scores only, never the question (PR-08).
    logger.info(
        "retrieval done versions=%d results=%d top_rank=%.4f",
        len(versions),
        len(rows),
        rows[0].rank if rows else 0.0,
    )
    return [
        RetrievedSection(
            section_id=r.section_id,
            section_key=r.section_key,
            article_no=r.article_no,
            heading=r.heading,
            body=r.body,
            rank=r.rank,
            version=versions[r.reference_version_id],
        )
        for r in rows
    ]
