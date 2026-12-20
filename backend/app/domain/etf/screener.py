"""Filter, sort, and page screener rows. Metric names come from the registry."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.domain.etf.fuzzy import fuzzy_contains
from app.domain.etf.registry import BY_KEY


class UnknownMetric(ValueError):
    def __init__(self, metric: str) -> None:
        self.metric = metric
        super().__init__(metric)


class InvalidQuery(ValueError):
    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


@dataclass(frozen=True)
class MetricFilter:
    metric: str
    minimum: Decimal | None
    maximum: Decimal | None


@dataclass(frozen=True)
class ScreenQuery:
    categories: tuple[str, ...] = ()
    filters: tuple[MetricFilter, ...] = ()
    search: str = ""
    include_inactive: bool = False
    sort_metric: str | None = None
    sort_dir: str = "desc"
    page: int = 1
    page_size: int = 50


@dataclass(frozen=True)
class ScreenRow:
    symbol: str
    name: str
    category: str
    status: str
    isin: str
    amc: str
    underlying_index: str
    metrics: dict[str, dict]
    liquidity_warning: bool = False


@dataclass(frozen=True)
class ScreenPage:
    total: int
    items: tuple[ScreenRow, ...]


def validate_query(query: ScreenQuery, *, page_size_cap: int = 250) -> None:
    if query.page < 1:
        raise InvalidQuery("page")
    if query.page_size < 1 or query.page_size > page_size_cap:
        raise InvalidQuery("page_size")
    if query.sort_dir not in {"asc", "desc"}:
        raise InvalidQuery("sort")
    for item in query.filters:
        if item.metric not in BY_KEY:
            raise UnknownMetric(item.metric)
    if query.sort_metric is not None and query.sort_metric not in BY_KEY:
        raise UnknownMetric(query.sort_metric)


def screen(rows: list[ScreenRow], query: ScreenQuery) -> ScreenPage:
    validate_query(query)
    matched = [row for row in rows if _matches(row, query)]
    matched.sort(key=lambda row: _sort_key(row, query))
    start = (query.page - 1) * query.page_size
    page = matched[start : start + query.page_size]
    return ScreenPage(total=len(matched), items=tuple(page))


def _matches(row: ScreenRow, query: ScreenQuery) -> bool:
    if row.status != "active" and not query.include_inactive:
        return False
    if query.categories and row.category not in query.categories:
        return False
    if query.search:
        haystack = " ".join((row.symbol, row.name, row.category, row.underlying_index))
        if not fuzzy_contains(haystack, query.search):
            return False
    for item in query.filters:
        value = _decimal(row.metrics.get(item.metric))
        if value is None:
            return False
        if item.minimum is not None and value < item.minimum:
            return False
        if item.maximum is not None and value > item.maximum:
            return False
    return True


def _sort_key(row: ScreenRow, query: ScreenQuery) -> tuple:
    symbol = row.symbol
    if query.sort_metric is None:
        return (symbol,)
    value = _decimal(row.metrics.get(query.sort_metric))
    if value is None:
        return (1, Decimal(0), symbol)
    ordered = value if query.sort_dir == "asc" else -value
    return (0, ordered, symbol)


def _decimal(payload: dict | None) -> Decimal | None:
    if not payload or payload.get("value") is None:
        return None
    return Decimal(str(payload["value"]))
