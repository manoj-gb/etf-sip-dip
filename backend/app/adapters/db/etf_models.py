"""SQLAlchemy rows for the ETF universe. The migration is the source of the tables."""

from __future__ import annotations

from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import BigInteger, Boolean, Date, DateTime, ForeignKey, Integer, Numeric, Text, Time
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.adapters.db.models import Base


class IndexRow(Base):
    __tablename__ = "indices"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    provider: Mapped[str] = mapped_column(Text, nullable=False)
    has_tri: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class EtfRow(Base):
    __tablename__ = "etfs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    isin: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    amc: Mapped[str] = mapped_column(Text, nullable=False, default="")
    category: Mapped[str] = mapped_column(Text, nullable=False)
    underlying_index_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("indices.id"), nullable=True)
    listing_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    category_override: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class EtfBarRow(Base):
    __tablename__ = "etf_daily_bars"

    etf_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("etfs.id"), primary_key=True)
    trading_date: Mapped[date] = mapped_column(Date, primary_key=True)
    open: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    high: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    low: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    close: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    adj_close: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    volume: Mapped[int] = mapped_column(BigInteger, nullable=False)
    traded_value: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    source: Mapped[str] = mapped_column(Text, nullable=False)


class EtfNavRow(Base):
    __tablename__ = "etf_inav"

    etf_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("etfs.id"), primary_key=True)
    trading_date: Mapped[date] = mapped_column(Date, primary_key=True)
    ts: Mapped[time] = mapped_column(Time, primary_key=True)
    inav: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    nav_eod: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    source: Mapped[str] = mapped_column(Text, nullable=False)


class EtfFundamentalRow(Base):
    __tablename__ = "etf_fundamentals"

    etf_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("etfs.id"), primary_key=True)
    as_of: Mapped[date] = mapped_column(Date, primary_key=True)
    aum_inr: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    expense_ratio_pct: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    source: Mapped[str] = mapped_column(Text, nullable=False)


class IndexDailyRow(Base):
    __tablename__ = "index_daily"

    index_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("indices.id"), primary_key=True)
    trading_date: Mapped[date] = mapped_column(Date, primary_key=True)
    close: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    tri_close: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    source: Mapped[str] = mapped_column(Text, nullable=False)


class EtfSnapshotRow(Base):
    __tablename__ = "etf_metric_snapshots"

    etf_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("etfs.id"), primary_key=True)
    as_of: Mapped[date] = mapped_column(Date, primary_key=True)
    metrics: Mapped[dict] = mapped_column(JSONB, nullable=False)


class SavedScreenRow(Base):
    __tablename__ = "saved_screens"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    filters: Mapped[dict] = mapped_column(JSONB, nullable=False)
    sort: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    is_preset: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class IngestRunRow(Base):
    __tablename__ = "ingest_runs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(Text, nullable=False)
    trading_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    rows: Mapped[int] = mapped_column(Integer, nullable=False)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class BasketDraftRow(Base):
    __tablename__ = "basket_draft"

    symbol: Mapped[str] = mapped_column(Text, ForeignKey("etfs.symbol"), primary_key=True)
    target_weight: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
