"""SQLAlchemy models matching specs/001-foundation/data-model.md."""

from __future__ import annotations

from datetime import date, datetime, time

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    Numeric,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ENUM, JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

JOB_STATUS = ENUM(
    "started", "succeeded", "failed", "skipped", name="job_status", create_type=False
)
CALENDAR_SOURCE = ENUM("nse", "override", name="calendar_source", create_type=False)
PROVIDER_KIND = ENUM("broker", "data", name="provider_kind", create_type=False)
BREAKER_STATE = ENUM("closed", "open", "half_open", name="breaker_state", create_type=False)


class Base(DeclarativeBase):
    pass


class ConfigVersionRow(Base):
    __tablename__ = "config_versions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    actor: Mapped[str] = mapped_column(Text, nullable=False)
    snapshot: Mapped[dict] = mapped_column(JSONB, nullable=False)
    diff: Mapped[dict] = mapped_column(JSONB, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    rolled_back_from: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("config_versions.id"), nullable=True
    )


class AuditEventRow(Base):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    actor: Mapped[str] = mapped_column(Text, nullable=False)
    event_type: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(Text, nullable=False)
    entity_id: Mapped[str] = mapped_column(Text, nullable=False)
    correlation_id: Mapped[str] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    config_version: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("config_versions.id"), nullable=True
    )
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False)


class JobRunRow(Base):
    __tablename__ = "job_runs"
    __table_args__ = (UniqueConstraint("job_name", "trading_date", "slot", name="uq_job_run"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    job_name: Mapped[str] = mapped_column(Text, nullable=False)
    trading_date: Mapped[date] = mapped_column(Date, nullable=False)
    slot: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(JOB_STATUS, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    config_version: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("config_versions.id"), nullable=True
    )
    detail: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)


class TradingCalendarRow(Base):
    __tablename__ = "trading_calendar"

    date: Mapped[date] = mapped_column(Date, primary_key=True)
    is_trading_day: Mapped[bool] = mapped_column(Boolean, nullable=False)
    session_open: Mapped[time | None] = mapped_column(Time, nullable=True)
    session_close: Mapped[time | None] = mapped_column(Time, nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(CALENDAR_SOURCE, nullable=False)


class ProviderStatusRow(Base):
    __tablename__ = "provider_status"

    provider: Mapped[str] = mapped_column(Text, primary_key=True)
    kind: Mapped[str] = mapped_column(PROVIDER_KIND, nullable=False)
    last_ok: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    consecutive_failures: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    breaker_state: Mapped[str] = mapped_column(BREAKER_STATE, nullable=False, default="closed")
    opened_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_probe_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)


class LoginAttemptRow(Base):
    __tablename__ = "login_attempts"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ip: Mapped[str] = mapped_column(Text, nullable=False)
    success: Mapped[bool] = mapped_column(Boolean, nullable=False)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class BrokerCostScheduleRow(Base):
    __tablename__ = "broker_cost_schedules"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    broker: Mapped[str] = mapped_column(Text, nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    brokerage_delivery_pct: Mapped[object] = mapped_column(Numeric, nullable=False)
    brokerage_delivery_flat_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    brokerage_min_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    stt_buy_pct: Mapped[object] = mapped_column(Numeric, nullable=False)
    stt_sell_pct: Mapped[object] = mapped_column(Numeric, nullable=False)
    stamp_buy_pct: Mapped[object] = mapped_column(Numeric, nullable=False)
    exchange_pct: Mapped[object] = mapped_column(Numeric, nullable=False)
    sebi_per_crore_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    gst_pct: Mapped[object] = mapped_column(Numeric, nullable=False)
    dp_charge_sell_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    pledge_fee_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class EncryptedSecretRow(Base):
    __tablename__ = "encrypted_secrets"

    name: Mapped[str] = mapped_column(Text, primary_key=True)
    ciphertext: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
