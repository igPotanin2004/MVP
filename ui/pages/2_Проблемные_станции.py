from __future__ import annotations

from datetime import timedelta

import pandas as pd
import streamlit as st

from ui.api_client import problem_stations, problem_stations_all_cities
from ui.components import (
    problems_page_selector,
    problems_station_map,
    problems_summary_cards,
    problems_table_styles,
)
from ui.i18n import tr_risk_label
from ui.layout import (
    PROBLEMS_PAGE_SIZE,
    boot_page,
    get_current_city,
    get_problems_filter,
    mount_city_nav_row,
    page_header_banner,
    set_problems_filter,
)


city_rows = boot_page("problems")


def _build_station_table(stations: pd.DataFrame) -> pd.DataFrame:
    table = stations.assign(
        risk_icon=stations["risk_label"].map(
            {"Почти пусто": "🔻", "Почти полна": "🔺", "Норма": "✅"}
        ).fillna("ℹ️")
    )
    return table[
        [
            "risk_icon",
            "station_name",
            "risk_label",
            "avg_free_bikes",
            "avg_occupancy",
        ]
    ].rename(
        columns={
            "risk_icon": "",
            "station_name": "Станция",
            "risk_label": "Риск",
            "avg_free_bikes": "Свободно",
            "avg_occupancy": "Заполненность",
        }
    )


@st.fragment
def problems_table_section(stations: pd.DataFrame) -> None:
    if stations.empty:
        st.success("✅ Нет станций в выбранной категории.")
        return

    table = _build_station_table(stations)
    total_rows = len(table)
    page = problems_page_selector(total_rows, PROBLEMS_PAGE_SIZE)
    start = page * PROBLEMS_PAGE_SIZE
    end = start + PROBLEMS_PAGE_SIZE
    page_table = table.iloc[start:end]

    st.table(
        page_table.style.format(
            {
                "Свободно": "{:.1f}",
                "Заполненность": "{:.1%}",
            }
        ).set_table_styles(problems_table_styles()),
    )


@st.fragment(run_every=timedelta(minutes=5))
def problems_live(city_rows: list[dict]) -> None:
    st.markdown('<div id="uf-problems-page"></div>', unsafe_allow_html=True)
    hero_c = mount_city_nav_row(city_rows, "uf_problems")
    city_label, city = get_current_city(city_rows)
    risk_filter_param = get_problems_filter()

    try:
        response = problem_stations(city, risk_filter_param)
    except Exception as exc:
        st.error(f"Не удалось загрузить станции: {exc}")
        return

    with hero_c:
        page_header_banner(
            city,
            city_label,
            "Проблемные станции",
            "Станции, которые могут потребовать внимания оператора",
            "⚠️",
            hour_iso=response.get("updated_at") or response["hour"],
        )

    stations = pd.DataFrame(response["items"])
    if not stations.empty:
        stations["risk_label"] = stations["risk_label"].map(tr_risk_label)

    st.markdown('<div id="uf-page-body-start"></div>', unsafe_allow_html=True)

    problems_summary_cards(
        risk_filter_param,
        stations=int(response["stations"]),
        nearly_empty=int(response["nearly_empty"]),
        nearly_full=int(response["nearly_full"]),
        on_select=set_problems_filter,
    )

    problems_table_section(stations)

    try:
        map_rows = problem_stations_all_cities(city_rows)
        map_stations = pd.DataFrame(map_rows)
    except Exception as exc:
        st.error(f"Не удалось загрузить карту: {exc}")
    else:
        problems_station_map(map_stations, focus_city=city, risk_filter=risk_filter_param)


problems_live(city_rows)
