"""Append-only audit writer. Payloads are redacted before they are stored."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from app.core.ids import new_correlation_id
from app.core.redaction import redact
from app.domain.records import AuditEvent


class AuditService:
    def __init__(self, repo: object, clock: object) -> None:
        self._repo = repo
        self._clock = clock

    async def write(
        self,
        *,
        actor: str,
        event_type: str,
        entity_type: str,
        entity_id: str,
        payload: dict,
        config_version: int | None,
        correlation_id: UUID | None = None,
        ts: datetime | None = None,
    ) -> AuditEvent:
        cleaned = redact(payload)
        assert isinstance(cleaned, dict)
        event = AuditEvent(
            id=0,
            ts=ts or self._clock.now_utc(),
            actor=actor,
            event_type=event_type,
            entity_type=entity_type,
            entity_id=entity_id,
            correlation_id=correlation_id or new_correlation_id(),
            config_version=config_version,
            payload=cleaned,
        )
        return await self._repo.append(event)

    async def query(self, **filters: object) -> tuple[list[AuditEvent], int | None]:
        return await self._repo.query(**filters)
