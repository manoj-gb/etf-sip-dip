"""Read a saved market file. Empty or missing paths stay unset. No network call."""

from __future__ import annotations

import csv
from datetime import date
from decimal import Decimal
from pathlib import Path


def resolve_file(config_dir: str, raw: str) -> Path | None:
    if not raw:
        return None
    path = Path(raw)
    if not path.is_absolute():
        path = Path(config_dir) / path
    return path


def read_close_series(path: Path | None) -> list[tuple[date, Decimal]] | None:
    rows = _rows(path)
    if rows is None:
        return None
    return [(date.fromisoformat(row["date"]), Decimal(row["close"])) for row in rows]


def read_flow_series(path: Path | None) -> list[tuple[date, Decimal, Decimal]] | None:
    rows = _rows(path)
    if rows is None:
        return None
    return [
        (date.fromisoformat(row["date"]), Decimal(row["fii_net_inr"]), Decimal(row["dii_net_inr"]))
        for row in rows
    ]


def _rows(path: Path | None) -> list[dict[str, str]] | None:
    if path is None or not path.is_file():
        return None
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))
