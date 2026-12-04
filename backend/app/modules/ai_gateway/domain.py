"""M8 domain logic (pure): parse model text and validate it against the output schema.

Validation method (RAG-03): a small validator for the JSON Schema subset that M8's callers
use. It is self-contained, so no new dependency is added (pyproject lists only fastapi,
uvicorn, sqlalchemy and pydantic). A schema that uses any other keyword is rejected up front,
so the subset can never silently skip a rule. The same schema is what Ollama receives as
`format`, so the model is constrained and the backend re-checks it by the same rules.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from app.modules.ai_gateway.schemas import ProviderUnavailable

SUPPORTED_KEYWORDS = frozenset(
    {
        "type",
        "enum",
        "properties",
        "required",
        "items",
        "minLength",
        "maxLength",
        "minItems",
        "maxItems",
        "additionalProperties",
        "description",
    }
)

_TYPE_CHECKS = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, int | float) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "null": lambda v: v is None,
}


def check_schema_supported(schema: Mapping[str, Any], path: str = "$") -> None:
    """Raise ValueError if the schema uses a keyword or type this validator does not enforce."""
    unknown = set(schema) - SUPPORTED_KEYWORDS
    if unknown:
        raise ValueError(f"unsupported schema keyword(s) at {path}: {sorted(unknown)}")
    types = schema.get("type")
    for t in types if isinstance(types, list) else [types] if types else []:
        if t not in _TYPE_CHECKS:
            raise ValueError(f"unsupported schema type at {path}: {t!r}")
    for name, sub in (schema.get("properties") or {}).items():
        check_schema_supported(sub, f"{path}.{name}")
    if isinstance(schema.get("items"), Mapping):
        check_schema_supported(schema["items"], f"{path}[]")


def schema_errors(value: Any, schema: Mapping[str, Any], path: str = "$") -> list[str]:
    """Violations of `schema` by `value` (empty when valid). Messages carry paths and rule
    names only, never the value itself, so they are safe to log."""
    types = schema.get("type")
    if types is not None:
        allowed = types if isinstance(types, list) else [types]
        if not any(_TYPE_CHECKS[t](value) for t in allowed):
            return [f"{path}: expected type {'|'.join(allowed)}"]
    errors: list[str] = []
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: not an allowed value")
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            errors.append(f"{path}: shorter than minLength")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            errors.append(f"{path}: longer than maxLength")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errors.append(f"{path}: fewer than minItems")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errors.append(f"{path}: more than maxItems")
        if isinstance(schema.get("items"), Mapping):
            for i, item in enumerate(value):
                errors.extend(schema_errors(item, schema["items"], f"{path}[{i}]"))
    if isinstance(value, dict):
        props = schema.get("properties") or {}
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{path}.{key}: required")
        if schema.get("additionalProperties") is False:
            errors.extend(f"{path}.{k}: not allowed" for k in value if k not in props)
        for key, sub in props.items():
            if key in value:
                errors.extend(schema_errors(value[key], sub, f"{path}.{key}"))
    return errors


def parse_structured_output(content: str | None, schema: Mapping[str, Any]) -> dict[str, Any]:
    """Parse model text as JSON and validate it fully against `schema` (types, enums, nested
    fields, lengths). Any violation is `output_invalid`, which the service may retry once.

    Semantic checks (citations, verbatim quotes, numbers) remain M9's job.
    """
    try:
        data = json.loads(content)  # type: ignore[arg-type]
    except (TypeError, ValueError) as exc:
        raise ProviderUnavailable("output_invalid", "not JSON") from exc
    if not isinstance(data, dict):
        raise ProviderUnavailable("output_invalid", "not a JSON object")
    errors = schema_errors(data, schema)
    if errors:
        raise ProviderUnavailable("output_invalid", "; ".join(errors[:5]))
    return data
