from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import logging

from collector.domain.protocols import BikeWeatherHourlyRepositoryProtocol

logger = logging.getLogger(__name__)

AGGREGATE_LOOKBACK_HOURS = 72


class AggregateBikeWeatherUseCase:
    def __init__(self, bike_weather_repository: BikeWeatherHourlyRepositoryProtocol):
        self.bike_weather_repository = bike_weather_repository

    async def execute(self, since: datetime | None = None) -> int:
        if since is None:
            since = datetime.now(ZoneInfo("UTC")) - timedelta(hours=AGGREGATE_LOOKBACK_HOURS)
        logger.info("Aggregate: building hourly bike+weather rows since %s", since.isoformat())
        rows = await self.bike_weather_repository.build_hourly_rows(since=since)
        logger.info("Aggregate: built %s hourly rows, upserting", len(rows))
        upserted = await self.bike_weather_repository.upsert_many(rows)
        logger.info("Aggregate: upserted %s rows", upserted)
        return upserted
