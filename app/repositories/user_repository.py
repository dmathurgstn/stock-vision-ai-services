"""User persistence operations."""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.base_repository import BaseRepository


class UserRepository(BaseRepository[User]):
    """Query and persist users within the active unit of work."""

    def __init__(self, session: Session) -> None:
        super().__init__(session)

    def get_by_uuid(self, user_uuid: str) -> User | None:
        return self.session.scalar(select(User).where(User.uuid == user_uuid))

    def get_by_email(self, email: str) -> User | None:
        return self.session.scalar(
            select(User).where(func.lower(User.email) == email.casefold())
        )

    def get_by_username(self, username: str) -> User | None:
        return self.session.scalar(
            select(User).where(func.lower(User.username) == username.casefold())
        )

    def get_by_identifier(self, identifier: str) -> User | None:
        normalized = identifier.casefold()
        return self.session.scalar(
            select(User).where(
                or_(
                    func.lower(User.email) == normalized,
                    func.lower(User.username) == normalized,
                )
            )
        )

    def add(self, user: User) -> User:
        self.session.add(user)
        self.session.flush()
        return user
