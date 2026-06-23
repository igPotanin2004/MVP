import json
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from collector.domain.dtos import BikeSnapshotRecord
from collector.domain.protocols import BikeSnapshotRepositoryProtocol
from collector.infrastructure.models import BikeSnapshot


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

        stmt = insert(BikeSnapshot).values(payload)
        stmt = stmt.on_conflict_do_update(
            constraint="uq_bike_snapshots_city_station_time",
            set_={
                "city_raw": stmt.excluded.city_raw,
                "network": stmt.excluded.network,
                "station_id": stmt.excluded.station_id,
                "station_name": stmt.excluded.station_name,
                "latitude": stmt.excluded.latitude,
                "longitude": stmt.excluded.longitude,
                "snapshot_hour": stmt.excluded.snapshot_hour,
                "free_bikes": stmt.excluded.free_bikes,
                "empty_slots": stmt.excluded.empty_slots,
                "capacity": stmt.excluded.capacity,
                "occupancy": stmt.excluded.occupancy,
                "collected_at": stmt.excluded.collected_at,
                "raw_payload": stmt.excluded.raw_payload,
            },
        )
        await self._session.execute(stmt)
        return len(rows)

    async def get_latest_snapshot_time(self, city: str) -> datetime | None:
        stmt = (
            select(BikeSnapshot.snapshot_time)
            .where(BikeSnapshot.city == city)
            .order_by(BikeSnapshot.snapshot_time.desc())
            .limit(1)
        )
        return await self._session.scalar(stmt)
