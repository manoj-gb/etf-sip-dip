"""NSE cash bhavcopy. Accepts the UDiFF file, the legacy cm bhavcopy, and the zip NSE publishes."""

from __future__ import annotations

import csv
import zipfile
from decimal import Decimal
from io import BytesIO, StringIO

from app.adapters.etf.dates import parse_date
from app.domain.etf.models import DailyBar

_SOURCE = "nse_bhavcopy"


def parse_bhavcopy(payload: str | bytes) -> list[DailyBar]:
    return _parse_text(_text(payload))


def _text(payload: str | bytes) -> str:
    if isinstance(payload, str):
        return payload
    if payload[:2] == b"PK":
        with zipfile.ZipFile(BytesIO(payload)) as archive:
            name = next(item for item in archive.namelist() if item.lower().endswith(".csv"))
            return archive.read(name).decode("utf-8-sig")
    return payload.decode("utf-8-sig")


def _parse_text(text: str) -> list[DailyBar]:
    reader = csv.DictReader(StringIO(text.lstrip("\ufeff")))
    header = set(reader.fieldnames or [])
    if "TckrSymb" in header:
        return [bar for row in reader if (bar := _udiff(row)) is not None]
    if "SYMBOL" in header:
        return [bar for row in reader if (bar := _legacy(row)) is not None]
    raise ValueError("bhavcopy header is neither UDiFF nor legacy")


def _udiff(row: dict[str, str | None]) -> DailyBar | None:
    close = _decimal(_cell(row, "ClsPric"))
    symbol = _cell(row, "TckrSymb")
    traded_on = _cell(row, "TradDt")
    if close is None or not symbol or not traded_on:
        return None
    return DailyBar(
        symbol=symbol,
        trading_date=parse_date(traded_on),
        open=_decimal(_cell(row, "OpnPric")) or close,
        high=_decimal(_cell(row, "HghPric")) or close,
        low=_decimal(_cell(row, "LwPric")) or close,
        close=close,
        volume=_volume(_cell(row, "TtlTradgVol")),
        traded_value=_decimal(_cell(row, "TtlTrfVal")) or Decimal(0),
        isin=_cell(row, "ISIN") or None,
        series=_cell(row, "SctySrs"),
        source=_SOURCE,
    )


def _legacy(row: dict[str, str | None]) -> DailyBar | None:
    close = _decimal(_cell(row, "CLOSE"))
    symbol = _cell(row, "SYMBOL")
    traded_on = _cell(row, "TIMESTAMP")
    if close is None or not symbol or not traded_on:
        return None
    return DailyBar(
        symbol=symbol,
        trading_date=parse_date(traded_on),
        open=_decimal(_cell(row, "OPEN")) or close,
        high=_decimal(_cell(row, "HIGH")) or close,
        low=_decimal(_cell(row, "LOW")) or close,
        close=close,
        volume=_volume(_cell(row, "TOTTRDQTY")),
        traded_value=_decimal(_cell(row, "TOTTRDVAL")) or Decimal(0),
        isin=_cell(row, "ISIN") or None,
        series=_cell(row, "SERIES"),
        source=_SOURCE,
    )


def _cell(row: dict[str, str | None], name: str) -> str:
    value = row.get(name)
    return "" if value is None else value.strip()


def _decimal(value: str) -> Decimal | None:
    text = value.replace(",", "")
    if text == "" or text == "-":
        return None
    return Decimal(text)


def _volume(value: str) -> int:
    amount = _decimal(value)
    if amount is None:
        return 0
    return int(amount)
