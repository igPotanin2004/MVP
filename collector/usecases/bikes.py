import asyncio
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from collector.core.settings import CITIES, settings
from collector.domain.protocols import BikeNetworkGatewayProtocol, BikeSnapshotRepositoryProtocol

logger = logging.getLogger(__name__)


class CollectBikeSnapshotsUseCase:
    def __init__(self, bike_gateway: BikeNetworkGatewayProtocol, bike_repository: BikeSnapshotRepositoryProtocol):
        self.bike_gateway = bike_gateway
        self.bike_repository = bike_repository

    async def execute(self, collected_at: datetime | None = None) -> int:
        now = collected_at or datetime.now(ZoneInfo("UTC"))
        total_added = 0
        for index, city in enumerate(CITIES):
            if index > 0:
                logger.info(
                    "Bikes %s: waiting %ss before request (rate limit)",
                    city.name,
                    settings.request_delay_seconds,
                )
                await asyncio.sleep(settings.request_delay_seconds)
            logger.info("Bikes %s: fetching snapshots (network=%s)", city.name, city.network)
            rows = await self.bike_gateway.fetch_snapshots(city, now)
            added = await self.bike_repository.upsert_many(rows)
            total_added += added
            logger.info("Bikes %s: parsed %s snapshots, upserted %s rows", city.name, len(rows), added)
        logger.info("Bikes: total %s rows upserted across %s cities", total_added, len(CITIES))
        return total_added
