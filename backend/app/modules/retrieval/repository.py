"""M7 full-text query over regulation_section (owned by M5, read by M7; schema.sql V0.2).

Only sections of versions that M5 reports as applicable are searched. The table is read
with SQL rather than M5's ORM models, which M7 may not import (importlinter m7-boundary).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.orm import Session

# OR over the question's lexemes (Blueprint 7.1 step 3, strategy S2). The lexemes are already
# normalised by the language configuration, so the tsquery is built with 'simple' to avoid
# stemming them twice; quote_literal keeps any punctuation inside a lexeme from breaking it.
_SEARCH_SQL = text(
    """
    WITH q AS (
        SELECT to_tsquery('simple', string_agg(quote_literal(lexeme), ' | ')) AS query
        FROM unnest(to_tsvector(CAST(:config AS regconfig), :question))
    ),
    ranked AS (
        SELECT s.id::text AS section_id,
               s.reference_version_id::text AS reference_version_id,
               s.section_key, s.article_no, s.heading, s.body,
               ts_rank_cd(s.search_vector, q.query) AS rank
        FROM regulation_section AS s, q
        WHERE q.query IS NOT NULL
          AND s.reference_version_id = ANY(CAST(:version_ids AS uuid[]))
          AND s.search_vector @@ q.query
    )
    SELECT * FROM ranked
    WHERE rank >= :min_rank
    ORDER BY rank DESC, section_key
    LIMIT :top_k
    """
)


@dataclass(frozen=True)
class SectionRow:
    section_id: str
    reference_version_id: str
    section_key: str
    article_no: str | None
    heading: str | None
    body: str
    rank: float


def search_sections(
    db: Session,
    *,
    question: str,
    config: str,
    version_ids: Sequence[str],
    top_k: int,
    min_rank: float,
) -> list[SectionRow]:
    rows = db.execute(
        _SEARCH_SQL,
        {
            "config": config,
            "question": question,
            "version_ids": list(version_ids),
            "min_rank": min_rank,
            "top_k": top_k,
        },
    ).mappings()
    return [
        SectionRow(
            section_id=r["section_id"],
            reference_version_id=r["reference_version_id"],
            section_key=r["section_key"],
            article_no=r["article_no"],
            heading=r["heading"],
            body=r["body"],
            rank=float(r["rank"]),
        )
        for r in rows
    ]
