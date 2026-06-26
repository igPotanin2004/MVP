from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


CityName = Literal["washington", "los_angeles", "san_francisco"]
RiskLevel = Literal["low", "medium", "high"]


class PredictRequest(BaseModel):
    city: CityName = Field(..., description="City slug")
    temperature_c: float = Field(..., ge=0, le=60)
    humidity_pct: float = Field(..., ge=0, le=100)
    precipitation_mm: float = Field(..., ge=0)
    wind_speed_ms: float = Field(..., ge=0)
    pressure_hpa: float = Field(..., ge=800, le=1100)
    hour: int = Field(..., ge=0, le=23)
    dow: int = Field(..., ge=0, le=6, description="Day of week: Monday=0")
    current_mean_activity: float | None = Field(
        default=None,
        ge=0,
        description="Optional current city activity. If omitted, latest dataset value is used.",
    )
    current_problem_station_share: float | None = Field(
        default=None,
        ge=0,
        le=1,
        description="Optional current problem station share. If omitted, latest dataset value is used.",
    )
    lag24_mean_activity: float | None = Field(
        default=None,
        ge=0,
        description="Optional same target value 24h ago. If omitted, latest dataset value is used.",
    )
    lag24_problem_station_share: float | None = Field(
        default=None,
        ge=0,
        le=1,
        description="Optional problem station share 24h ago. If omitted, latest dataset value is used.",
    )
    rain_last_3h: float | None = Field(
        default=None,
        ge=0,
        description="Optional rolling precipitation over the last 3 hours.",
    )


class ModelQuality(BaseModel):
    model: str
    validation: str
    best_target: str
    naive_mae: float
    rf_mae: float
    improvement_pct: float
    features: list[str]


class PredictionResponse(BaseModel):
    city: CityName
    city_label: str
    predicted_city_activity: float
    predicted_problem_station_share: float
    naive_city_activity: float
    naive_problem_station_share: float
    risk_level: RiskLevel
    weather_flags: list[str]
    weather_impact: str
    model_version: str
    model_quality: ModelQuality


class CityInfo(BaseModel):
    city: CityName
    city_label: str
    latest_hour: str
    stations: int


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: str


class CollectResponse(BaseModel):
    weather_rows: int
    bike_rows: int
    merged_rows: int
    collected_at: str
    skipped: bool = False
    reason: str | None = None


class OverviewResponse(BaseModel):
    city: CityName
    city_label: str
    hour: str
    updated_at: str
    source: Literal["postgres", "csv"]
    avg_occupancy: float
    avg_free_bikes: float
    mean_activity: float
    problem_station_share: float
    temperature_c: float
    humidity_pct: float
    precipitation_mm: float
    wind_speed_ms: float
    pressure_hpa: float
    risk_level: RiskLevel
    weather_status: str


class ProblemStation(BaseModel):
    station_name: str | None
    risk_label: Literal["Nearly empty", "Nearly full", "Normal"]
    avg_free_bikes: float
    avg_occupancy: float
    station_activity: float
    latitude: float
    longitude: float


class ProblemStationsResponse(BaseModel):
    city: CityName
    city_label: str
    hour: str
    updated_at: str
    source: Literal["postgres", "csv"]
    stations: int
    nearly_empty: int
    nearly_full: int
    problem_station_share: float
    items: list[ProblemStation]
