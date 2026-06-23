from collections.abc import Sequence
from datetime import date, datetime
from typing import Protocol

from collector.core.settings import CityConfig
from collector.domain.dtos import BikeSnapshotRecord, BikeWeatherHourlyRecord, WeatherRecord


class WeatherRepositoryProtocol(Protocol):
    async def upsert_many(self, rows: Sequence[WeatherRecord]) -> int: ...
    async def get_last_observed_at(self, city: str) -> datetime | None: ...


class BikeSnapshotRepositoryProtocol(Protocol):
    async def upsert_many(self, rows: Sequence[BikeSnapshotRecord]) -> int: ...
    async def get_latest_snapshot_time(self, city: str) -> datetime | None: ...


class BikeWeatherHourlyRepositoryProtocol(Protocol):
    async def upsert_many(self, rows: Sequence[BikeWeatherHourlyRecord]) -> int: ...
    async def build_hourly_rows(self, since: datetime | None = None) -> list[BikeWeatherHourlyRecord]: ...


class WeatherGatewayProtocol(Protocol):
    async def fetch_archive(
        self,
        city: CityConfig,
        start_date: date,
        end_date: date,
        collected_at: datetime,
        min_observed_at: datetime | None = None,
    ) -> list[WeatherRecord]: ...

    async def fetch_forecast(
        self,
        city: CityConfig,
        past_days: int,
        collected_at: datetime,
        min_observed_at: datetime | None = None,
    ) -> list[WeatherRecord]: ...


class BikeNetworkGatewayProtocol(Protocol):
    async def fetch_snapshots(self, city: CityConfig, collected_at: datetime) -> list[BikeSnapshotRecord]: ...
