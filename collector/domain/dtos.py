from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class WeatherRecord:
    city: str
    observed_at: datetime
    temperature_c: float | None
    humidity_pct: float | None
    precipitation_mm: float | None
    wind_speed_ms: float | None
    pressure_hpa: float | None
    source: str | None
    collected_at: datetime


@dataclass(frozen=True)
class BikeSnapshotRecord:
    city_raw: str
    city: str
    network: str | None
    station_id: str | None
    station_key: str
    station_name: str | None
    latitude: float
    longitude: float
    snapshot_time: datetime
    snapshot_hour: datetime
    free_bikes: int | None
    empty_slots: int | None
    capacity: int | None
    occupancy: float | None
    collected_at: datetime
    raw_payload: dict[str, Any] | None


@dataclass(frozen=True)
class BikeWeatherHourlyRecord:
    city: str
    station_key: str
    station_name: str | None
    network: str | None
    latitude: float
    longitude: float
    snapshot_hour: datetime
    snapshots_in_hour: int
    avg_free_bikes: float | None
    avg_empty_slots: float | None
    avg_capacity: float | None
    avg_occupancy: float | None
    min_free_bikes: int | None
    max_free_bikes: int | None
    temperature_c: float | None
    humidity_pct: float | None
    precipitation_mm: float | None
    wind_speed_ms: float | None
    pressure_hpa: float | None
    weather_source: str | None
    bike_last_collected_at: datetime | None
    weather_collected_at: datetime | None
