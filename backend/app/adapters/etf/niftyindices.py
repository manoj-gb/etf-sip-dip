"""Nifty index history parsers.

niftyindices.com terms of use clause 12 prohibit systematic or automated data
collection without express written consent. These functions read a saved TRI
response or a CSV. They do not call the site.
"""

from __future__ import annotations

import csv
import json
from decimal import Decimal
from io import StringIO

from app.adapters.etf.dates import parse_date
from app.domain.etf.models import IndexPoint

_SOURCE = "niftyindices"


def parse_tri_payload(text: str) -> list[IndexPoint]:
    body = json.loads(text)
    encoded = body["d"]
    records = json.loads(encoded) if isinstance(encoded, str) else encoded
    rows: list[IndexPoint] = []
    for item in records:
        tri = _decimal(item.get("TotalReturnsIndex"))
        traded_on = str(item.get("Date", "")).strip()
        if tri is None or not traded_on:
            continue
        rows.append(
            IndexPoint(
                name=str(item.get("Index Name", "")).strip(),
                trading_date=parse_date(traded_on),
                close=None,
                tri_close=tri,
                source=_SOURCE,
            )
        )
    rows.sort(key=lambda row: row.trading_date)
    return rows


def parse_index_csv(text: str, *, name: str) -> list[IndexPoint]:
    rows: list[IndexPoint] = []
    for raw in csv.DictReader(StringIO(text.lstrip("\ufeff"))):
        traded_on = (raw.get("Date") or "").strip()
        close = _decimal(raw.get("Close"))
        tri = _decimal(raw.get("TotalReturnsIndex"))
        if not traded_on or (close is None and tri is None):
            continue
        row_name = (raw.get("Name") or "").strip() or name
        rows.append(
            IndexPoint(
                name=row_name,
                trading_date=parse_date(traded_on),
                close=close,
                tri_close=tri,
                source=_SOURCE,
            )
        )
    rows.sort(key=lambda row: row.trading_date)
    return rows


def _decimal(value: object) -> Decimal | None:
    if value is None:
        return None
    text = str(value).strip().replace(",", "")
    if text == "" or text == "-":
        return None
    return Decimal(text)
