"""NSE trading holidays from the public holiday-master endpoint. Any failure raises."""

from __future__ import annotations

from datetime import date, datetime

import httpx

from app.config.models import MarketConfig

_NSE_DATE = "%d-%b-%Y"


def parse_nse_holidays(payload: object, segment: str) -> dict[date, str]:
    """`{"CM": [{"tradingDate": "26-Jan-2026", "description": "..."}]}` to {date: description}."""
    rows = payload.get(segment) if isinstance(payload, dict) else None
    if not rows:
        raise ValueError(f"NSE holiday response has no '{segment}' rows")
    found: dict[date, str] = {}
    for row in rows:
        day = datetime.strptime(row["tradingDate"], _NSE_DATE).date()
        found[day] = str(row.get("description") or "")
    return found


async def fetch_nse_holidays(market: MarketConfig, timeout_sec: float) -> dict[date, str]:
    headers = {
        "User-Agent": market.holiday_user_agent,
        "Accept": "application/json, text/plain, */*",
        "Referer": market.holiday_referer,
    }
    async with httpx.AsyncClient(headers=headers, timeout=timeout_sec, follow_redirects=True) as client:
        response = await client.get(market.holiday_url)
        response.raise_for_status()
        return parse_nse_holidays(response.json(), market.holiday_segment)
