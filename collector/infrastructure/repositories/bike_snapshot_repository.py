import json
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from collector.domain.dtos import BikeSnapshotRecord
from collector.domain.protocols import BikeSnapshotRepositoryProtocol
from collector.infrastructure.models import BikeSnapshot
from collector.infrastructure.repositories.batching import batched


class SqlAlchemyBikeSnapshotRepository(BikeSnapshotRepositoryProtocol):
    def __init__(self, session: AsyncSession):
        self._session = session

    async def upsert_many(self, rows: Sequence[BikeSnapshotRecord]) -> int:
        if not rows:
            return 0

        payload = []
        for row in rows:
            item = dict(row.__dict__)
            if item.get("raw_payload") is not None:
                item["raw_payload"] = json.dumps(item["raw_payload"], ensure_ascii=True)
            payload.append(item)

        total = 0
        for chunk in batched(payload):
            chunk_stmt = insert(BikeSnapshot).values(list(chunk))
            chunk_stmt = chunk_stmt.on_conflict_do_update(
                constraint="uq_bike_snapshots_city_station_time",
                set_={
                    "city_raw": chunk_stmt.excluded.city_raw,
                    "network": chunk_stmt.excluded.network,
                    "station_id": chunk_stmt.excluded.station_id,
                    "station_name": chunk_stmt.excluded.station_name,
                    "latitude": chunk_stmt.excluded.latitude,
                    "longitude": chunk_stmt.excluded.longitude,
                    "snapshot_hour": chunk_stmt.excluded.snapshot_hour,
                    "free_bikes": chunk_stmt.excluded.free_bikes,
                    "empty_slots": chunk_stmt.excluded.empty_slots,
                    "capacity": chunk_stmt.excluded.capacity,
                    "occupancy": chunk_stmt.excluded.occupancy,
                    "collected_at": chunk_stmt.excluded.collected_at,
                    "raw_payload": chunk_stmt.excluded.raw_payload,
                },
            )
            await self._session.execute(chunk_stmt)
            total += len(chunk)
        return total

    async def get_latest_snapshot_time(self, city: str) -> datetime | None:
        stmt = (
            select(BikeSnapshot.snapshot_time)
            .where(BikeSnapshot.city == city)
            .order_by(BikeSnapshot.snapshot_time.desc())
            .limit(1)
        )
        return await self._session.scalar(stmt)
