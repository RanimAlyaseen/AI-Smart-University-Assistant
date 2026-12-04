"""M8 domain logic (pure): parse model text into the structured output object."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from app.modules.ai_gateway.schemas import ProviderUnavailable


def parse_structured_output(content: str | None, schema: Mapping[str, Any]) -> dict[str, Any]:
    """Parse model text as a JSON object and check the schema's required top-level keys.

    Field-level semantics (citations, quotes, statuses) are checked by M9, not here.
    """
    try:
        data = json.loads(content)  # type: ignore[arg-type]
    except (TypeError, ValueError) as exc:
        raise ProviderUnavailable("output_invalid", "not JSON") from exc
    if not isinstance(data, dict):
        raise ProviderUnavailable("output_invalid", "not a JSON object")
    missing = [key for key in schema.get("required", []) if key not in data]
    if missing:
        raise ProviderUnavailable("output_invalid", f"missing keys: {', '.join(missing)}")
    return data
