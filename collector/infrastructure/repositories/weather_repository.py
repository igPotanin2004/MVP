from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from collector.domain.dtos import WeatherRecord
from collector.domain.protocols import WeatherRepositoryProtocol
from collector.infrastructure.models import WeatherHourly
from collector.infrastructure.repositories.batching import batched


class SqlAlchemyWeatherRepository(WeatherRepositoryProtocol):
    def __init__(self, session: AsyncSession):
        self._session = session

    async def upsert_many(self, rows: Sequence[WeatherRecord]) -> int:
        if not rows:
            return 0

        payload = [row.__dict__ for row in rows]
        total = 0
        for chunk in batched(payload):
            stmt = insert(WeatherHourly).values(list(chunk))
            stmt = stmt.on_conflict_do_update(
                constraint="uq_weather_hourly_city_observed_at",
                set_={
                    "temperature_c": stmt.excluded.temperature_c,
                    "humidity_pct": stmt.excluded.humidity_pct,
                    "precipitation_mm": stmt.excluded.precipitation_mm,
                    "wind_speed_ms": stmt.excluded.wind_speed_ms,
                    "pressure_hpa": stmt.excluded.pressure_hpa,
                    "source": stmt.excluded.source,
                    "collected_at": stmt.excluded.collected_at,
                },
            )
            await self._session.execute(stmt)
            total += len(chunk)
        return total

    async def get_last_observed_at(self, city: str) -> datetime | None:
        stmt = (
            select(WeatherHourly.observed_at)
            .where(WeatherHourly.city == city)
            .order_by(WeatherHourly.observed_at.desc())
            .limit(1)
        )
        return await self._session.scalar(stmt)
