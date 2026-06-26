from __future__ import annotations

from datetime import timedelta

import streamlit as st

from ui.api_client import overview, predict
from ui.components import (
    forecast_metric_card,
    risk_banner,
    section_title,
)
from ui.i18n import DOW_NAMES, tr_risk_level, tr_weather_flags, tr_weather_impact
from ui.layout import boot_page, get_current_city, mount_city_nav_row, page_header_banner


city_rows = boot_page("forecast")

TEMP_MIN_C = 0.0
TEMP_MAX_C = 60.0
HUMIDITY_MIN_PCT = 0.0
HUMIDITY_MAX_PCT = 100.0
PRESSURE_MIN_HPA = 800.0
PRESSURE_MAX_HPA = 1100.0


@st.fragment(run_every=timedelta(minutes=5))
def forecast_live(city_rows: list[dict]) -> None:
    st.markdown('<div id="uf-forecast-page"></div>', unsafe_allow_html=True)
    hero_c = mount_city_nav_row(city_rows, "uf_forecast")
    city_label, city = get_current_city(city_rows)

    try:
        defaults = overview(city)
    except Exception as exc:
        st.error(f"Не удалось загрузить текущие значения: {exc}")
        return

    with hero_c:
        page_header_banner(
            city,
            city_label,
            "Прогноз",
            "Прогноз активности и риска проблемных станций на +1 час",
            "🔮",
            hour_iso=defaults.get("updated_at") or defaults["hour"],
        )

    st.markdown('<div id="uf-page-body-start"></div>', unsafe_allow_html=True)

    st.markdown('<div class="uf-form-panel">', unsafe_allow_html=True)
    section_title("🌦️ Параметры прогноза")

    with st.form("uf_forecast_form", clear_on_submit=False, border=False):
        col1, col2, col3 = st.columns(3)
        hour = col1.slider("🕐 Час", 0, 23, 8, help="Время суток — один из сильнейших факторов прогноза.")
        dow = col2.selectbox(
            "📅 День недели",
            range(7),
            index=1,
            format_func=lambda i: DOW_NAMES[i],
            help="Будни и выходные ведут себя по-разному.",
        )
        temperature_c = col3.number_input(
            "🌡️ Температура, °C",
            min_value=TEMP_MIN_C,
            max_value=TEMP_MAX_C,
            value=float(defaults["temperature_c"]),
            step=0.5,
            help=f"Диапазон {TEMP_MIN_C:.0f}…{TEMP_MAX_C:.0f} °C. Выше 28°C — флаг «жара». Отрицательные значения не поддерживаются.",
        )

        col4, col5, col6, col7 = st.columns(4)
        precipitation_mm = col4.number_input(
            "🌧️ Осадки, мм",
            min_value=0.0,
            value=float(defaults["precipitation_mm"]),
            step=0.1,
            help="Дождь снижает активность; >0.1 мм — флаг дождя.",
        )
        wind_speed_ms = col5.number_input(
            "💨 Ветер, м/с",
            min_value=0.0,
            value=float(defaults["wind_speed_ms"]),
            step=0.1,
            help="Сильный ветер (>7 м/с) повышает риск и отображается в факторах.",
        )
        humidity_pct = col6.number_input(
            "💧 Влажность, %",
            min_value=HUMIDITY_MIN_PCT,
            max_value=HUMIDITY_MAX_PCT,
            value=float(defaults["humidity_pct"]),
            step=1.0,
            help="Учитывается моделью. ≥80% или ≤40% — в карточке «Факторы».",
        )
        pressure_hpa = col7.number_input(
            "🧭 Давление, гПа",
            min_value=PRESSURE_MIN_HPA,
            max_value=PRESSURE_MAX_HPA,
            value=float(defaults["pressure_hpa"]),
            step=1.0,
            help=f"Учитывается моделью. ≤1000 или ≥1020 гПа — в карточке «Факторы».",
        )

        st.markdown('<div id="uf-forecast-submit-marker"></div>', unsafe_allow_html=True)
        submitted = st.form_submit_button(
            "🔮 Получить прогноз",
            type="primary",
            use_container_width=True,
        )

    st.markdown("</div>", unsafe_allow_html=True)

    if submitted:
        payload = {
            "city": city,
            "temperature_c": temperature_c,
            "humidity_pct": humidity_pct,
            "precipitation_mm": precipitation_mm,
            "wind_speed_ms": wind_speed_ms,
            "pressure_hpa": pressure_hpa,
            "hour": hour,
            "dow": dow,
            "current_mean_activity": float(defaults["mean_activity"]),
            "current_problem_station_share": float(defaults["problem_station_share"]),
        }
        try:
            with st.spinner("Считаем прогноз..."):
                result = predict(payload)
        except Exception as exc:
            st.error(f"API прогноза недоступен: {exc}")
            st.info("Запустите API: `poetry run uvicorn api.main:app --reload --port 8000`")
        else:
            risk = tr_risk_level(result["risk_level"])
            risk_banner(risk, f"Прогнозируемый риск: {risk}")

            section_title("📊 Результат")
            st.markdown('<div id="uf-forecast-results"></div>', unsafe_allow_html=True)
            p1, p2, p3, p4 = st.columns(4, gap="medium")
            with p1:
                forecast_metric_card(
                    "⚡",
                    "Активность +1ч",
                    f"{result['predicted_city_activity']:.3f}",
                )
            with p2:
                forecast_metric_card(
                    "⚠️",
                    "Риск станций +1ч",
                    f"{result['predicted_problem_station_share'] * 100:.1f}%",
                )
            with p3:
                forecast_metric_card(
                    "🌦️",
                    "Влияние погоды",
                    tr_weather_impact(result["weather_impact"]),
                    note=f"Факторы: {tr_weather_flags(result['weather_flags'])}",
                )
            with p4:
                forecast_metric_card("🤖", "Модель", result["model_version"])
    else:
        st.info("Задайте погодные параметры и нажмите «Получить прогноз».")


forecast_live(city_rows)
