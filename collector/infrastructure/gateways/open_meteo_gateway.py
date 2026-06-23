from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import httpx

from collector.core.settings import ARCHIVE_URL, FORECAST_URL, HOURLY_VARIABLES, CityConfig, settings
from collector.domain.dtos import WeatherRecord
from collector.domain.protocols import WeatherGatewayProtocol


class OpenMeteoGateway(WeatherGatewayProtocol):
    async def _request_json(self, url: str, params: dict) -> dict | None:
        for attempt in range(1, settings.api_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=settings.api_timeout_seconds) as client:
                    response = await client.get(url, params=params)
                    response.raise_for_status()
                    return response.json()
            except (httpx.TimeoutException, httpx.ConnectError, httpx.HTTPStatusError):
                if attempt < settings.api_retries:
                    await self._sleep(settings.retry_sleep_seconds)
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
            return []
        return self._parse_rows(payload, city, "open-meteo-archive", collected_at, min_observed_at=min_observed_at)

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
            return []
        return self._parse_rows(payload, city, "open-meteo-forecast", collected_at, min_observed_at=min_observed_at)
