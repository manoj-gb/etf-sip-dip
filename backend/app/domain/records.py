"""Domain records shared by repositories. No persistence."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from uuid import UUID


@dataclass
class ConfigVersion:
    id: int
    created_at: datetime
    actor: str
    snapshot: dict
    diff: dict
    reason: str | None
    rolled_back_from: int | None


@dataclass
class AuditEvent:
    id: int
    ts: datetime
    actor: str
    event_type: str
    entity_type: str
    entity_id: str
    correlation_id: UUID
    config_version: int | None
    payload: dict


@dataclass
class JobRecord:
    id: int
    job_name: str
    trading_date: date
    slot: str
    status: str
    started_at: datetime
    finished_at: datetime | None
    config_version: int | None
    detail: dict = field(default_factory=dict)


@dataclass
class ProviderState:
    provider: str
    kind: str
    last_ok: datetime | None = None
    last_error: str | None = None
    consecutive_failures: int = 0
    breaker_state: str = "closed"
    opened_at: datetime | None = None
    next_probe_at: datetime | None = None
    last_latency_ms: int | None = None


@dataclass
class StoredSecret:
    name: str
    ciphertext: bytes
    updated_at: datetime
    expires_at: datetime | None = None
