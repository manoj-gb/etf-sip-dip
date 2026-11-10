"""Postgres checks. Skipped unless RUN_DB_TESTS=1 and DATABASE_URL is set."""

from __future__ import annotations

import os
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import create_async_engine

pytestmark = pytest.mark.skipif(os.getenv("RUN_DB_TESTS") != "1", reason="postgres not requested")


async def test_audit_rows_cannot_be_updated_or_deleted() -> None:
    engine = create_async_engine(os.environ["DATABASE_URL"])
    async with engine.connect() as connection:
        await connection.execute(
            text(
                """
                INSERT INTO audit_events
                    (ts, actor, event_type, entity_type, entity_id, correlation_id, payload)
                VALUES
                    (:ts, 'tester', 'job.started', 'job', 'pre_check', :cid, '{}'::jsonb)
                """
            ),
            {"ts": datetime.now(UTC), "cid": uuid4()},
        )
        await connection.commit()
        with pytest.raises(DBAPIError):
            await connection.execute(text("UPDATE audit_events SET actor = 'mutated'"))
            await connection.commit()
        await connection.rollback()
        with pytest.raises(DBAPIError):
            await connection.execute(text("DELETE FROM audit_events"))
            await connection.commit()
        await connection.rollback()
    await engine.dispose()


async def test_second_connection_does_not_get_the_leader_lock() -> None:
    engine = create_async_engine(os.environ["DATABASE_URL"])
    first = await engine.connect()
    second = await engine.connect()
    try:
        assert await first.scalar(text("SELECT pg_try_advisory_lock(1001)")) is True
        assert await second.scalar(text("SELECT pg_try_advisory_lock(1001)")) is False
    finally:
        await first.execute(text("SELECT pg_advisory_unlock(1001)"))
        await first.close()
        await second.close()
        await engine.dispose()
