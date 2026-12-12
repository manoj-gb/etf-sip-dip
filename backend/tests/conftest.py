"""Shared fixtures. Storage stays in memory so unit tests do not need Postgres."""

from __future__ import annotations

from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from argon2 import PasswordHasher
from httpx import ASGITransport, AsyncClient

from app.application.container import build_container
from app.core.clock import FakeClock
from app.core.settings import Settings
from app.main import create_app

ROOT = Path(__file__).resolve().parents[2]
FAST_HASHER = PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(datetime(2026, 11, 10, 9, 0, tzinfo=UTC))


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        storage="memory",
        config_dir=str(ROOT / "config"),
        admin_password="test-password",
        viewer_password="viewer-password",
        app_secret_key="test-secret-key",
        api_key="test-api-key",
        totp_secret="JBSWY3DPEHPK3PXP",
    )


@pytest.fixture
def container(settings, clock):
    async def holidays(_market, _timeout):
        return {date(2026, 11, 12): "Test holiday"}

    return build_container(settings, clock=clock, hasher=FAST_HASHER, holiday_fetcher=holidays)


@pytest.fixture
async def client(container):
    app = create_app(container)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as http:
        yield http
