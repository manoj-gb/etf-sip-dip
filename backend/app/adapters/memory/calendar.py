"""In-memory holiday store for tests and storage=memory."""

from __future__ import annotations

from datetime import date


class MemoryCalendarRepo:
    def __init__(self) -> None:
        self._rows: dict[date, str] = {}

    async def load(self) -> tuple[set[date], set[int]]:
        return set(self._rows), {day.year for day in self._rows}

    async def replace(self, holidays: dict[date, str]) -> None:
        years = {day.year for day in holidays}
        self._rows = {day: note for day, note in self._rows.items() if day.year not in years}
        self._rows.update(holidays)
