from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta

from fastapi import FastAPI

from api.model import get_predictor
from api.realtime import overview as realtime_overview
from api.realtime import problem_stations as realtime_problem_stations
from api.schemas import (
    CityInfo,
    CityName,
    CollectResponse,
    HealthResponse,
    OverviewResponse,
    PredictRequest,
    PredictionResponse,
    ProblemStationsResponse,
)
from collector.entrypoints.cli import run_collect


app = FastAPI(
    title="UrbanFlow USA API",
    description="Weather-aware bikeshare activity and station-risk forecasting.",
    version="0.1.0",
)

_collect_lock = asyncio.Lock()
_last_collect_at: datetime | None = None
_COLLECT_DEBOUNCE = timedelta(seconds=60)


@app.get("/health", response_model=HealthResponse, tags=["system"])
def health() -> HealthResponse:
    return HealthResponse(status="ok", service="urbanflow-api")


@app.get("/cities", response_model=list[CityInfo], tags=["metadata"])
def cities() -> list[CityInfo]:
    return get_predictor().cities()


@app.post("/predict", response_model=PredictionResponse, tags=["prediction"])
def predict(request: PredictRequest) -> PredictionResponse:
    return get_predictor().predict(request)


@app.post("/collect", response_model=CollectResponse, tags=["realtime"])
async def collect() -> CollectResponse:
    global _last_collect_at

    now = datetime.now(UTC)
    if _collect_lock.locked():
        return CollectResponse(
            weather_rows=0,
            bike_rows=0,
            merged_rows=0,
            collected_at=now.isoformat(),
            skipped=True,
            reason="collection already running",
        )
    if _last_collect_at is not None and now - _last_collect_at < _COLLECT_DEBOUNCE:
        return CollectResponse(
            weather_rows=0,
            bike_rows=0,
            merged_rows=0,
            collected_at=now.isoformat(),
            skipped=True,
            reason="collection recently completed",
        )

    async with _collect_lock:
        result = await run_collect()
        _last_collect_at = datetime.now(UTC)
        return CollectResponse(
            weather_rows=result.get("weather_rows", 0),
            bike_rows=result.get("bike_rows", 0),
            merged_rows=result.get("merged_rows", 0),
            collected_at=_last_collect_at.isoformat(),
        )


@app.get("/overview", response_model=OverviewResponse, tags=["realtime"])
async def overview(city: CityName) -> OverviewResponse:
    return await realtime_overview(city)


@app.get("/problem-stations", response_model=ProblemStationsResponse, tags=["realtime"])
async def problem_stations(
    city: CityName,
    risk_filter: str = "problem",
) -> ProblemStationsResponse:
    return await realtime_problem_stations(city, risk_filter=risk_filter)
