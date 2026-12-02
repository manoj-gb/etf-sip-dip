"""Date parsing for NSE, AMFI, and index files. Month names are mapped so Windows locales do not matter."""

from __future__ import annotations

from datetime import date

_MONTHS = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}


def parse_date(value: str) -> date:
    text = value.strip()
    if len(text) >= 10 and text[4] == "-" and text[7] == "-":
        return date.fromisoformat(text[:10])
    parts = text.replace("-", " ").split()
    if len(parts) != 3:
        raise ValueError(f"unrecognised date {value!r}")
    day = int(parts[0])
    month = _MONTHS[parts[1][:3].lower()]
    year = int(parts[2])
    if year < 100:
        year += 2000 if year < 69 else 1900
    return date(year, month, day)
