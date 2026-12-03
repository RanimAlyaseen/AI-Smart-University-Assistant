from collections.abc import Generator

from sqlalchemy.orm import Session


def get_db() -> Generator[Session, None, None]:
    raise RuntimeError("Database session dependency must be overridden or configured.")
