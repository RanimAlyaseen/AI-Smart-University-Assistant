"""M7 domain logic (pure): synonym expansion for the OR query (Blueprint 7.4.1, S3)."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from pathlib import Path

_WORD = re.compile(r"[^\W_]+(?:[-'][^\W_]+)*", re.UNICODE)


def expand_with_synonyms(question: str, synonyms: Mapping[str, str] | None) -> str:
    """Append curated expansions for words of the question. The question itself is kept.

    Matching is on lower-cased whole words, as in eval/retrieval_experiment.py.
    """
    if not synonyms:
        return question
    extra = [synonyms[w] for w in _WORD.findall(question.lower()) if w in synonyms]
    return " ".join([question, *extra]) if extra else question


def load_synonyms(path: str | Path) -> dict[str, str]:
    """Read a BA-curated synonym file: a JSON object of word -> space-separated expansion."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in data.items()
    ):
        raise ValueError("Synonym file must be a JSON object of string to string")
    return {k.lower(): v for k, v in data.items() if not k.startswith("_")}
