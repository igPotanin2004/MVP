from datetime import datetime

from collector.domain.protocols import BikeWeatherHourlyRepositoryProtocol


class AggregateBikeWeatherUseCase:
    def __init__(self, bike_weather_repository: BikeWeatherHourlyRepositoryProtocol):
        self.bike_weather_repository = bike_weather_repository

    async def execute(self, since: datetime | None = None) -> int:
        rows = await self.bike_weather_repository.build_hourly_rows(since=since)
        return await self.bike_weather_repository.upsert_many(rows)
