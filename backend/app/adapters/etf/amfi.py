"""AMFI NAVAll.txt, the TER JSON feed, and a manual AUM / expense-ratio CSV."""

from __future__ import annotations

import csv
import json
from datetime import date
from decimal import Decimal
from io import StringIO

from app.adapters.etf.dates import parse_date
from app.domain.etf.models import ExpenseRecord, FundamentalRecord, NavRecord


def parse_nav(text: str) -> list[NavRecord]:
    rows: list[NavRecord] = []
    amc: str | None = None
    for line in text.lstrip("\ufeff").splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if ";" not in stripped:
            if "Scheme" in stripped and "(" in stripped:
                continue
            amc = stripped
            continue
        parts = [part.strip() for part in stripped.split(";")]
        if not parts[0].isdigit():
            continue
        parsed = _nav_row(parts, amc)
        if parsed is not None:
            rows.append(parsed)
    return rows


def parse_ter(payload: str | bytes) -> list[ExpenseRecord]:
    text = payload.decode("utf-8-sig") if isinstance(payload, bytes) else payload
    body = json.loads(text)
    records = body.get("data", body) if isinstance(body, dict) else body
    rows: list[ExpenseRecord] = []
    for item in records:
        name = str(item.get("Scheme_Name", "")).strip()
        as_of = str(item.get("TER_Date", "")).strip()
        if not name or not as_of:
            continue
        rows.append(
            ExpenseRecord(
                scheme_name=name,
                as_of=date.fromisoformat(as_of[:10]),
                regular_ter_pct=_optional_decimal(item.get("R_TER")),
                direct_ter_pct=_optional_decimal(item.get("D_TER")),
                source="amfi_ter",
            )
        )
    return rows


def parse_fundamentals_csv(text: str) -> list[FundamentalRecord]:
    rows: list[FundamentalRecord] = []
    for raw in csv.DictReader(StringIO(text.lstrip("\ufeff"))):
        symbol = (raw.get("symbol") or "").strip()
        as_of = (raw.get("as_of") or "").strip()
        if not symbol or not as_of:
            continue
        rows.append(
            FundamentalRecord(
                symbol=symbol,
                as_of=date.fromisoformat(as_of[:10]),
                aum_inr=_optional_decimal(raw.get("aum_inr")),
                expense_ratio_pct=_optional_decimal(raw.get("expense_ratio_pct")),
                source="manual_fundamentals",
            )
        )
    return rows


def _nav_row(parts: list[str], amc: str | None) -> NavRecord | None:
    if len(parts) >= 8:
        code, isin, _reinvest, name, plan, option, nav_text, as_of = parts[:8]
    elif len(parts) >= 6:
        code, isin, _reinvest, name, nav_text, as_of = parts[:6]
        plan = None
        option = None
    else:
        return None
    nav = _optional_decimal(nav_text)
    if nav is None or nav <= 0 or not as_of:
        return None
    return NavRecord(
        scheme_code=code,
        isin=None if isin in {"", "-"} else isin,
        name=name,
        plan=plan or None,
        option=option or None,
        amc=amc,
        nav=nav,
        as_of=parse_date(as_of),
        source="amfi_nav",
    )


def _optional_decimal(value: object) -> Decimal | None:
    if value is None:
        return None
    text = str(value).strip().replace(",", "")
    if text == "" or text == "-":
        return None
    return Decimal(text)
