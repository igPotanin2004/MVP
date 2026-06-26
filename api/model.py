from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

from api.schemas import CityInfo, ModelQuality, PredictRequest, PredictionResponse


CITY_LABELS = {
    "washington": "Washington DC",
    "los_angeles": "Los Angeles",
    "san_francisco": "San Francisco",
}
CITY_ORDER = ["washington", "los_angeles", "san_francisco"]
MODEL_VERSION = "baseline_rf_v1"
MODEL_FEATURES = [
    "rain",
    "heavy rain",
    "heat",
    "wind",
    "hour of day",
    "day of week",
    "lag features",
]
MODEL_QUALITY = ModelQuality(
    model="RandomForestRegressor",
    validation="time split 80/20",
    best_target="city mean_activity +1h",
    naive_mae=0.3005,
    rf_mae=0.1640,
    improvement_pct=45.4,
    features=MODEL_FEATURES,
)


@dataclass(frozen=True)
class CityContext:
    latest_hour: pd.Timestamp
    stations: int
    mean_activity: float
    mean_activity_lag24: float
    problem_station_share: float
    problem_station_share_lag24: float


@dataclass
class TrainedCityModels:
    activity_model: RandomForestRegressor
    activity_columns: list[str]
    problem_model: RandomForestRegressor
    problem_columns: list[str]


def project_root() -> Path:
    cwd = Path.cwd()
    if (cwd / "data" / "bike_weather_spring_2026.csv").exists():
        return cwd
    if (cwd / "models" / f"{MODEL_VERSION}.joblib").exists():
        return cwd
    if (cwd.parent / "data" / "bike_weather_spring_2026.csv").exists():
        return cwd.parent
    if (cwd.parent / "models" / f"{MODEL_VERSION}.joblib").exists():
        return cwd.parent
    return Path(__file__).resolve().parents[1]


def default_artifact_path() -> Path:
    return project_root() / "models" / f"{MODEL_VERSION}.joblib"


def add_weather_event_features(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.copy()
    out["hour"] = out["hour_msk"].dt.hour
    out["dow"] = out["hour_msk"].dt.dayofweek
    out["is_weekend"] = (out["dow"] >= 5).astype(int)
    out["is_rain"] = (out["precipitation_mm"] > 0.1).astype(int)
    out["is_heavy_rain"] = (out["precipitation_mm"] > 1.0).astype(int)
    out["is_hot"] = (out["temperature_c"] > 28).astype(int)
    out["is_windy"] = (out["wind_speed_ms"] > 7).astype(int)
    out["bad_weather"] = (
        (out["is_rain"] == 1) | (out["is_hot"] == 1) | (out["is_windy"] == 1)
    ).astype(int)
    out["station_activity"] = out["max_free_bikes"] - out["min_free_bikes"]

    weather_hour = (
        out.drop_duplicates(["city", "hour_msk"])
        .sort_values(["city", "hour_msk"])[["city", "hour_msk", "precipitation_mm"]]
        .copy()
    )
    weather_hour["rain_last_3h"] = weather_hour.groupby("city")["precipitation_mm"].transform(
        lambda s: s.rolling(3, min_periods=1).sum()
    )
    return out.merge(weather_hour[["city", "hour_msk", "rain_last_3h"]], on=["city", "hour_msk"], how="left")


def make_city_hour_frame(frame: pd.DataFrame) -> pd.DataFrame:
    return (
        frame.assign(
            nearly_empty=(frame["avg_free_bikes"] <= 2).astype(int),
            nearly_full=(frame["avg_occupancy"] >= 0.85).astype(int),
        )
        .groupby(["city", "hour_msk"], as_index=False)
        .agg(
            problem_station_share=("nearly_empty", "mean"),
            full_station_share=("nearly_full", "mean"),
            mean_activity=("station_activity", "mean"),
            avg_occupancy=("avg_occupancy", "mean"),
            temperature_c=("temperature_c", "first"),
            humidity_pct=("humidity_pct", "first"),
            precipitation_mm=("precipitation_mm", "first"),
            wind_speed_ms=("wind_speed_ms", "first"),
            pressure_hpa=("pressure_hpa", "first"),
            rain_last_3h=("rain_last_3h", "first"),
            is_rain=("is_rain", "first"),
            is_heavy_rain=("is_heavy_rain", "first"),
            is_hot=("is_hot", "first"),
            is_windy=("is_windy", "first"),
            bad_weather=("bad_weather", "first"),
            hour=("hour", "first"),
            dow=("dow", "first"),
            is_weekend=("is_weekend", "first"),
            stations=("station_id", "nunique"),
        )
        .sort_values(["city", "hour_msk"])
    )


def build_features(frame: pd.DataFrame) -> pd.DataFrame:
    weather = [
        "temperature_c",
        "humidity_pct",
        "precipitation_mm",
        "wind_speed_ms",
        "pressure_hpa",
        "rain_last_3h",
        "is_rain",
        "is_heavy_rain",
        "is_hot",
        "is_windy",
        "bad_weather",
        "hour",
        "dow",
        "is_weekend",
    ]
    X = frame[weather].reset_index(drop=True)
    hour_dummies = pd.get_dummies(frame["hour"].astype(str), prefix="hour", dtype=int)
    return pd.concat([X, hour_dummies.reset_index(drop=True)], axis=1)


def add_target_lags(city_hour: pd.DataFrame, target_base: str) -> pd.DataFrame:
    data = city_hour.copy()
    grouped = data.groupby("city")[target_base]
    data[f"target_{target_base}_1h"] = grouped.shift(-1)
    data[f"{target_base}_lag_1h"] = grouped.shift(0)
    data[f"{target_base}_lag_24h"] = grouped.shift(24)
    return data.dropna(
        subset=[
            f"target_{target_base}_1h",
            f"{target_base}_lag_1h",
            f"{target_base}_lag_24h",
        ]
    )


class Predictor:
    def __init__(self, *, contexts: dict[str, CityContext], models: dict[str, TrainedCityModels]):
        self.contexts = contexts
        self.models = models

    @classmethod
    def from_data_path(cls, data_path: Path) -> Predictor:
        raw = pd.read_csv(data_path, parse_dates=["hour_msk"]).sort_values(["city", "station_id", "hour_msk"])
        station_frame = add_weather_event_features(raw)
        city_hour = make_city_hour_frame(station_frame)
        predictor = cls(contexts=cls._build_contexts(city_hour), models=cls._train_models(city_hour))
        return predictor

    @classmethod
    def from_artifact(cls, artifact_path: Path) -> Predictor:
        payload = joblib.load(artifact_path)
        if payload.get("model_version") != MODEL_VERSION:
            raise ValueError(
                f"Artifact version mismatch: expected {MODEL_VERSION}, got {payload.get('model_version')}"
            )
        return cls(contexts=payload["contexts"], models=payload["models"])

    def save_artifact(self, artifact_path: Path) -> None:
        artifact_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(
            {
                "model_version": MODEL_VERSION,
                "contexts": self.contexts,
                "models": self.models,
            },
            artifact_path,
        )

    def cities(self) -> list[CityInfo]:
        return [
            CityInfo(
                city=city,  # type: ignore[arg-type]
                city_label=CITY_LABELS[city],
                latest_hour=self.contexts[city].latest_hour.isoformat(),
                stations=self.contexts[city].stations,
            )
            for city in CITY_ORDER
        ]

    def predict(self, request: PredictRequest) -> PredictionResponse:
        city = request.city
        context = self.contexts[city]
        row = self._request_row(request, context)
        city_models = self.models[city]

        activity_X = build_features(row)
        activity_X[f"mean_activity_lag_1h"] = row["mean_activity_lag_1h"].to_numpy()
        activity_X[f"mean_activity_lag_24h"] = row["mean_activity_lag_24h"].to_numpy()
        activity_X = activity_X.reindex(columns=city_models.activity_columns, fill_value=0)
        activity_pred = float(city_models.activity_model.predict(activity_X)[0])

        problem_X = build_features(row)
        problem_X["problem_station_share_lag_1h"] = row["problem_station_share_lag_1h"].to_numpy()
        problem_X["problem_station_share_lag_24h"] = row["problem_station_share_lag_24h"].to_numpy()
        problem_X = problem_X.reindex(columns=city_models.problem_columns, fill_value=0)
        problem_pred = float(city_models.problem_model.predict(problem_X)[0])
        problem_pred = min(max(problem_pred, 0.0), 1.0)

        weather_flags = self._weather_flags(request)
        return PredictionResponse(
            city=city,
            city_label=CITY_LABELS[city],
            predicted_city_activity=round(activity_pred, 4),
            predicted_problem_station_share=round(problem_pred, 4),
            naive_city_activity=round(float(row["mean_activity_lag_1h"].iloc[0]), 4),
            naive_problem_station_share=round(float(row["problem_station_share_lag_1h"].iloc[0]), 4),
            risk_level=self._risk_level(problem_pred),
            weather_flags=weather_flags,
            weather_impact=self._weather_impact(weather_flags),
            model_version=MODEL_VERSION,
            model_quality=MODEL_QUALITY,
        )

    @staticmethod
    def _build_contexts(city_hour: pd.DataFrame) -> dict[str, CityContext]:
        contexts: dict[str, CityContext] = {}
        for city in CITY_ORDER:
            city_data = city_hour[city_hour["city"] == city].sort_values("hour_msk")
            latest = city_data.iloc[-1]
            lag24 = city_data.iloc[-25] if len(city_data) >= 25 else latest
            contexts[city] = CityContext(
                latest_hour=latest["hour_msk"],
                stations=int(latest["stations"]),
                mean_activity=float(latest["mean_activity"]),
                mean_activity_lag24=float(lag24["mean_activity"]),
                problem_station_share=float(latest["problem_station_share"]),
                problem_station_share_lag24=float(lag24["problem_station_share"]),
            )
        return contexts

    @staticmethod
    def _train_models(city_hour: pd.DataFrame) -> dict[str, TrainedCityModels]:
        activity_data = add_target_lags(city_hour, "mean_activity")
        problem_data = add_target_lags(city_hour, "problem_station_share")
        trained: dict[str, TrainedCityModels] = {}

        for city in CITY_ORDER:
            city_activity = activity_data[activity_data["city"] == city]
            activity_X = build_features(city_activity)
            activity_X["mean_activity_lag_1h"] = city_activity["mean_activity_lag_1h"].to_numpy()
            activity_X["mean_activity_lag_24h"] = city_activity["mean_activity_lag_24h"].to_numpy()
            activity_y = city_activity["target_mean_activity_1h"]
            activity_model = RandomForestRegressor(
                n_estimators=300,
                random_state=42,
                n_jobs=-1,
                min_samples_leaf=2,
            )
            activity_model.fit(activity_X, activity_y)

            city_problem = problem_data[problem_data["city"] == city]
            problem_X = build_features(city_problem)
            problem_X["problem_station_share_lag_1h"] = city_problem["problem_station_share_lag_1h"].to_numpy()
            problem_X["problem_station_share_lag_24h"] = city_problem["problem_station_share_lag_24h"].to_numpy()
            problem_y = city_problem["target_problem_station_share_1h"]
            problem_model = RandomForestRegressor(
                n_estimators=300,
                random_state=42,
                n_jobs=-1,
                min_samples_leaf=2,
            )
            problem_model.fit(problem_X, problem_y)

            trained[city] = TrainedCityModels(
                activity_model=activity_model,
                activity_columns=list(activity_X.columns),
                problem_model=problem_model,
                problem_columns=list(problem_X.columns),
            )
        return trained

    def _request_row(self, request: PredictRequest, context: CityContext) -> pd.DataFrame:
        precipitation = request.precipitation_mm
        rain_last_3h = request.rain_last_3h if request.rain_last_3h is not None else precipitation
        mean_activity = request.current_mean_activity or context.mean_activity
        mean_activity_lag24 = request.lag24_mean_activity or context.mean_activity_lag24
        problem_share = request.current_problem_station_share
        if problem_share is None:
            problem_share = context.problem_station_share
        problem_share_lag24 = request.lag24_problem_station_share
        if problem_share_lag24 is None:
            problem_share_lag24 = context.problem_station_share_lag24

        row: dict[str, list[Any]] = {
            "temperature_c": [request.temperature_c],
            "humidity_pct": [request.humidity_pct],
            "precipitation_mm": [precipitation],
            "wind_speed_ms": [request.wind_speed_ms],
            "pressure_hpa": [request.pressure_hpa],
            "rain_last_3h": [rain_last_3h],
            "is_rain": [int(precipitation > 0.1)],
            "is_heavy_rain": [int(precipitation > 1.0)],
            "is_hot": [int(request.temperature_c > 28)],
            "is_windy": [int(request.wind_speed_ms > 7)],
            "bad_weather": [int((precipitation > 0.1) or (request.temperature_c > 28) or (request.wind_speed_ms > 7))],
            "hour": [request.hour],
            "dow": [request.dow],
            "is_weekend": [int(request.dow >= 5)],
            "mean_activity_lag_1h": [mean_activity],
            "mean_activity_lag_24h": [mean_activity_lag24],
            "problem_station_share_lag_1h": [problem_share],
            "problem_station_share_lag_24h": [problem_share_lag24],
        }
        return pd.DataFrame(row)

    @staticmethod
    def _weather_flags(request: PredictRequest) -> list[str]:
        flags = []
        if request.precipitation_mm > 1.0:
            flags.append("heavy_rain")
        elif request.precipitation_mm > 0.1:
            flags.append("rain")
        if request.temperature_c > 28:
            flags.append("hot")
        if request.wind_speed_ms > 7:
            flags.append("windy")
        if request.humidity_pct >= 80:
            flags.append("high_humidity")
        elif request.humidity_pct <= 40:
            flags.append("low_humidity")
        if request.pressure_hpa <= 1000:
            flags.append("low_pressure")
        elif request.pressure_hpa >= 1020:
            flags.append("high_pressure")
        return flags or ["normal"]

    @staticmethod
    def _risk_level(problem_share: float) -> str:
        if problem_share >= 0.20:
            return "high"
        if problem_share >= 0.10:
            return "medium"
        return "low"

    @staticmethod
    def _weather_impact(flags: list[str]) -> str:
        if flags == ["normal"]:
            return "No major weather impact expected"
        readable = {
            "rain": "rain",
            "heavy_rain": "heavy rain",
            "hot": "heat",
            "windy": "wind",
            "high_humidity": "high humidity",
            "low_humidity": "low humidity",
            "low_pressure": "low pressure",
            "high_pressure": "high pressure",
        }
        return "Weather impact: " + ", ".join(readable.get(flag, flag) for flag in flags)


@lru_cache(maxsize=1)
def get_predictor() -> Predictor:
    artifact_path = default_artifact_path()
    if artifact_path.exists():
        return Predictor.from_artifact(artifact_path)

    data_path = project_root() / "data" / "bike_weather_spring_2026.csv"
    if not data_path.exists():
        raise FileNotFoundError(
            f"Model artifact not found at {artifact_path} and training CSV missing at {data_path}. "
            "Run: poetry run python -c \"from api.model import Predictor, default_artifact_path, project_root; "
            "Predictor.from_data_path(project_root() / 'data/bike_weather_spring_2026.csv').save_artifact(default_artifact_path())\""
        )
    return Predictor.from_data_path(data_path)
