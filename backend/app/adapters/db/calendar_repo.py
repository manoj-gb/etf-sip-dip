"""Holidays in app.trading_calendar. Rows from NSE carry source 'nse'; 'override' rows are never touched."""

from __future__ import annotations

from datetime import date

from sqlalchemy import text


class PgCalendarRepo:
    def __init__(self, session_factory: object) -> None:
        self._sf = session_factory

    async def load(self) -> tuple[set[date], set[int]]:
        async with self._sf() as session:
            rows = (
                await session.execute(text("SELECT date, source::text FROM trading_calendar WHERE NOT is_trading_day"))
            ).all()
        holidays = {row[0] for row in rows}
        synced_years = {row[0].year for row in rows if row[1] == "nse"}
        return holidays, synced_years

    async def replace(self, holidays: dict[date, str]) -> None:
        years = sorted({day.year for day in holidays})
        async with self._sf() as session:
            await session.execute(
                text(
                    "DELETE FROM trading_calendar WHERE source = 'nse' "
                    "AND date_part('year', date)::int = ANY(:years)"
                ),
                {"years": years},
            )
            for day, note in holidays.items():
                await session.execute(
                    text(
                        "INSERT INTO trading_calendar (date, is_trading_day, note, source) "
                        "VALUES (:day, false, :note, 'nse') ON CONFLICT (date) DO NOTHING"
                    ),
                    {"day": day, "note": note},
                )
            await session.commit()
