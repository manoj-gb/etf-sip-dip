"""Build one metric snapshot per ETF from stored bars, NAV, and index history."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from app.domain.etf.metrics import (
    MetricValue,
    beta,
    jensen_alpha,
    metric_snapshot,
    tracking_difference,
    tracking_error,
)
from app.domain.etf.stored import StoredBar, StoredIndexPoint


def pack(metric: MetricValue, as_of: date | None, source: str) -> dict:
    return {
        "value": None if metric.value is None else format(metric.value, "f"),
        "unit": metric.unit,
        "reason": metric.reason,
        "as_of": None if as_of is None else as_of.isoformat(),
        "source": source,
    }


def compute_symbol(
    bars: list[StoredBar],
    *,
    benchmark: list[StoredIndexPoint],
    index_tri: list[StoredIndexPoint] | None,
    nav: Decimal | None,
    nav_date: date | None,
    nav_source: str | None,
    aum: Decimal | None,
    aum_date: date | None,
    expense: Decimal | None,
    expense_date: date | None,
    fundamental_source: str | None,
    risk_free_annual: Decimal,
    trading_days_per_year: int,
    today: date,
    dip_frequency_method: str = "close_vs_prev_close",
) -> tuple[date, dict]:
    ordered = sorted(bars, key=lambda bar: bar.trading_date)
    closes = [bar.adj_close for bar in ordered]
    traded = [bar.traded_value for bar in ordered]
    as_of = ordered[-1].trading_date if ordered else today
    price_source = ordered[-1].source if ordered else "nse_bhavcopy"
    ltp = closes[-1] if closes else None
    snapshot = metric_snapshot(
        closes,
        traded_values=traded or None,
        ltp=ltp,
        inav=nav,
        aum_inr=aum,
        expense_ratio_pct=expense,
        risk_free_annual=risk_free_annual,
        trading_days_per_year=trading_days_per_year,
        dip_frequency_method=dip_frequency_method,
    )
    paired_etf, paired_bench = _align(ordered, benchmark, "tri")
    if paired_bench:
        snapshot["beta"] = beta(paired_etf, paired_bench, trading_days_per_year)
        snapshot["alpha"] = jensen_alpha(
            paired_etf,
            paired_bench,
            trading_days_per_year,
            risk_free_annual,
            trading_days_per_year=trading_days_per_year,
        )
    tri_source = index_tri if index_tri is not None else []
    paired_etf, paired_tri = _align(ordered, tri_source, "tri")
    if paired_tri:
        snapshot["tracking_error"] = tracking_error(
            paired_etf, paired_tri, trading_days_per_year, trading_days_per_year=trading_days_per_year
        )
        snapshot["tracking_diff_1y"] = tracking_difference(paired_etf, paired_tri, trading_days_per_year)
    packed = {}
    for key, metric in snapshot.items():
        metric_as_of = as_of
        source = price_source
        if key == "premium_pct":
            metric_as_of = nav_date or as_of
            source = nav_source or "missing_inav"
        if key in {"aum_inr", "expense_ratio_pct"}:
            metric_as_of = (aum_date if key == "aum_inr" else expense_date) or as_of
            source = fundamental_source or "missing_fundamentals"
        if key in {"beta", "alpha"}:
            source = "niftyindices" if paired_bench else source
        if key in {"tracking_error", "tracking_diff_1y"}:
            source = "niftyindices" if paired_tri else source
        packed[key] = pack(metric, metric_as_of, source)
    return as_of, packed


def _align(bars: list[StoredBar], points: list[StoredIndexPoint], field: str) -> tuple[list[Decimal], list[Decimal]]:
    by_date = {}
    for point in points:
        value = point.tri_close if field == "tri" else point.close
        if value is not None:
            by_date[point.trading_date] = value
    etf: list[Decimal] = []
    bench: list[Decimal] = []
    for bar in bars:
        value = by_date.get(bar.trading_date)
        if value is None:
            continue
        etf.append(bar.adj_close)
        bench.append(value)
    return etf, bench


async def compute_all(
    repo: object,
    *,
    risk_free_annual: Decimal,
    trading_days_per_year: int,
    benchmark_name: str,
    today: date,
    dip_frequency_method: str = "close_vs_prev_close",
) -> int:
    etfs = await repo.list_etfs()
    bars = await repo.all_bars()
    navs = await repo.latest_navs()
    fundamentals = await repo.latest_fundamentals()
    benchmark = await repo.index_points(benchmark_name)
    count = 0
    for etf in etfs:
        nav = navs.get(etf.symbol)
        facts = fundamentals.get(etf.symbol)
        own_index = await repo.index_points(etf.underlying_index) if etf.underlying_index else []
        as_of, metrics = compute_symbol(
            bars.get(etf.symbol, []),
            benchmark=benchmark,
            index_tri=own_index,
            nav=nav.inav if nav else None,
            nav_date=nav.trading_date if nav else None,
            nav_source=nav.source if nav else None,
            aum=facts.aum_inr if facts else None,
            aum_date=facts.as_of if facts else None,
            expense=facts.expense_ratio_pct if facts else None,
            expense_date=facts.as_of if facts else None,
            fundamental_source=facts.source if facts else None,
            risk_free_annual=risk_free_annual,
            trading_days_per_year=trading_days_per_year,
            today=today,
            dip_frequency_method=dip_frequency_method,
        )
        await repo.save_snapshot(etf.symbol, as_of, metrics)
        count += 1
    await repo.refresh_metrics_view()
    return count
