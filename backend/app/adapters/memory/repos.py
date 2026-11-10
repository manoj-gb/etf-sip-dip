"""Process-local repositories. Postgres is the system of record in deployment."""

from __future__ import annotations

import asyncio
from datetime import date, datetime

from app.domain.records import AuditEvent, ConfigVersion, JobRecord, ProviderState, StoredSecret


class MemoryConfigRepo:
    def __init__(self) -> None:
        self.rows: list[ConfigVersion] = []

    async def latest(self) -> ConfigVersion | None:
        return self.rows[-1] if self.rows else None

    async def get(self, version_id: int) -> ConfigVersion | None:
        return next((row for row in self.rows if row.id == version_id), None)

    async def history(self) -> list[ConfigVersion]:
        return list(self.rows)

    async def add(
        self,
        *,
        actor: str,
        snapshot: dict,
        diff: dict,
        reason: str | None,
        rolled_back_from: int | None,
        created_at: datetime,
    ) -> ConfigVersion:
        row = ConfigVersion(
            id=len(self.rows) + 1,
            created_at=created_at,
            actor=actor,
            snapshot=snapshot,
            diff=diff,
            reason=reason,
            rolled_back_from=rolled_back_from,
        )
        self.rows.append(row)
        return row


class MemoryAuditRepo:
    def __init__(self) -> None:
        self.rows: list[AuditEvent] = []

    async def append(self, event: AuditEvent) -> AuditEvent:
        stored = AuditEvent(
            id=len(self.rows) + 1,
            ts=event.ts,
            actor=event.actor,
            event_type=event.event_type,
            entity_type=event.entity_type,
            entity_id=event.entity_id,
            correlation_id=event.correlation_id,
            config_version=event.config_version,
            payload=event.payload,
        )
        self.rows.append(stored)
        return stored

    async def query(
        self,
        *,
        start: datetime | None,
        end: datetime | None,
        event_type: str | None,
        entity_id: str | None,
        correlation_id: str | None,
        cursor: int | None,
        limit: int,
    ) -> tuple[list[AuditEvent], int | None]:
        matched = []
        for row in self.rows:
            if cursor is not None and row.id <= cursor:
                continue
            if start is not None and row.ts < start:
                continue
            if end is not None and row.ts > end:
                continue
            if event_type is not None and row.event_type != event_type:
                continue
            if entity_id is not None and row.entity_id != entity_id:
                continue
            if correlation_id is not None and str(row.correlation_id) != correlation_id:
                continue
            matched.append(row)
        page = matched[:limit]
        next_cursor = page[-1].id if len(matched) > limit else None
        return page, next_cursor


class MemoryJobRepo:
    def __init__(self) -> None:
        self.rows: dict[tuple[str, date, str], JobRecord] = {}
        self._ids = 0
        self._lock = asyncio.Lock()

    async def get(self, name: str, trading_date: date, slot: str) -> JobRecord | None:
        return self.rows.get((name, trading_date, slot))

    async def last_for(self, name: str) -> JobRecord | None:
        found = [row for row in self.rows.values() if row.job_name == name]
        if not found:
            return None
        return max(found, key=lambda row: (row.trading_date, row.id))

    async def try_start(
        self,
        *,
        name: str,
        trading_date: date,
        slot: str,
        config_version: int | None,
        started_at: datetime,
    ) -> JobRecord | None:
        async with self._lock:
            existing = self.rows.get((name, trading_date, slot))
            if existing is None:
                self._ids += 1
                row = JobRecord(
                    id=self._ids,
                    job_name=name,
                    trading_date=trading_date,
                    slot=slot,
                    status="started",
                    started_at=started_at,
                    finished_at=None,
                    config_version=config_version,
                )
                self.rows[(name, trading_date, slot)] = row
                return row
            if existing.status == "started" and existing.finished_at is None:
                return existing
            return None

    async def finish(
        self, record_id: int, status: str, finished_at: datetime, detail: dict
    ) -> None:
        for row in self.rows.values():
            if row.id == record_id:
                row.status = status
                row.finished_at = finished_at
                row.detail = detail
                return
        raise KeyError(record_id)


class MemoryProviderRepo:
    def __init__(self) -> None:
        self.rows: dict[str, ProviderState] = {}

    async def get(self, provider: str) -> ProviderState | None:
        return self.rows.get(provider)

    async def save(self, state: ProviderState) -> None:
        self.rows[state.provider] = state

    async def list_all(self) -> list[ProviderState]:
        return list(self.rows.values())


class MemorySecretRepo:
    def __init__(self) -> None:
        self.rows: dict[str, StoredSecret] = {}

    async def upsert(self, secret: StoredSecret) -> None:
        self.rows[secret.name] = secret

    async def get(self, name: str) -> StoredSecret | None:
        return self.rows.get(name)


class MemoryLoginRepo:
    def __init__(self) -> None:
        self.rows: list[dict] = []

    async def add(self, *, ts: datetime, ip: str, success: bool, locked_until: datetime | None) -> None:
        self.rows.append({"ts": ts, "ip": ip, "success": success, "locked_until": locked_until})
