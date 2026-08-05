"""Typed foundation shared by future business repositories."""

from sqlalchemy.orm import Session

from app.db.base import Base


class BaseRepository[ModelT: Base]:
    """Hold the unit-of-work session used by a model-specific repository."""

    def __init__(self, session: Session) -> None:
        self.session = session
