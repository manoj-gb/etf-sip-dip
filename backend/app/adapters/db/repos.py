"""Postgres repositories."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.adapters.db.models import (
    AuditEventRow,
    ConfigVersionRow,
    EncryptedSecretRow,
    JobRunRow,
    LoginAttemptRow,
    ProviderStatusRow,
)
from app.domain.records import AuditEvent, ConfigVersion, JobRecord, ProviderState, StoredSecret


def _config(row: ConfigVersionRow) -> ConfigVersion:
    return ConfigVersion(
        id=row.id,
        created_at=row.created_at,
        actor=row.actor,
        snapshot=row.snapshot,
        diff=row.diff,
        reason=row.reason,
        rolled_back_from=row.rolled_back_from,
    )


def _audit(row: AuditEventRow) -> AuditEvent:
    return AuditEvent(
        id=row.id,
        ts=row.ts,
        actor=row.actor,
        event_type=row.event_type,
        entity_type=row.entity_type,
        entity_id=row.entity_id,
        correlation_id=row.correlation_id,
        config_version=row.config_version,
        payload=row.payload,
    )


def _job(row: JobRunRow) -> JobRecord:
    return JobRecord(
        id=row.id,
        job_name=row.job_name,
        trading_date=row.trading_date,
        slot=row.slot,
        status=row.status,
        started_at=row.started_at,
        finished_at=row.finished_at,
        config_version=row.config_version,
        detail=row.detail or {},
    )


def _provider(row: ProviderStatusRow) -> ProviderState:
    return ProviderState(
        provider=row.provider,
        kind=row.kind,
        last_ok=row.last_ok,
        last_error=row.last_error,
        consecutive_failures=row.consecutive_failures,
        breaker_state=row.breaker_state,
        opened_at=row.opened_at,
        next_probe_at=row.next_probe_at,
        last_latency_ms=row.last_latency_ms,
    )


class PgConfigRepo:
    def __init__(self, session_factory: object) -> None:
        self._sf = session_factory

    async def latest(self) -> ConfigVersion | None:
        async with self._sf() as session:
            row = (
                await session.execute(select(ConfigVersionRow).order_by(ConfigVersionRow.id.desc()).limit(1))
            ).scalar_one_or_none()
            return _config(row) if row else None

    async def get(self, version_id: int) -> ConfigVersion | None:
        async with self._sf() as session:
            row = await session.get(ConfigVersionRow, version_id)
            return _config(row) if row else None

    async def history(self) -> list[ConfigVersion]:
        async with self._sf() as session:
            rows = (await session.execute(select(ConfigVersionRow).order_by(ConfigVersionRow.id))).scalars()
            return [_config(row) for row in rows]

    async def add(self, **kwargs: object) -> ConfigVersion:
        async with self._sf() as session:
            row = ConfigVersionRow(
                created_at=kwargs["created_at"],
                actor=kwargs["actor"],
                snapshot=kwargs["snapshot"],
                diff=kwargs["diff"],
                reason=kwargs["reason"],
                rolled_back_from=kwargs["rolled_back_from"],
            )
            session.add(row)
            await session.commit()
            await session.refresh(row)
            return _config(row)


class PgAuditRepo:
    def __init__(self, session_factory: object) -> None:
        self._sf = session_factory

    async def append(self, event: AuditEvent) -> AuditEvent:
        async with self._sf() as session:
            row = AuditEventRow(
                ts=event.ts,
                actor=event.actor,
                event_type=event.event_type,
                entity_type=event.entity_type,
                entity_id=event.entity_id,
                correlation_id=event.correlation_id,
                config_version=event.config_version,
                payload=event.payload,
            )
            session.add(row)
            await session.commit()
            await session.refresh(row)
            return _audit(row)

    async def query(self, **filters: object) -> tuple[list[AuditEvent], int | None]:
        async with self._sf() as session:
            stmt = select(AuditEventRow).order_by(AuditEventRow.id)
            if filters.get("cursor") is not None:
                stmt = stmt.where(AuditEventRow.id > filters["cursor"])
            if filters.get("start") is not None:
                stmt = stmt.where(AuditEventRow.ts >= filters["start"])
            if filters.get("end") is not None:
                stmt = stmt.where(AuditEventRow.ts <= filters["end"])
            if filters.get("event_type") is not None:
                stmt = stmt.where(AuditEventRow.event_type == filters["event_type"])
            if filters.get("entity_id") is not None:
                stmt = stmt.where(AuditEventRow.entity_id == filters["entity_id"])
            if filters.get("correlation_id") is not None:
                stmt = stmt.where(AuditEventRow.correlation_id == filters["correlation_id"])
            limit = int(filters.get("limit") or 100)
            rows = (await session.execute(stmt.limit(limit + 1))).scalars().all()
            page = rows[:limit]
            next_cursor = page[-1].id if len(rows) > limit else None
            return [_audit(row) for row in page], next_cursor


class PgJobRepo:
    def __init__(self, session_factory: object) -> None:
        self._sf = session_factory

    async def get(self, name: str, trading_date: date, slot: str) -> JobRecord | None:
        async with self._sf() as session:
            row = (
                await session.execute(
                    select(JobRunRow).where(
                        JobRunRow.job_name == name,
                        JobRunRow.trading_date == trading_date,
                        JobRunRow.slot == slot,
                    )
                )
            ).scalar_one_or_none()
            return _job(row) if row else None

    async def last_for(self, name: str) -> JobRecord | None:
        async with self._sf() as session:
            row = (
                await session.execute(
                    select(JobRunRow).where(JobRunRow.job_name == name).order_by(JobRunRow.id.desc()).limit(1)
                )
            ).scalar_one_or_none()
            return _job(row) if row else None

    async def try_start(self, **kwargs: object) -> JobRecord | None:
        async with self._sf() as session:
            await session.execute(
                text("SELECT pg_advisory_xact_lock(hashtext(:key)::bigint)"),
                {"key": f"{kwargs['name']}:{kwargs['trading_date']}:{kwargs['slot']}"},
            )
            existing = (
                await session.execute(
                    select(JobRunRow).where(
                        JobRunRow.job_name == kwargs["name"],
                        JobRunRow.trading_date == kwargs["trading_date"],
                        JobRunRow.slot == kwargs["slot"],
                    )
                )
            ).scalar_one_or_none()
            if existing is None:
                row = JobRunRow(
                    job_name=kwargs["name"],
                    trading_date=kwargs["trading_date"],
                    slot=kwargs["slot"],
                    status="started",
                    started_at=kwargs["started_at"],
                    finished_at=None,
                    config_version=kwargs["config_version"],
                    detail={},
                )
                session.add(row)
                await session.commit()
                await session.refresh(row)
                return _job(row)
            if existing.status == "started" and existing.finished_at is None:
                await session.commit()
                return _job(existing)
            await session.commit()
            return None

    async def finish(self, record_id: int, status: str, finished_at: datetime, detail: dict) -> None:
        async with self._sf() as session:
            row = await session.get(JobRunRow, record_id)
            if row is None:
                raise KeyError(record_id)
            row.status = status
            row.finished_at = finished_at
            row.detail = detail
            await session.commit()


class PgProviderRepo:
    def __init__(self, session_factory: object) -> None:
        self._sf = session_factory

    async def get(self, provider: str) -> ProviderState | None:
        async with self._sf() as session:
            row = await session.get(ProviderStatusRow, provider)
            return _provider(row) if row else None

    async def save(self, state: ProviderState) -> None:
        async with self._sf() as session:
            stmt = pg_insert(ProviderStatusRow).values(
                provider=state.provider,
                kind=state.kind,
                last_ok=state.last_ok,
                last_error=state.last_error,
                consecutive_failures=state.consecutive_failures,
                breaker_state=state.breaker_state,
                opened_at=state.opened_at,
                next_probe_at=state.next_probe_at,
                last_latency_ms=state.last_latency_ms,
            )
            stmt = stmt.on_conflict_do_update(
                index_elements=[ProviderStatusRow.provider],
                set_={
                    "kind": stmt.excluded.kind,
                    "last_ok": stmt.excluded.last_ok,
                    "last_error": stmt.excluded.last_error,
                    "consecutive_failures": stmt.excluded.consecutive_failures,
                    "breaker_state": stmt.excluded.breaker_state,
                    "opened_at": stmt.excluded.opened_at,
                    "next_probe_at": stmt.excluded.next_probe_at,
                    "last_latency_ms": stmt.excluded.last_latency_ms,
                },
            )
            await session.execute(stmt)
            await session.commit()

    async def list_all(self) -> list[ProviderState]:
        async with self._sf() as session:
            rows = (await session.execute(select(ProviderStatusRow))).scalars()
            return [_provider(row) for row in rows]


class PgSecretRepo:
    def __init__(self, session_factory: object) -> None:
        self._sf = session_factory

    async def upsert(self, secret: StoredSecret) -> None:
        async with self._sf() as session:
            stmt = pg_insert(EncryptedSecretRow).values(
                name=secret.name,
                ciphertext=secret.ciphertext,
                updated_at=secret.updated_at,
                expires_at=secret.expires_at,
            )
            stmt = stmt.on_conflict_do_update(
                index_elements=[EncryptedSecretRow.name],
                set_={
                    "ciphertext": stmt.excluded.ciphertext,
                    "updated_at": stmt.excluded.updated_at,
                    "expires_at": stmt.excluded.expires_at,
                },
            )
            await session.execute(stmt)
            await session.commit()

    async def get(self, name: str) -> StoredSecret | None:
        async with self._sf() as session:
            row = await session.get(EncryptedSecretRow, name)
            if row is None:
                return None
            return StoredSecret(
                name=row.name,
                ciphertext=row.ciphertext,
                updated_at=row.updated_at,
                expires_at=row.expires_at,
            )


class PgLoginRepo:
    def __init__(self, session_factory: object) -> None:
        self._sf = session_factory

    async def add(self, *, ts: datetime, ip: str, success: bool, locked_until: datetime | None) -> None:
        async with self._sf() as session:
            session.add(LoginAttemptRow(ts=ts, ip=ip, success=success, locked_until=locked_until))
            await session.commit()


class PgLeaderLock:
    def __init__(self, engine: object, key: int) -> None:
        self._engine = engine
        self._key = key
        self._conn = None

    async def try_acquire(self) -> bool:
        self._conn = await self._engine.connect()
        got = await self._conn.scalar(text("SELECT pg_try_advisory_lock(:k)"), {"k": self._key})
        if not got:
            await self._conn.close()
            self._conn = None
            return False
        return True

    async def release(self) -> None:
        if self._conn is not None:
            await self._conn.execute(text("SELECT pg_advisory_unlock(:k)"), {"k": self._key})
            await self._conn.close()
            self._conn = None
