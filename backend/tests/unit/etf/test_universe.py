"""Universe ingest, screener query, screens, and basket draft."""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

import pytest

from app.adapters.memory.etf import MemoryEtfRepo
from app.adapters.notify.channels import RecordingNotifier
from app.application.etf.compute import compute_all
from app.application.etf.files import load_directory
from app.application.etf.ingest import IngestBatch, apply_batch
from app.application.etf.jobs import run_eod
from app.application.etf.query import TooManySymbols, compare_rows, run_screen
from app.config.models import AppConfig
from app.core.clock import FakeClock
from app.domain.etf.models import DailyBar, EtfListing, NavRecord
from app.domain.etf.screener import InvalidQuery, MetricFilter, ScreenQuery, ScreenRow, UnknownMetric, screen
from app.domain.etf.stored import StoredBar, StoredEtf

ROOT = Path(__file__).resolve().parents[3]


def _etf(
    symbol: str, category: str = "EQUITY", status: str = "active", expense: str = "0.20"
) -> tuple[StoredEtf, dict]:
    stored = StoredEtf(symbol, f"IN{symbol}", symbol, "AMC", category, "Nifty Smallcap 250", date(2020, 1, 1), status)
    metrics = {
        "expense_ratio_pct": {
            "value": expense,
            "unit": "pct",
            "reason": None,
            "as_of": "2026-11-10",
            "source": "amfi_ter",
        }
    }
    return stored, metrics


def _bar(trading_date: date, close: str, traded: str) -> StoredBar:
    price = Decimal(close)
    return StoredBar("SMALLCAP", trading_date, price, price, price, price, price, 1, Decimal(traded), "nse_bhavcopy")


def _listing(symbol: str, isin: str, name: str, underlying: str) -> EtfListing:
    return EtfListing(symbol, isin, name, date(2020, 1, 8), underlying, "EQUITY", "nse_etf_list")


def _row(symbol: str, category: str, expense: str, status: str = "active") -> ScreenRow:
    return ScreenRow(
        symbol,
        symbol,
        category,
        status,
        "IN",
        "AMC",
        "Nifty Smallcap 250",
        {
            "expense_ratio_pct": {"value": expense, "unit": "pct", "reason": None},
            "avg_traded_value_3m": {"value": "20000000", "unit": "inr", "reason": None},
        },
    )


def test_search_uses_the_exchange_underlying_name() -> None:
    small = _row("SMALL", "EQUITY", "0.20")
    large = ScreenRow("NIFTY", "Nifty ETF", "EQUITY", "active", "IN", "AMC", "Nifty 50", small.metrics)
    page = screen([small, large], ScreenQuery(search="Smallcap"))
    assert [row.symbol for row in page.items] == ["SMALL"]


def test_search_tolerates_a_one_character_symbol_typo() -> None:
    bees = ScreenRow(
        "NIFTYBEES",
        "Nippon India ETF Nifty BeES",
        "EQUITY",
        "active",
        "IN",
        "AMC",
        "Nifty 50",
        _row("NIFTYBEES", "EQUITY", "0.20").metrics,
    )
    gold = ScreenRow(
        "GOLDBEES",
        "Nippon India ETF Gold BeES",
        "COMMODITY",
        "active",
        "IN",
        "AMC",
        "Gold",
        bees.metrics,
    )
    page = screen([bees, gold], ScreenQuery(search="NIFTYBEE"))
    assert [row.symbol for row in page.items] == ["NIFTYBEES"]
    transposed = screen([bees, gold], ScreenQuery(search="NIFTYBESE"))
    assert [row.symbol for row in transposed.items] == ["NIFTYBEES"]


def test_screen_filters_sorts_and_rejects_unknown_metrics() -> None:
    rows = [_row("BBB", "EQUITY", "0.20"), _row("AAA", "EQUITY", "0.20"), _row("CCC", "DEBT", "0.80")]
    query = ScreenQuery(
        categories=("EQUITY",),
        filters=(MetricFilter("expense_ratio_pct", None, Decimal("0.3")),),
        sort_metric="expense_ratio_pct",
        sort_dir="asc",
    )
    page = screen(rows, query)
    assert page.total == 2
    assert [row.symbol for row in page.items] == ["AAA", "BBB"]
    assert screen(rows, ScreenQuery(categories=("COMMODITY",))).total == 0
    hidden = screen([_row("OLD", "EQUITY", "0.1", status="delisted")], ScreenQuery())
    assert hidden.total == 0
    with pytest.raises(UnknownMetric):
        screen(rows, ScreenQuery(filters=(MetricFilter("not_a_metric", None, Decimal(1)),)))
    with pytest.raises(InvalidQuery):
        screen(rows, ScreenQuery(page_size=500))


def test_migration_declares_the_universe_tables() -> None:
    text = (ROOT / "app/adapters/db/migrations/versions/0002_etf_universe.py").read_text(encoding="utf-8")
    for name in (
        "CREATE TABLE etfs",
        "CREATE TABLE etf_daily_bars",
        "CREATE TABLE etf_inav",
        "CREATE TABLE etf_fundamentals",
        "CREATE TABLE indices",
        "CREATE TABLE index_daily",
        "CREATE TABLE etf_metric_snapshots",
        "CREATE TABLE saved_screens",
        "CREATE TABLE ingest_runs",
        "CREATE TABLE basket_draft",
        "CREATE MATERIALIZED VIEW etf_metrics_latest",
    ):
        assert name in text


async def test_failed_ingest_keeps_previous_rows_and_alerts(monkeypatch) -> None:
    repo = MemoryEtfRepo()
    clock = FakeClock(datetime(2026, 11, 10, 9, 0, tzinfo=UTC))
    notifier = RecordingNotifier()
    listing = _listing("SMALLCAP", "INF000000001", "Small", "Nifty Smallcap 250")
    bar = DailyBar(
        "SMALLCAP",
        date(2026, 11, 10),
        Decimal("100"),
        Decimal("101"),
        Decimal("99"),
        Decimal("100"),
        10,
        Decimal("1000"),
        "INF000000001",
        "EQ",
        "nse_bhavcopy",
    )
    await apply_batch(repo, IngestBatch([listing], [bar], [], [], [], []))
    cfg = AppConfig()
    cfg.screener.data_dir = "incoming"

    def boom(_path: Path) -> None:
        raise RuntimeError("nse down")

    monkeypatch.setattr("app.application.etf.jobs.load_directory", boom)
    with pytest.raises(RuntimeError):
        await run_eod(repo, clock=clock, cfg=cfg, notifier=notifier, config_dir="config")
    assert (await repo.list_etfs())[0].symbol == "SMALLCAP"
    assert (await repo.bars_for("SMALLCAP"))[0].close == Decimal("100")
    assert (await repo.ingest_runs())[0].status == "failed"
    assert notifier.messages


async def test_ingest_sets_category_nav_and_delists_missing_names() -> None:
    repo = MemoryEtfRepo()
    first = _listing("SMALLCAP", "INF000000001", "Small ETF", "Nifty Smallcap 250")
    second = EtfListing("NIFTY", "INF000000002", "Nifty ETF", date(2002, 1, 8), "Nifty 50", "EQUITY", "nse")
    await apply_batch(repo, IngestBatch([first, second], [], [], [], [], []))
    nav = NavRecord(
        "1", "INF000000001", "Small ETF", None, None, "AMC", Decimal("101.5"), date(2026, 11, 10), "amfi_nav"
    )
    await apply_batch(repo, IngestBatch([first], [], [nav], [], [], []))
    rows = {row.symbol: row for row in await repo.list_etfs()}
    assert rows["SMALLCAP"].category == "EQUITY"
    assert rows["SMALLCAP"].amc == "AMC"
    assert rows["NIFTY"].status == "delisted"
    assert (await repo.latest_navs())["SMALLCAP"].inav == Decimal("101.5")


async def test_compute_and_screen_use_decimal_metrics() -> None:
    repo = MemoryEtfRepo()
    listing = _listing("SMALLCAP", "INF000000001", "Small ETF", "Nifty Smallcap 250")
    await apply_batch(repo, IngestBatch([listing], [], [], [], [], []))
    await repo.upsert_bars([_bar(date(2026, 11, 9), "100", "1000"), _bar(date(2026, 11, 10), "110", "1100")])
    count = await compute_all(
        repo,
        risk_free_annual=Decimal("0.065"),
        trading_days_per_year=252,
        benchmark_name="Nifty 50",
        today=date(2026, 11, 10),
    )
    assert count == 1
    _as_of, metrics = (await repo.latest_snapshots())["SMALLCAP"]
    assert metrics["return_1d"]["value"] == "10.000000"
    assert metrics["return_1y"]["reason"] == "insufficient_history"
    payload = run_screen(
        await repo.list_etfs(),
        await repo.latest_snapshots(),
        {"categories": ["EQUITY"]},
        liquidity_floor=Decimal("10000000"),
        runs=[],
        now=datetime(2026, 11, 10, tzinfo=UTC),
        stale_after_hours=36,
    )
    assert payload["total"] == 1
    assert payload["stale"] is True
    with pytest.raises(TooManySymbols):
        compare_rows(
            await repo.list_etfs(),
            await repo.latest_snapshots(),
            ["A", "B", "C", "D", "E"],
            limit=4,
            liquidity_floor=Decimal(1),
        )


async def test_presets_cannot_be_deleted_and_basket_weight_is_zero() -> None:
    repo = MemoryEtfRepo()
    names = [screen.name for screen in await repo.screens()]
    assert names == ["Low-cost index", "Liquid smallcap", "Liquid midcap", "Low tracking error"]
    assert await repo.delete_screen(1) == "preset"
    await repo.upsert_etfs([_etf("SMALLCAP")[0]])
    await repo.add_basket("SMALLCAP", datetime(2026, 11, 10, tzinfo=UTC))
    legs = await repo.basket_legs()
    assert legs[0].target_weight == Decimal(0)
    await repo.add_basket("SMALLCAP", datetime(2026, 11, 11, tzinfo=UTC))
    assert len(await repo.basket_legs()) == 1


def test_saved_files_load_without_the_network(tmp_path: Path) -> None:
    (tmp_path / "etf_list.csv").write_text(
        "Symbol,SecurityName,DateofListing,ISINNumber,ETF Underlying,Underlying Key\n"
        "NIFTYBEES,Nippon,08-Jan-02,INF204KB14I2,EQUITY,Nifty 50\n",
        encoding="utf-8",
    )
    batch = load_directory(tmp_path)
    assert batch.listings[0].symbol == "NIFTYBEES"
    assert batch.listings[0].listing_date == date(2002, 1, 8)


def test_pg_repository_imports() -> None:
    from app.adapters.db.etf_repo import PgEtfRepo

    assert PgEtfRepo.__name__ == "PgEtfRepo"
