from datetime import datetime
from zoneinfo import ZoneInfo

from collector.core.settings import CITIES, settings
from collector.domain.protocols import WeatherGatewayProtocol, WeatherRepositoryProtocol


def _hour_start(cutoff: datetime) -> datetime:
    return cutoff.replace(minute=0, second=0, microsecond=0)


def _archive_caught_up(last_observed_at: datetime, now_local: datetime) -> bool:
    end_of_day = datetime(
        now_local.year,
        now_local.month,
        now_local.day,
        23,
        0,
        tzinfo=now_local.tzinfo,
    )
    return last_observed_at.date() == now_local.date() and last_observed_at >= end_of_day


class BackfillWeatherUseCase:
    def __init__(self, weather_gateway: WeatherGatewayProtocol, weather_repository: WeatherRepositoryProtocol):
        self.weather_gateway = weather_gateway
        self.weather_repository = weather_repository

    async def execute(self, collected_at: datetime | None = None) -> int:
        now = collected_at or datetime.now(ZoneInfo("UTC"))
        total_added = 0
        for city in CITIES:
            cutoff = self.weather_gateway.backfill_cutoff(city.timezone, now)
            now_local = now.astimezone(ZoneInfo(city.timezone))
            rows = await self.weather_gateway.fetch_archive(
                city=city,
                start_date=cutoff.date(),
                end_date=now_local.date(),
                collected_at=now,
                min_observed_at=_hour_start(cutoff),
            )
            total_added += await self.weather_repository.upsert_many(rows)
        return total_added


class CollectWeatherUseCase:
    def __init__(self, weather_gateway: WeatherGatewayProtocol, weather_repository: WeatherRepositoryProtocol):
        self.weather_gateway = weather_gateway
        self.weather_repository = weather_repository

    async def execute(self, collected_at: datetime | None = None) -> int:
        now = collected_at or datetime.now(ZoneInfo("UTC"))
        total_added = 0
        for city in CITIES:
            last_observed_at = await self.weather_repository.get_last_observed_at(city.name)
            if last_observed_at is None:
                cutoff = self.weather_gateway.backfill_cutoff(city.timezone, now)
                now_local = now.astimezone(ZoneInfo(city.timezone))
                rows = await self.weather_gateway.fetch_archive(
                    city=city,
                    start_date=cutoff.date(),
                    end_date=now_local.date(),
                    collected_at=now,
                    min_observed_at=_hour_start(cutoff),
                )
                total_added += await self.weather_repository.upsert_many(rows)
                continue

            now_local = now.astimezone(ZoneInfo(city.timezone))
            last_local = last_observed_at.astimezone(ZoneInfo(city.timezone))
            start_date = last_local.date()
            end_date = now_local.date()
            rows: list = []
            if start_date <= end_date:
                rows = await self.weather_gateway.fetch_archive(
                    city=city,
                    start_date=start_date,
                    end_date=end_date,
                    collected_at=now,
                    min_observed_at=last_observed_at,
                )
                rows = [row for row in rows if row.observed_at > last_observed_at]
            if not rows and not _archive_caught_up(last_observed_at, now_local):
                rows = await self.weather_gateway.fetch_forecast(
                    city=city,
                    past_days=2,
                    collected_at=now,
                    min_observed_at=last_observed_at,
                )
                rows = [row for row in rows if row.observed_at > last_observed_at]
            total_added += await self.weather_repository.upsert_many(rows)
        return total_added
