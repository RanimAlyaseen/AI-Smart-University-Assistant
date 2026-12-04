"""Strong ETags and If-Match preconditions (Blueprint 6.4, PA-02).

The ETag of a versioned resource is the strong value `"<row_version>"`. Every write that
takes If-Match uses compare-and-update in SQL; these helpers only parse and format headers.
"""

from __future__ import annotations

import re
from typing import Annotated

from fastapi import Depends, Header, Response

from app.core.http_contract import problem


def _if_match_header(
    if_match: Annotated[str | None, Header(alias="If-Match")] = None,
) -> str | None:
    return if_match


IfMatch = Annotated[str | None, Depends(_if_match_header)]

_IF_MATCH = re.compile(r'^"([1-9][0-9]*)"$')


def etag_value(row_version: int) -> str:
    return f'"{row_version}"'


def set_etag(response: Response, row_version: int) -> None:
    response.headers["ETag"] = etag_value(row_version)


def required_version(if_match: str | None) -> int:
    """Parse If-Match. Missing -> 428 PRECONDITION_REQUIRED; malformed -> 412 (cannot match)."""
    if if_match is None or if_match.strip() == "":
        raise problem(428, "PRECONDITION_REQUIRED", "Send If-Match with the ETag you last read.")
    m = _IF_MATCH.match(if_match.strip())
    if m is None:
        raise problem(412, "PRECONDITION_FAILED", 'If-Match must be a strong ETag such as "3".')
    return int(m.group(1))


def precondition_failed(current_version: int) -> Exception:
    return problem(
        412,
        "PRECONDITION_FAILED",
        "The resource changed since it was read. Reload it and try again.",
        headers={"ETag": etag_value(current_version)},
    )
