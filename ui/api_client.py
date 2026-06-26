from __future__ import annotations

import os
from typing import Any

import httpx


API_URL = os.getenv("URBANFLOW_API_URL", "http://localhost:8000")


class ApiUnavailable(Exception):
    """Raised when the UrbanFlow API is not reachable or not healthy."""


def check_api(timeout: float = 3.0) -> None:
    try:
        response = httpx.get(f"{API_URL}/health", timeout=timeout)
        response.raise_for_status()
    except Exception as exc:
        raise ApiUnavailable(str(exc)) from exc


def require_api(timeout: float = 3.0) -> list[dict[str, Any]]:
    check_api(timeout=timeout)
    try:
        return cities()
    except Exception as exc:
        raise ApiUnavailable(str(exc)) from exc


def get_json(path: str, params: dict[str, Any] | None = None) -> Any:
    response = httpx.get(f"{API_URL}{path}", params=params, timeout=30)
    response.raise_for_status()
    return response.json()


def post_json(path: str, payload: dict[str, Any], timeout: float = 30) -> Any:
    response = httpx.post(f"{API_URL}{path}", json=payload, timeout=timeout)
    response.raise_for_status()
    return response.json()


def cities() -> list[dict[str, Any]]:
    return get_json("/cities")


def overview(city: str) -> dict[str, Any]:
    return get_json("/overview", {"city": city})


def problem_stations(city: str, risk_filter: str) -> dict[str, Any]:
    return get_json("/problem-stations", {"city": city, "risk_filter": risk_filter})


def problem_stations_all_cities(cities_list: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for city_row in cities_list:
        response = problem_stations(city_row["city"], "all")
        for item in response["items"]:
            rows.append({**item, "city": city_row["city"], "city_label": city_row["city_label"]})
    return rows


def predict(payload: dict[str, Any]) -> dict[str, Any]:
    return post_json("/predict", payload)


def collect(timeout: float = 300) -> dict[str, Any]:
    return post_json("/collect", {}, timeout=timeout)


def trigger_collect(timeout: float = 30.0) -> dict[str, Any]:
    """Kick off /collect without waiting for the full pipeline (often several minutes)."""
    try:
        return post_json("/collect", {}, timeout=timeout)
    except httpx.TimeoutException:
        return {"skipped": True, "reason": "collection in progress"}
