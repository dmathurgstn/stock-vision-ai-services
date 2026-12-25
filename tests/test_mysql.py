"""Opt-in real MySQL transaction tests. No development URL fallback."""

import os
import subprocess
import sys
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, delete, make_url, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ApplicationError
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.schemas.auth import UserLogin
from app.schemas.user import UserCreate
from app.services.auth_service import AuthService
from tests.test_auth import REGISTRATION

pytestmark = pytest.mark.mysql


@pytest.fixture(scope="module")
def mysql() -> Iterator[Engine]:
    raw = os.getenv("STOCK_VISION_TEST_DATABASE_URL")
    if not raw:
        pytest.skip("Dedicated test URL required")
    url = make_url(raw)
    name = "stock_vision_ai_test"
    if (
        url.drivername != "mysql+pymysql"
        or url.database != name
        or url.host != "127.0.0.1"
        or url.query
        or url.username != "sv_test"
        or make_url(get_settings().database_url).database == name
    ):
        pytest.fail("Refusing unsafe test configuration")
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as conn:
            if conn.scalar(text("SELECT DATABASE()")) != name:
                pytest.fail("Wrong schema")
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            env={**os.environ, "DATABASE_URL": raw},
            check=True,
        )
        with engine.connect() as conn:
            assert (
                conn.scalar(text("SELECT version_num FROM alembic_version"))
                == "9a838b32df81"
            )
        yield engine
    finally:
        engine.dispose()


def test_mysql_rotation(mysql: Engine) -> None:
    name = "it_" + uuid4().hex
    data = UserCreate(
        email=name + "@example.com", username=name, password=REGISTRATION["password"]
    )
    with Session(mysql, expire_on_commit=False) as s:
        user = AuthService(s).register(data)
        uid = user.id
    try:
        with Session(mysql) as s:
            auth = AuthService(s)
            persisted = s.get(User, uid)
            assert persisted is not None
            assert [r.name for r in persisted.roles] == ["USER"]
            with pytest.raises(ApplicationError) as conflict:
                auth.register(data)
            assert conflict.value.status_code == 409
            s.add(
                User(
                    email=data.email,
                    username=name + "x",
                    password_hash=user.password_hash,
                )
            )
            with pytest.raises(IntegrityError):
                s.flush()
            s.rollback()
            token = auth.login(
                UserLogin(identifier=name, password=data.password)
            ).refresh_token
            with (
                patch.object(auth.tokens, "create_pair", side_effect=RuntimeError),
                pytest.raises(RuntimeError),
            ):
                auth.refresh(token)
            assert not s.in_transaction()
        gate = Barrier(2)

        def rotate() -> str | None:
            with Session(mysql) as s:
                gate.wait(timeout=10)
                try:
                    return AuthService(s).refresh(token).refresh_token
                except ApplicationError as exc:
                    assert exc.status_code == 401
                    return None

        with ThreadPoolExecutor(2) as pool:
            results = [pool.submit(rotate) for _ in range(2)]
            winners = [v for f in results if (v := f.result())]
        assert len(winners) == 1 and winners[0] != token
        with Session(mysql) as s:
            auth = AuthService(s)
            rows = select(RefreshToken).where(RefreshToken.user_id == uid)
            states = {r.token_hash: r.revoked_at is not None for r in s.scalars(rows)}
            assert states == {
                auth.tokens.hash_token(token): True,
                auth.tokens.hash_token(winners[0]): False,
            }
            with pytest.raises(ApplicationError):
                auth.refresh(token)
            auth.logout(winners[0])
            with pytest.raises(ApplicationError):
                auth.refresh(winners[0])
            assert all(r.revoked_at for r in s.scalars(rows))
    finally:
        with mysql.begin() as conn:
            conn.execute(
                delete(User).where(
                    User.id == uid, User.uuid == user.uuid, User.username == name
                )
            )
