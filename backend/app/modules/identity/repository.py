from __future__ import annotations

from sqlalchemy.orm import Session


class IdentityRepository:
    def __init__(self, db: Session) -> None:
        self.db = db
