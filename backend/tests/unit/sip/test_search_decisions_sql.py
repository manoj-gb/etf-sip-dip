"""Postgres search SQL must not call lower() on uuid or enum columns."""

from __future__ import annotations

from app.adapters.db.sip_repo import PgSipRepo


class _Result:
    def mappings(self):
        return self

    def all(self):
        return []


class _Session:
    def __init__(self) -> None:
        self.sql = ""

    async def execute(self, statement, _params=None):
        self.sql = str(statement)
        return _Result()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return False


async def test_search_decisions_casts_uuid_and_enum_before_lower() -> None:
    session = _Session()
    repo = PgSipRepo(lambda: session)
    await repo.search_decisions("buy", 5)
    sql = " ".join(session.sql.split()).lower()
    assert "lower(id)" not in sql
    assert "lower(verdict)" not in sql
    assert "cast(id as text)" in sql or "id::text" in sql
    assert "cast(verdict as text)" in sql or "verdict::text" in sql
