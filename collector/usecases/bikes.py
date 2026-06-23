import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo

from collector.core.settings import CITIES, settings
from collector.domain.protocols import BikeNetworkGatewayProtocol, BikeSnapshotRepositoryProtocol


class CollectBikeSnapshotsUseCase:
    def __init__(self, bike_gateway: BikeNetworkGatewayProtocol, bike_repository: BikeSnapshotRepositoryProtocol):
        self.bike_gateway = bike_gateway
        self.bike_repository = bike_repository

    async def execute(self, collected_at: datetime | None = None) -> int:
        now = collected_at or datetime.now(ZoneInfo("UTC"))
        total_added = 0
        for index, city in enumerate(CITIES):
            if index > 0:
                await asyncio.sleep(settings.request_delay_seconds)
            rows = await self.bike_gateway.fetch_snapshots(city, now)
            total_added += await self.bike_repository.upsert_many(rows)
        return total_added
