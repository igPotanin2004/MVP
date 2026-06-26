from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import and_, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from collector.domain.dtos import BikeWeatherHourlyRecord
from collector.domain.protocols import BikeWeatherHourlyRepositoryProtocol
from collector.infrastructure.models import BikeSnapshot, BikeWeatherHourly, WeatherHourly
from collector.infrastructure.repositories.batching import batched


class SqlAlchemyBikeWeatherHourlyRepository(BikeWeatherHourlyRepositoryProtocol):
    def __init__(self, session: AsyncSession):
        self._session = session

    async def upsert_many(self, rows: Sequence[BikeWeatherHourlyRecord]) -> int:
        if not rows:
            return 0

        total = 0
        payload = [row.__dict__ for row in rows]
        for chunk in batched(payload):
            stmt = insert(BikeWeatherHourly).values(list(chunk))
            stmt = stmt.on_conflict_do_update(
                constraint="uq_bike_weather_hourly_city_station_hour",
                set_={
                    "station_name": stmt.excluded.station_name,
                    "network": stmt.excluded.network,
                    "latitude": stmt.excluded.latitude,
                    "longitude": stmt.excluded.longitude,
                    "snapshots_in_hour": stmt.excluded.snapshots_in_hour,
                    "avg_free_bikes": stmt.excluded.avg_free_bikes,
                    "avg_empty_slots": stmt.excluded.avg_empty_slots,
                    "avg_capacity": stmt.excluded.avg_capacity,
                    "avg_occupancy": stmt.excluded.avg_occupancy,
                    "min_free_bikes": stmt.excluded.min_free_bikes,
                    "max_free_bikes": stmt.excluded.max_free_bikes,
                    "temperature_c": stmt.excluded.temperature_c,
                    "humidity_pct": stmt.excluded.humidity_pct,
                    "precipitation_mm": stmt.excluded.precipitation_mm,
                    "wind_speed_ms": stmt.excluded.wind_speed_ms,
                    "pressure_hpa": stmt.excluded.pressure_hpa,
                    "weather_source": stmt.excluded.weather_source,
                    "bike_last_collected_at": stmt.excluded.bike_last_collected_at,
                    "weather_collected_at": stmt.excluded.weather_collected_at,
                },
            )
            await self._session.execute(stmt)
            total += len(chunk)
        return total

    async def build_hourly_rows(self, since: datetime | None = None) -> list[BikeWeatherHourlyRecord]:
        bike_filters = []
        weather_filters = []
        if since is not None:
            bike_filters.append(BikeSnapshot.snapshot_hour >= since)
            weather_filters.append(WeatherHourly.observed_at >= since)

        bike_hourly = (
            select(
                BikeSnapshot.city.label("city"),
                BikeSnapshot.station_key.label("station_key"),
                func.max(BikeSnapshot.station_name).label("station_name"),
                func.max(BikeSnapshot.network).label("network"),
                func.max(BikeSnapshot.latitude).label("latitude"),
                func.max(BikeSnapshot.longitude).label("longitude"),
                BikeSnapshot.snapshot_hour.label("snapshot_hour"),
                func.count(BikeSnapshot.id).label("snapshots_in_hour"),
                func.avg(BikeSnapshot.free_bikes).label("avg_free_bikes"),
                func.avg(BikeSnapshot.empty_slots).label("avg_empty_slots"),
                func.avg(BikeSnapshot.capacity).label("avg_capacity"),
                func.avg(BikeSnapshot.occupancy).label("avg_occupancy"),
                func.min(BikeSnapshot.free_bikes).label("min_free_bikes"),
                func.max(BikeSnapshot.free_bikes).label("max_free_bikes"),
                func.max(BikeSnapshot.collected_at).label("bike_last_collected_at"),
            )
            .where(*bike_filters)
            .group_by(BikeSnapshot.city, BikeSnapshot.station_key, BikeSnapshot.snapshot_hour)
            .subquery()
        )

        weather_hourly = (
            select(
                WeatherHourly.city.label("city"),
                WeatherHourly.observed_at.label("observed_at"),
                WeatherHourly.temperature_c.label("temperature_c"),
                WeatherHourly.humidity_pct.label("humidity_pct"),
                WeatherHourly.precipitation_mm.label("precipitation_mm"),
                WeatherHourly.wind_speed_ms.label("wind_speed_ms"),
                WeatherHourly.pressure_hpa.label("pressure_hpa"),
                WeatherHourly.source.label("weather_source"),
                WeatherHourly.collected_at.label("weather_collected_at"),
            )
            .where(*weather_filters)
            .subquery()
        )

        stmt = select(
            bike_hourly.c.city,
            bike_hourly.c.station_key,
            bike_hourly.c.station_name,
            bike_hourly.c.network,
            bike_hourly.c.latitude,
            bike_hourly.c.longitude,
            bike_hourly.c.snapshot_hour,
            bike_hourly.c.snapshots_in_hour,
            bike_hourly.c.avg_free_bikes,
            bike_hourly.c.avg_empty_slots,
            bike_hourly.c.avg_capacity,
            bike_hourly.c.avg_occupancy,
            bike_hourly.c.min_free_bikes,
            bike_hourly.c.max_free_bikes,
            weather_hourly.c.temperature_c,
            weather_hourly.c.humidity_pct,
            weather_hourly.c.precipitation_mm,
            weather_hourly.c.wind_speed_ms,
            weather_hourly.c.pressure_hpa,
            weather_hourly.c.weather_source,
            bike_hourly.c.bike_last_collected_at,
            weather_hourly.c.weather_collected_at,
        ).join(
            weather_hourly,
            and_(
                bike_hourly.c.city == weather_hourly.c.city,
                bike_hourly.c.snapshot_hour == weather_hourly.c.observed_at,
            ),
        )

        result = await self._session.execute(stmt)
        return [BikeWeatherHourlyRecord(**dict(row._mapping)) for row in result]
