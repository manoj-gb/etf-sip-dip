"""NSE equity ETF list (`eq_etfseclist.csv`)."""

from __future__ import annotations

import csv
from io import StringIO

from app.adapters.etf.dates import parse_date
from app.domain.etf.models import EtfListing

_SOURCE = "nse_etf_list"


def parse_etf_list(text: str) -> list[EtfListing]:
    rows: list[EtfListing] = []
    for raw in csv.DictReader(StringIO(text.lstrip("\ufeff"))):
        symbol = _cell(raw, "Symbol")
        isin = _cell(raw, "ISINNumber")
        if not symbol or not isin:
            continue
        listed = _cell(raw, "DateofListing")
        rows.append(
            EtfListing(
                symbol=symbol,
                isin=isin,
                name=_cell(raw, "SecurityName"),
                listing_date=parse_date(listed) if listed else None,
                underlying_index=_cell(raw, "Underlying Key"),
                asset_class=_cell(raw, "ETF Underlying"),
                source=_SOURCE,
            )
        )
    return rows


def _cell(row: dict[str, str | None], name: str) -> str:
    value = row.get(name)
    return "" if value is None else value.strip()
