"""M7 public interface. Only M9 (assistant) may import this."""

from __future__ import annotations

from app.modules.retrieval.schemas import (
    RegulationSource,
    RegulationVersionRef,
    RetrievalSettings,
    RetrievalUnavailable,
    RetrievedSection,
)
from app.modules.retrieval.service import configure, get_settings, retrieve

__all__ = [
    "RegulationSource",
    "RegulationVersionRef",
    "RetrievalSettings",
    "RetrievalUnavailable",
    "RetrievedSection",
    "configure",
    "get_settings",
    "retrieve",
]
