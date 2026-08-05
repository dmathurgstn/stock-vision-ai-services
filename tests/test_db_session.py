"""Tests for SQLAlchemy session infrastructure."""

from collections.abc import Generator
from contextlib import suppress
from unittest.mock import MagicMock, patch

from sqlalchemy.orm import Session

from app.db.session import SessionLocal, get_db


def test_session_factory_creates_session() -> None:
    """SessionLocal creates a typed SQLAlchemy session without connecting eagerly."""
    session = SessionLocal()

    try:
        assert isinstance(session, Session)
        assert session.bind is not None
    finally:
        session.close()


def test_get_db_closes_session() -> None:
    """The request dependency releases its session after use."""
    session = MagicMock(spec=Session)

    with patch("app.db.session.SessionLocal", return_value=session):
        dependency: Generator[Session, None, None] = get_db()
        assert next(dependency) is session
        dependency.close()

    session.close.assert_called_once()


def test_get_db_rolls_back_and_closes_after_failure() -> None:
    """Request failures roll back unfinished work before releasing the session."""
    session = MagicMock(spec=Session)

    with patch("app.db.session.SessionLocal", return_value=session):
        dependency: Generator[Session, None, None] = get_db()
        assert next(dependency) is session

        with suppress(RuntimeError):
            dependency.throw(RuntimeError("request failed"))

    session.rollback.assert_called_once()
    session.close.assert_called_once()
