from __future__ import annotations

RISK_LEVEL = {
    "low": "Низкий",
    "medium": "Средний",
    "high": "Высокий",
    "Low": "Низкий",
    "Medium": "Средний",
    "High": "Высокий",
}

RISK_LABEL = {
    "Nearly empty": "Почти пусто",
    "Nearly full": "Почти полна",
    "Normal": "Норма",
}

WEATHER_FLAG = {
    "normal": "норма",
    "rain": "дождь",
    "heavy_rain": "сильный дождь",
    "hot": "жара",
    "windy": "ветер",
    "high_humidity": "высокая влажность",
    "low_humidity": "низкая влажность",
    "low_pressure": "низкое давление",
    "high_pressure": "высокое давление",
}

WEATHER_STATUS = {
    "Normal": "Норма",
    "Rain": "Дождь",
    "Heavy rain": "Сильный дождь",
    "Hot": "Жара",
    "Windy": "Ветер",
}

DOW_NAMES = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]

SOURCE_LABEL = {
    "postgres": "PostgreSQL (live)",
    "csv": "CSV (архив)",
}


def tr_risk_level(value: str) -> str:
    return RISK_LEVEL.get(value, value)


def tr_risk_label(value: str) -> str:
    return RISK_LABEL.get(value, value)


def tr_weather_status(value: str) -> str:
    if " · " in value:
        return " · ".join(WEATHER_STATUS.get(part.strip(), part.strip()) for part in value.split(" · "))
    return WEATHER_STATUS.get(value, value)


def tr_weather_flags(flags: list[str]) -> str:
    return " · ".join(WEATHER_FLAG.get(f, f) for f in flags)


def tr_weather_impact(text: str) -> str:
    mapping = {
        "No major weather impact expected": "Существенного влияния нет",
        "Weather impact: rain": "Дождь",
        "Weather impact: heavy rain": "Сильный дождь",
        "Weather impact: heat": "Жара",
        "Weather impact: wind": "Ветер",
    }
    if text in mapping:
        return mapping[text]
    if text.startswith("Weather impact: "):
        parts = text.replace("Weather impact: ", "").split(", ")
        labels = {
            "rain": "дождь",
            "heavy rain": "сильный дождь",
            "heat": "жара",
            "wind": "ветер",
            "high humidity": "высокая влажность",
            "low humidity": "низкая влажность",
            "low pressure": "низкое давление",
            "high pressure": "высокое давление",
        }
        return ", ".join(labels.get(part, part) for part in parts).capitalize()
    return text


def tr_source(value: str) -> str:
    return SOURCE_LABEL.get(value, value)
