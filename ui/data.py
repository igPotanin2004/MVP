from __future__ import annotations

from pathlib import Path

import pandas as pd


CITY_LABELS = {
    "washington": "Washington DC",
    "los_angeles": "Los Angeles",
    "san_francisco": "San Francisco",
}
CITY_BY_LABEL = {label: city for city, label in CITY_LABELS.items()}
CITY_ORDER = ["washington", "los_angeles", "san_francisco"]
CITY_COORDS = {
    "washington": (38.9072, -77.0369),
    "los_angeles": (34.0522, -118.2437),
    "san_francisco": (37.7749, -122.4194),
}
CITY_MAP_ZOOM = {
    "washington": 11,
    "los_angeles": 10,
    "san_francisco": 11,
}
PROBLEMS_MAP_ZOOM = 10


def project_root() -> Path:
    cwd = Path.cwd()
    if (cwd / "data" / "bike_weather_spring_2026.csv").exists():
        return cwd
    if (cwd.parent / "data" / "bike_weather_spring_2026.csv").exists():
        return cwd.parent
    return Path(__file__).resolve().parents[1]


def load_dataset() -> pd.DataFrame:
    path = project_root() / "data" / "bike_weather_spring_2026.csv"
    frame = pd.read_csv(path, parse_dates=["hour_msk"])
    frame = frame.sort_values(["city", "station_id", "hour_msk"])
    return enrich_station_frame(frame)


def enrich_station_frame(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.copy()
    out["city_label"] = out["city"].map(CITY_LABELS)
    out["hour"] = out["hour_msk"].dt.hour
    out["dow"] = out["hour_msk"].dt.dayofweek
    out["station_activity"] = out["max_free_bikes"] - out["min_free_bikes"]
    out["nearly_empty"] = out["avg_free_bikes"] <= 2
    out["nearly_full"] = out["avg_occupancy"] >= 0.85
    out["risk_label"] = "Normal"
    out.loc[out["nearly_empty"], "risk_label"] = "Nearly empty"
    out.loc[out["nearly_full"], "risk_label"] = "Nearly full"
    out["problem_station"] = out["nearly_empty"] | out["nearly_full"]
    out["is_rain"] = out["precipitation_mm"] > 0.1
    out["is_heavy_rain"] = out["precipitation_mm"] > 1.0
    out["is_hot"] = out["temperature_c"] > 28
    out["is_windy"] = out["wind_speed_ms"] > 7
    out["bad_weather"] = out["is_rain"] | out["is_hot"] | out["is_windy"]
    return out


def available_hours(frame: pd.DataFrame, city: str) -> list[pd.Timestamp]:
    hours = frame.loc[frame["city"] == city, "hour_msk"].drop_duplicates().sort_values()
    return list(hours)


def latest_hour(frame: pd.DataFrame, city: str) -> pd.Timestamp:
    return available_hours(frame, city)[-1]


def city_hour_slice(frame: pd.DataFrame, city: str, hour: pd.Timestamp) -> pd.DataFrame:
    return frame[(frame["city"] == city) & (frame["hour_msk"] == hour)].copy()


def city_kpis(frame: pd.DataFrame, city: str, hour: pd.Timestamp) -> dict[str, float | str]:
    current = city_hour_slice(frame, city, hour)
    if current.empty:
        raise ValueError(f"No data for {city} at {hour}")

    problem_share = float(current["problem_station"].mean())
    return {
        "city_label": CITY_LABELS[city],
        "avg_occupancy": float(current["avg_occupancy"].mean()),
        "avg_free_bikes": float(current["avg_free_bikes"].mean()),
        "mean_activity": float(current["station_activity"].mean()),
        "problem_station_share": problem_share,
        "temperature_c": float(current["temperature_c"].iloc[0]),
        "humidity_pct": float(current["humidity_pct"].iloc[0]),
        "precipitation_mm": float(current["precipitation_mm"].iloc[0]),
        "wind_speed_ms": float(current["wind_speed_ms"].iloc[0]),
        "pressure_hpa": float(current["pressure_hpa"].iloc[0]),
        "risk_level": risk_level(problem_share),
        "weather_status": weather_status(current.iloc[0]),
    }


def problem_stations(frame: pd.DataFrame, city: str, hour: pd.Timestamp, risk_filter: str) -> pd.DataFrame:
    current = city_hour_slice(frame, city, hour)
    if risk_filter == "Nearly empty":
        current = current[current["risk_label"] == "Nearly empty"]
    elif risk_filter == "Nearly full":
        current = current[current["risk_label"] == "Nearly full"]
    elif risk_filter == "Problem only":
        current = current[current["problem_station"]]

    risk_order = {"Nearly empty": 0, "Nearly full": 1, "Normal": 2}
    current = current.assign(risk_order=current["risk_label"].map(risk_order))
    return (
        current.sort_values(["risk_order", "avg_free_bikes", "avg_occupancy"], ascending=[True, True, False])
        .drop(columns=["risk_order"])
        .head(25)
    )


def problem_summary(frame: pd.DataFrame, city: str, hour: pd.Timestamp) -> dict[str, int | float]:
    current = city_hour_slice(frame, city, hour)
    nearly_empty = int(current["nearly_empty"].sum())
    nearly_full = int(current["nearly_full"].sum())
    total = int(current["station_id"].nunique())
    return {
        "stations": total,
        "nearly_empty": nearly_empty,
        "nearly_full": nearly_full,
        "problem_share": float((current["nearly_empty"] | current["nearly_full"]).mean()),
    }


def risk_level(problem_share: float) -> str:
    if problem_share >= 0.20:
        return "High"
    if problem_share >= 0.10:
        return "Medium"
    return "Low"


def weather_status(row: pd.Series) -> str:
    flags: list[str] = []
    if bool(row["is_heavy_rain"]):
        flags.append("Heavy rain")
    elif bool(row["is_rain"]):
        flags.append("Rain")
    if bool(row["is_hot"]):
        flags.append("Hot")
    if bool(row["is_windy"]):
        flags.append("Windy")
    return " · ".join(flags) if flags else "Normal"


def format_percent(value: float) -> str:
    return f"{value * 100:.1f}%"


def model_metrics() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"Target": "City activity +1h", "Naive MAE": 0.3005, "RF MAE": 0.1640, "Improvement": "+45.4%"},
            {"Target": "Station activity +1h", "Naive MAE": 1.4900, "RF MAE": 1.1842, "Improvement": "+20.5%"},
            {"Target": "Problem station risk +1h", "Naive MAE": 0.0380, "RF MAE": 0.0331, "Improvement": "+13.0%"},
        ]
    )
