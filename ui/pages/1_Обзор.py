from __future__ import annotations

from datetime import timedelta

import streamlit as st

from ui.api_client import overview
from ui.components import (
    assistant_message,
    metric_card,
    overview_hero_banner,
    risk_banner,
    section_title,
    weather_tablet,
)
from ui.data import format_percent
from ui.i18n import tr_risk_level, tr_weather_status
from ui.layout import boot_page, get_current_city, mount_overview_hero_nav


city_rows = boot_page("overview")


@st.fragment(run_every=timedelta(minutes=5))
def overview_live(city_rows: list[dict]) -> None:
    hero_c = mount_overview_hero_nav(city_rows)
    city_label, city = get_current_city(city_rows)

    try:
        kpis = overview(city)
    except Exception as exc:
        st.error(f"Не удалось загрузить обзор: {exc}")
        return

    risk = tr_risk_level(str(kpis["risk_level"]))
    with hero_c:
        overview_hero_banner(
            city,
            city_label,
            kpis.get("updated_at") or kpis["hour"],
            "Какая ситуация сейчас?",
            risk,
            show_arrows=False,
        )
    risk_banner(risk, f"Уровень риска: {risk}")

    st.markdown('<div id="uf-overview-dashboard"></div>', unsafe_allow_html=True)
    main_col, weather_col = st.columns([2.55, 1], gap="medium")

    with main_col:
        section_title("📊 Система")
        c1, c2, c3, c4, c5 = st.columns(5, gap="small")
        with c1:
            metric_card("📈", "Заполненность", format_percent(float(kpis["avg_occupancy"])))
        with c2:
            metric_card("🚲", "Свободные байки", f"{float(kpis['avg_free_bikes']):.1f}")
        with c3:
            metric_card("⚡", "Активность", f"{float(kpis['mean_activity']):.2f}")
        with c4:
            metric_card("⚠️", "Проблемные", format_percent(float(kpis["problem_station_share"])))
        with c5:
            metric_card("🌤️", "Погода", tr_weather_status(str(kpis["weather_status"])))

        if risk == "Высокий":
            assistant_message("Повышенный операционный риск — откройте раздел «Проблемные станции».")
        elif risk == "Средний":
            assistant_message("Умеренный риск — следите за балансом станций.")
        else:
            assistant_message("Система выглядит стабильно для выбранного города и часа.")

    with weather_col:
        weather_tablet(
            city_label,
            float(kpis["temperature_c"]),
            float(kpis["humidity_pct"]),
            float(kpis["precipitation_mm"]),
            float(kpis["wind_speed_ms"]),
            float(kpis["pressure_hpa"]),
            str(kpis["weather_status"]),
            fill_height=True,
        )


overview_live(city_rows)
