from datetime import datetime
from zoneinfo import ZoneInfo

from collector.usecases.aggregate import AggregateBikeWeatherUseCase
from collector.usecases.bikes import CollectBikeSnapshotsUseCase
from collector.usecases.weather import CollectWeatherUseCase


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
        weather_added = await self.collect_weather_use_case.execute(now)
        bike_added = await self.collect_bikes_use_case.execute(now)
        merged_added = await self.aggregate_use_case.execute()
        return {
            "weather_rows": weather_added,
            "bike_rows": bike_added,
            "merged_rows": merged_added,
        }
