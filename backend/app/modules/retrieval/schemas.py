"""M7 Knowledge Retrieval contract types (Blueprint V0.2 7.1 step 3, 7.5; SAD 3.7)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any, Literal, Protocol

Language = Literal["en", "tr"]

# PostgreSQL text-search configuration per regulation language (schema.sql regulation_section).
SEARCH_CONFIG: dict[str, str] = {"en": "english", "tr": "turkish"}


@dataclass(frozen=True)
class RegulationVersionRef:
    """One applicable regulation version, as M5 reports it (published, in force, language).

    Mirrors the M5 contract `list_applicable_regulation_versions(as_of, language)`
    (Blueprint 11.6) and the OpenAPI `ReferenceStamp`.
    """

    reference_version_id: str
    reference_key: str
    version_label: str
    document_title: str
    language: Language
    is_synthetic: bool
    status: str  # as M5 reports it; only "published" versions are searched (RAG-05)
    source_url: str | None = None


@dataclass(frozen=True)
class RetrievedSection:
    """A ranked regulation section. Carries what Citation and RetrievedPassage need."""

    section_id: str
    section_key: str
    article_no: str | None
    heading: str | None
    body: str
    rank: float
    version: RegulationVersionRef

    @property
    def document_title(self) -> str:
        return self.version.document_title

    def reference_stamp(self) -> dict[str, Any]:
        """OpenAPI `ReferenceStamp` for this section's version."""
        v = self.version
        return {
            "reference_version_id": v.reference_version_id,
            "kind": "regulation",
            "reference_key": v.reference_key,
            "version_label": v.version_label,
            "status": v.status,
            "is_synthetic": v.is_synthetic,
        }


class RegulationSource(Protocol):
    """The M5 read contract M7 depends on (applicability filter, Blueprint 7.1 step 2)."""

    def list_applicable_regulation_versions(
        self, db: Any, as_of: date, language: Language
    ) -> Sequence[RegulationVersionRef]: ...


@dataclass(frozen=True)
class RetrievalSettings:
    top_k: int = 6
    min_rank: float = 0.05
    synonyms: Mapping[str, str] | None = None


class RetrievalUnavailable(Exception):  # noqa: N818 - mirrors ProviderUnavailable
    """Retrieval cannot run (no M5 regulation interface yet, or not a PostgreSQL database)."""
