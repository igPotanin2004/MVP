from datetime import datetime
from zoneinfo import ZoneInfo

import logging

from collector.core.settings import CITIES
from collector.usecases.aggregate import AggregateBikeWeatherUseCase
from collector.usecases.bikes import CollectBikeSnapshotsUseCase
from collector.usecases.weather import CollectWeatherUseCase

logger = logging.getLogger(__name__)


class RunCollectionCycleUseCase:
    def __init__(
        self,
        collect_weather_use_case: CollectWeatherUseCase,
        collect_bikes_use_case: CollectBikeSnapshotsUseCase,
        aggregate_use_case: AggregateBikeWeatherUseCase,
    ):
        self.collect_weather_use_case = collect_weather_use_case
        self.collect_bikes_use_case = collect_bikes_use_case
        self.aggregate_use_case = aggregate_use_case

    async def execute(self, collected_at: datetime | None = None) -> dict[str, int]:
        now = collected_at or datetime.now(ZoneInfo("UTC"))
        logger.info("Collect cycle started at %s", now.isoformat())

        logger.info("Collect cycle: fetching weather for %s cities", len(CITIES))
        weather_added = await self.collect_weather_use_case.execute(now)
        logger.info("Collect cycle: weather done, %s rows upserted", weather_added)

        logger.info("Collect cycle: fetching bike snapshots for %s cities", len(CITIES))
        bike_added = await self.collect_bikes_use_case.execute(now)
        logger.info("Collect cycle: bikes done, %s rows upserted", bike_added)

        logger.info("Collect cycle: aggregating hourly bike+weather")
        merged_added = await self.aggregate_use_case.execute()
        logger.info(
            "Collect cycle finished: weather_rows=%s bike_rows=%s merged_rows=%s",
            weather_added,
            bike_added,
            merged_added,
        )
        return {
            "weather_rows": weather_added,
            "bike_rows": bike_added,
            "merged_rows": merged_added,
        }
