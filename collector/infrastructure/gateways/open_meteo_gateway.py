import logging
import time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import httpx

from collector.core.settings import ARCHIVE_URL, FORECAST_URL, HOURLY_VARIABLES, CityConfig, settings
from collector.domain.dtos import WeatherRecord
from collector.domain.protocols import WeatherGatewayProtocol

logger = logging.getLogger(__name__)


class OpenMeteoGateway(WeatherGatewayProtocol):
    async def _request_json(self, url: str, params: dict) -> dict | None:
        label = f"{params.get('latitude')},{params.get('longitude')} {params.get('start_date', '')}-{params.get('end_date', '')}".strip()
        for attempt in range(1, settings.api_retries + 1):
            logger.info(
                "Open-Meteo GET attempt %s/%s (timeout=%ss) %s",
                attempt,
                settings.api_retries,
                settings.api_timeout_seconds,
                label or url,
            )
            started = time.perf_counter()
            try:
                async with httpx.AsyncClient(timeout=settings.api_timeout_seconds) as client:
                    response = await client.get(url, params=params)
                    response.raise_for_status()
                    elapsed = time.perf_counter() - started
                    logger.info("Open-Meteo GET ok in %.1fs %s", elapsed, label or url)
                    return response.json()
            except (httpx.TimeoutException, httpx.ConnectError, httpx.HTTPStatusError) as exc:
                elapsed = time.perf_counter() - started
                logger.warning(
                    "Open-Meteo GET failed in %.1fs (attempt %s/%s) %s — %s",
                    elapsed,
                    attempt,
                    settings.api_retries,
                    label or url,
                    exc,
                )
                if attempt < settings.api_retries:
                    logger.info("Open-Meteo retry in %ss", settings.retry_sleep_seconds)
                    await self._sleep(settings.retry_sleep_seconds)
        logger.error("Open-Meteo GET gave up after %s attempts: %s", settings.api_retries, label or url)
        return None

    async def _sleep(self, seconds: int) -> None:
        import asyncio

        await asyncio.sleep(seconds)

    def backfill_cutoff(self, timezone: str, now: datetime | None = None) -> datetime:
        tz = ZoneInfo(timezone)
        current = now.astimezone(tz) if now else datetime.now(tz)
        yesterday = current.date() - timedelta(days=1)
        return datetime(
            yesterday.year,
            yesterday.month,
            yesterday.day,
            settings.backfill_hour,
            settings.backfill_minute,
            tzinfo=tz,
        )

    def _parse_rows(
        self,
        payload: dict,
        city: CityConfig,
        source: str,
        collected_at: datetime,
        min_observed_at: datetime | None = None,
    ) -> list[WeatherRecord]:
        hourly = payload["hourly"]
        rows: list[WeatherRecord] = []
        for index, time_value in enumerate(hourly["time"]):
            observed_at = datetime.fromisoformat(time_value)
            if observed_at.tzinfo is None:
                observed_at = observed_at.replace(tzinfo=ZoneInfo(city.timezone))
            if min_observed_at is not None and observed_at < min_observed_at:
                continue
            rows.append(
                WeatherRecord(
                    city=city.name,
                    observed_at=observed_at,
                    temperature_c=hourly["temperature_2m"][index],
                    humidity_pct=hourly["relative_humidity_2m"][index],
                    precipitation_mm=hourly["precipitation"][index],
                    wind_speed_ms=hourly["wind_speed_10m"][index],
                    pressure_hpa=hourly["surface_pressure"][index],
                    source=source,
                    collected_at=collected_at,
                )
            )
        return rows

    async def fetch_archive(
        self,
        city: CityConfig,
        start_date: date,
        end_date: date,
        collected_at: datetime,
        min_observed_at: datetime | None = None,
    ) -> list[WeatherRecord]:
        params = {
            "latitude": city.latitude,
            "longitude": city.longitude,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "hourly": ",".join(HOURLY_VARIABLES),
            "timezone": city.timezone,
        }
        payload = await self._request_json(ARCHIVE_URL, params)
        if payload is None:
            logger.warning("Open-Meteo archive returned no data for %s", city.name)
            return []
        rows = self._parse_rows(payload, city, "open-meteo-archive", collected_at, min_observed_at=min_observed_at)
        logger.info("Open-Meteo archive %s: parsed %s hourly rows", city.name, len(rows))
        return rows

    async def fetch_forecast(
        self,
        city: CityConfig,
        past_days: int,
        collected_at: datetime,
        min_observed_at: datetime | None = None,
    ) -> list[WeatherRecord]:
        params = {
            "latitude": city.latitude,
            "longitude": city.longitude,
            "hourly": ",".join(HOURLY_VARIABLES),
            "timezone": city.timezone,
            "past_days": past_days,
            "forecast_days": 0,
        }
        payload = await self._request_json(FORECAST_URL, params)
        if payload is None:
            logger.warning("Open-Meteo forecast returned no data for %s", city.name)
            return []
        rows = self._parse_rows(payload, city, "open-meteo-forecast", collected_at, min_observed_at=min_observed_at)
        logger.info("Open-Meteo forecast %s: parsed %s hourly rows", city.name, len(rows))
        return rows
