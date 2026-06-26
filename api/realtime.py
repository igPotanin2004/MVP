from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pandas as pd
from sqlalchemy import Select, func, select
from sqlalchemy.exc import SQLAlchemyError

from api.model import CITY_LABELS, get_predictor
from api.schemas import OverviewResponse, ProblemStation, ProblemStationsResponse
from collector.infrastructure.db import get_session
from collector.infrastructure.models import BikeWeatherHourly

MSK = ZoneInfo("Europe/Moscow")


def as_float(value) -> float:
    if value is None:
        return 0.0
    if isinstance(value, Decimal):
        return float(value)
    return float(value)


def risk_level(problem_share: float) -> str:
    if problem_share >= 0.20:
        return "high"
    if problem_share >= 0.10:
        return "medium"
    return "low"


def weather_status(row: dict) -> str:
    flags: list[str] = []
    precipitation = row["precipitation_mm"]
    if precipitation > 1.0:
        flags.append("Heavy rain")
    elif precipitation > 0.1:
        flags.append("Rain")
    if row["temperature_c"] > 28:
        flags.append("Hot")
    if row["wind_speed_ms"] > 7:
        flags.append("Windy")
    return " · ".join(flags) if flags else "Normal"


def station_risk_label(row: dict) -> str:
    if row["avg_free_bikes"] <= 2:
        return "Nearly empty"
    if row["avg_occupancy"] >= 0.85:
        return "Nearly full"
    return "Normal"


def station_activity(row: dict) -> float:
    return max(as_float(row["max_free_bikes"]) - as_float(row["min_free_bikes"]), 0.0)


def to_iso_timestamp(value: datetime | pd.Timestamp) -> str:
    if isinstance(value, pd.Timestamp):
        value = value.to_pydatetime()
    if value.tzinfo is None:
        value = value.replace(tzinfo=MSK)
    return value.isoformat()


def latest_updated_at(target_hour: datetime | pd.Timestamp, collected_at: list[datetime | None]) -> datetime | pd.Timestamp:
    valid = [ts for ts in collected_at if ts is not None]
    if valid:
        return max(valid)
    return target_hour


async def fetch_postgres_rows(city: str, hour: datetime | None = None) -> tuple[datetime, datetime, list[dict]] | None:
    try:
        async with get_session() as session:
            target_hour = hour
            if target_hour is None:
                latest_query = select(func.max(BikeWeatherHourly.snapshot_hour)).where(BikeWeatherHourly.city == city)
                target_hour = await session.scalar(latest_query)
            if target_hour is None:
                return None

            query: Select = (
                select(BikeWeatherHourly)
                .where(BikeWeatherHourly.city == city)
                .where(BikeWeatherHourly.snapshot_hour == target_hour)
                .order_by(BikeWeatherHourly.station_name)
            )
            rows = (await session.scalars(query)).all()
    except SQLAlchemyError:
        return None

    if not rows:
        return None

    records = []
    collected_at: list[datetime | None] = []
    for row in rows:
        collected_at.append(row.bike_last_collected_at)
        records.append(
            {
                "station_name": row.station_name,
                "latitude": as_float(row.latitude),
                "longitude": as_float(row.longitude),
                "avg_free_bikes": as_float(row.avg_free_bikes),
                "avg_occupancy": as_float(row.avg_occupancy),
                "min_free_bikes": as_float(row.min_free_bikes),
                "max_free_bikes": as_float(row.max_free_bikes),
                "temperature_c": as_float(row.temperature_c),
                "humidity_pct": as_float(row.humidity_pct),
                "precipitation_mm": as_float(row.precipitation_mm),
                "wind_speed_ms": as_float(row.wind_speed_ms),
                "pressure_hpa": as_float(row.pressure_hpa),
            }
        )
    updated_at = latest_updated_at(target_hour, collected_at)
    return target_hour, updated_at, records


def csv_rows(city: str, hour: datetime | None = None) -> tuple[pd.Timestamp, pd.Timestamp, list[dict]]:
    frame = get_predictor().station_frame
    city_frame = frame[frame["city"] == city]
    target_hour = pd.Timestamp(hour) if hour is not None else city_frame["hour_msk"].max()
    current = city_frame[city_frame["hour_msk"] == target_hour]
    if current.empty:
        target_hour = city_frame["hour_msk"].max()
        current = city_frame[city_frame["hour_msk"] == target_hour]
    return target_hour, target_hour, current.to_dict(orient="records")


async def rows_for_city(
    city: str, hour: datetime | None = None
) -> tuple[str, datetime | pd.Timestamp, datetime | pd.Timestamp, list[dict]]:
    postgres_result = await fetch_postgres_rows(city, hour)
    if postgres_result is not None:
        target_hour, updated_at, rows = postgres_result
        return "postgres", target_hour, updated_at, rows
    target_hour, updated_at, rows = csv_rows(city, hour)
    return "csv", target_hour, updated_at, rows


async def overview(city: str, hour: datetime | None = None) -> OverviewResponse:
    source, target_hour, updated_at, rows = await rows_for_city(city, hour)
    problem_share = sum(station_risk_label(row) != "Normal" for row in rows) / len(rows)
    first = rows[0]
    return OverviewResponse(
        city=city,  # type: ignore[arg-type]
        city_label=CITY_LABELS[city],
        hour=to_iso_timestamp(target_hour),
        updated_at=to_iso_timestamp(updated_at),
        source=source,  # type: ignore[arg-type]
        avg_occupancy=round(sum(as_float(row["avg_occupancy"]) for row in rows) / len(rows), 4),
        avg_free_bikes=round(sum(as_float(row["avg_free_bikes"]) for row in rows) / len(rows), 4),
        mean_activity=round(sum(station_activity(row) for row in rows) / len(rows), 4),
        problem_station_share=round(problem_share, 4),
        temperature_c=round(as_float(first["temperature_c"]), 2),
        humidity_pct=round(as_float(first["humidity_pct"]), 2),
        precipitation_mm=round(as_float(first["precipitation_mm"]), 2),
        wind_speed_ms=round(as_float(first["wind_speed_ms"]), 2),
        pressure_hpa=round(as_float(first["pressure_hpa"]), 2),
        risk_level=risk_level(problem_share),  # type: ignore[arg-type]
        weather_status=weather_status(first),
    )


async def problem_stations(city: str, hour: datetime | None = None, risk_filter: str = "problem") -> ProblemStationsResponse:
    source, target_hour, updated_at, rows = await rows_for_city(city, hour)
    enriched = []
    for row in rows:
        risk = station_risk_label(row)
        enriched.append(
            {
                **row,
                "risk_label": risk,
                "station_activity": station_activity(row),
                "problem_station": risk != "Normal",
            }
        )

    if risk_filter == "nearly_empty":
        filtered = [row for row in enriched if row["risk_label"] == "Nearly empty"]
    elif risk_filter == "nearly_full":
        filtered = [row for row in enriched if row["risk_label"] == "Nearly full"]
    elif risk_filter == "all":
        filtered = enriched
    else:
        filtered = [row for row in enriched if row["problem_station"]]

    order = {"Nearly empty": 0, "Nearly full": 1, "Normal": 2}
    filtered = sorted(
        filtered,
        key=lambda row: (order[row["risk_label"]], row["avg_free_bikes"], -row["avg_occupancy"]),
    )

    nearly_empty = sum(row["risk_label"] == "Nearly empty" for row in enriched)
    nearly_full = sum(row["risk_label"] == "Nearly full" for row in enriched)
    problem_share = (nearly_empty + nearly_full) / len(enriched)
    return ProblemStationsResponse(
        city=city,  # type: ignore[arg-type]
        city_label=CITY_LABELS[city],
        hour=to_iso_timestamp(target_hour),
        updated_at=to_iso_timestamp(updated_at),
        source=source,  # type: ignore[arg-type]
        stations=len(enriched),
        nearly_empty=nearly_empty,
        nearly_full=nearly_full,
        problem_station_share=round(problem_share, 4),
        items=[
            ProblemStation(
                station_name=row["station_name"],
                risk_label=row["risk_label"],
                avg_free_bikes=round(as_float(row["avg_free_bikes"]), 4),
                avg_occupancy=round(as_float(row["avg_occupancy"]), 4),
                station_activity=round(as_float(row["station_activity"]), 4),
                latitude=round(as_float(row["latitude"]), 6),
                longitude=round(as_float(row["longitude"]), 6),
            )
            for row in filtered
        ],
    )
