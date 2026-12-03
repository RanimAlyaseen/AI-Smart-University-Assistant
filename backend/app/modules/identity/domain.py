from __future__ import annotations


def is_valid_role(role: str) -> bool:
    return role in {"student", "admin"}
