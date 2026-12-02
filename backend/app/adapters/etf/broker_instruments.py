"""Dhan scrip master. Keeps NSE cash equities (series EQ), which is where ETFs are listed."""

from __future__ import annotations

import csv
from io import StringIO

from app.domain.etf.models import BrokerInstrument

_SOURCE = "dhan_scrip_master"


def parse_nse_equities(text: str) -> list[BrokerInstrument]:
    rows: list[BrokerInstrument] = []
    for raw in csv.DictReader(StringIO(text.lstrip("\ufeff"))):
        exchange = _cell(raw, "SEM_EXM_EXCH_ID")
        series = _cell(raw, "SEM_SERIES")
        symbol = _cell(raw, "SEM_TRADING_SYMBOL")
        if exchange != "NSE" or series != "EQ" or not symbol:
            continue
        name = _cell(raw, "SEM_CUSTOM_SYMBOL") or _cell(raw, "SM_SYMBOL_NAME")
        rows.append(
            BrokerInstrument(
                symbol=symbol,
                exchange=exchange,
                series=series,
                instrument_type=_cell(raw, "SEM_EXCH_INSTRUMENT_TYPE"),
                name=name,
                source=_SOURCE,
            )
        )
    return rows


def _cell(row: dict[str, str | None], name: str) -> str:
    value = row.get(name)
    return "" if value is None else value.strip()
