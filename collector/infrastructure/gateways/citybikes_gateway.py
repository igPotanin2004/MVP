import logging
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import httpx

from collector.core.settings import CITYBIKES_URL, CityConfig, settings
from collector.domain.dtos import BikeSnapshotRecord
from collector.domain.protocols import BikeNetworkGatewayProtocol

logger = logging.getLogger(__name__)


def _parse_citybikes_timestamp(timestamp_raw: str) -> datetime:
    return datetime.fromisoformat(timestamp_raw.removesuffix("Z"))


class CityBikesGateway(BikeNetworkGatewayProtocol):
    async def _sleep(self, seconds: int) -> None:
        import asyncio

        await asyncio.sleep(seconds)

    async def _request_json(self, url: str) -> dict | None:
        for attempt in range(1, settings.api_retries + 1):
            logger.info(
                "CityBikes GET attempt %s/%s (timeout=%ss): %s",
                attempt,
                settings.api_retries,
                settings.api_timeout_seconds,
                url,
            )
            started = time.perf_counter()
            try:
                async with httpx.AsyncClient(timeout=settings.api_timeout_seconds) as client:
                    response = await client.get(url)
                    response.raise_for_status()
                    elapsed = time.perf_counter() - started
                    logger.info("CityBikes GET ok in %.1fs: %s", elapsed, url)
                    return response.json()
            except (httpx.TimeoutException, httpx.ConnectError, httpx.HTTPStatusError) as exc:
                elapsed = time.perf_counter() - started
                logger.warning(
                    "CityBikes GET failed in %.1fs (attempt %s/%s): %s — %s",
                    elapsed,
                    attempt,
                    settings.api_retries,
                    url,
                    exc,
                )
                if attempt < settings.api_retries:
                    logger.info("CityBikes retry in %ss", settings.retry_sleep_seconds)
                    await self._sleep(settings.retry_sleep_seconds)
        logger.error("CityBikes GET gave up after %s attempts: %s", settings.api_retries, url)
        return None

    def _station_key(self, city: str, station_id: str | None, latitude: float, longitude: float) -> str:
        if station_id:
            return f"{city}:{station_id}"
        return f"{city}:{latitude:.6f}:{longitude:.6f}"

    async def fetch_snapshots(self, city: CityConfig, collected_at: datetime) -> list[BikeSnapshotRecord]:
        url = CITYBIKES_URL.format(network=city.network)
        payload = await self._request_json(url)
        if payload is None:
            logger.error("CityBikes returned no data for %s (%s)", city.name, url)
            return []

        timezone = ZoneInfo(city.timezone)
        stations = payload.get("network", {}).get("stations", [])
        rows: list[BikeSnapshotRecord] = []
        skipped = 0
        for station in stations:
            timestamp_raw = station.get("timestamp")
            latitude = station.get("latitude")
            longitude = station.get("longitude")
            if not timestamp_raw or latitude is None or longitude is None:
                skipped += 1
                continue

            try:
                snapshot_time = _parse_citybikes_timestamp(timestamp_raw)
            except ValueError:
                skipped += 1
                continue

            snapshot_hour = snapshot_time.astimezone(timezone).replace(minute=0, second=0, microsecond=0)
            free_bikes = station.get("free_bikes")
            empty_slots = station.get("empty_slots")
            extra = station.get("extra") or {}
            capacity = extra.get("slots")
            if capacity is None and free_bikes is not None and empty_slots is not None:
                capacity = free_bikes + empty_slots
            occupancy = None
            if capacity:
                occupancy = free_bikes / capacity if free_bikes is not None else None

            station_id = station.get("id")
            rows.append(
                BikeSnapshotRecord(
                    city_raw=city.label,
                    city=city.name,
                    network=city.network,
                    station_id=station_id,
                    station_key=self._station_key(city.name, station_id, latitude, longitude),
                    station_name=station.get("name"),
                    latitude=latitude,
                    longitude=longitude,
                    snapshot_time=snapshot_time,
                    snapshot_hour=snapshot_hour,
                    free_bikes=free_bikes,
                    empty_slots=empty_slots,
                    capacity=capacity,
                    occupancy=occupancy,
                    collected_at=collected_at,
                    raw_payload=station,
                )
            )

        logger.info(
            "CityBikes %s: %s stations parsed, %s skipped",
            city.name,
            len(rows),
            skipped,
        )
        return rows
