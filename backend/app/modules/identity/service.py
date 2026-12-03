from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.identity.repository import IdentityRepository


class IdentityService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = IdentityRepository(db)
