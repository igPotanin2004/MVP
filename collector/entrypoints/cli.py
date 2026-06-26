import asyncio
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from collector.core.settings import CITIES
from collector.infrastructure.db import get_session
from collector.infrastructure.gateways.citybikes_gateway import CityBikesGateway
from collector.infrastructure.gateways.open_meteo_gateway import OpenMeteoGateway
from collector.infrastructure.repositories.bike_snapshot_repository import SqlAlchemyBikeSnapshotRepository
from collector.infrastructure.repositories.bike_weather_hourly_repository import SqlAlchemyBikeWeatherHourlyRepository
from collector.infrastructure.repositories.weather_repository import SqlAlchemyWeatherRepository
from collector.usecases.aggregate import AggregateBikeWeatherUseCase
from collector.usecases.bikes import CollectBikeSnapshotsUseCase
from collector.usecases.run_collection_cycle import RunCollectionCycleUseCase
from collector.usecases.weather import BackfillWeatherUseCase, CollectWeatherUseCase

logger = logging.getLogger(__name__)


async def should_run_backfill() -> bool:
    async with get_session() as session:
        weather_repository = SqlAlchemyWeatherRepository(session)
        for city in CITIES:
            last_observed_at = await weather_repository.get_last_observed_at(city.name)
            if last_observed_at is not None:
                return False
    return True


async def run_backfill() -> int:
    async with get_session() as session:
        weather_gateway = OpenMeteoGateway()
        weather_repository = SqlAlchemyWeatherRepository(session)
        use_case = BackfillWeatherUseCase(weather_gateway, weather_repository)
        added = await use_case.execute(datetime.now(ZoneInfo("UTC")))
    logger.info("Backfill finished, added %s rows", added)
    return added


async def run_collect() -> dict[str, int]:
    logger.info("run_collect: opening DB session")
    async with get_session() as session:
        weather_gateway = OpenMeteoGateway()
        bike_gateway = CityBikesGateway()
        weather_repository = SqlAlchemyWeatherRepository(session)
        bike_repository = SqlAlchemyBikeSnapshotRepository(session)
        aggregate_repository = SqlAlchemyBikeWeatherHourlyRepository(session)
        use_case = RunCollectionCycleUseCase(
            collect_weather_use_case=CollectWeatherUseCase(weather_gateway, weather_repository),
            collect_bikes_use_case=CollectBikeSnapshotsUseCase(bike_gateway, bike_repository),
            aggregate_use_case=AggregateBikeWeatherUseCase(aggregate_repository),
        )
        result = await use_case.execute(datetime.now(ZoneInfo("UTC")))
    logger.info(
        "Collect finished: weather_rows=%s bike_rows=%s merged_rows=%s",
        result["weather_rows"],
        result["bike_rows"],
        result["merged_rows"],
    )
    return result


async def log_current_state() -> None:
    async with get_session() as session:
        weather_repository = SqlAlchemyWeatherRepository(session)
        bike_repository = SqlAlchemyBikeSnapshotRepository(session)
        for city in CITIES:
            weather_last = await weather_repository.get_last_observed_at(city.name)
            bike_last = await bike_repository.get_latest_snapshot_time(city.name)
            logger.info("%s weather last observed_at: %s", city.name, weather_last)
            logger.info("%s bike last snapshot_time: %s", city.name, bike_last)


async def bootstrap_and_collect() -> dict[str, int]:
    logger.info("Bootstrap: starting")
    backfill_added = 0
    if await should_run_backfill():
        logger.info("Weather tables are empty, running initial backfill")
        backfill_added = await run_backfill()
    else:
        logger.info("Weather tables already contain data, skipping backfill")

    result = await run_collect()
    result["backfill_rows"] = backfill_added
    await log_current_state()
    logger.info("Bootstrap: finished %s", result)
    return result


def run_async(coro):
    return asyncio.run(coro)
