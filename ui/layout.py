from __future__ import annotations

import html
import os

import streamlit as st

from ui.api_client import ApiUnavailable, require_api, trigger_collect
from ui.components import (
    _CITY_NAV_SCRIPT,
    _HERO_ARROWS_HTML,
    city_hero_media,
    format_hour,
    inject_page_wallpaper,
    inject_styles,
)
from ui.data import CITY_ORDER


PAGES = [
    ("overview", "pages/1_Обзор.py", "overview", "Обзор", "📊"),
    ("problems", "pages/2_Проблемные_станции.py", "problems", "Проблемные станции", "⚠️"),
    ("forecast", "pages/3_Прогноз.py", "forecast", "Прогноз", "🔮"),
]

PROBLEMS_FILTER_KEYS = frozenset({"all", "nearly_empty", "nearly_full"})
PROBLEMS_PAGE_SIZE = 15

_PAGE_HEADER_GRADIENT = (
    "linear-gradient(135deg, rgba(30,58,138,0.78) 0%, rgba(15,23,42,0.62) 45%, rgba(49,46,129,0.82) 100%)"
)


def _ensure_city(city_rows: list[dict]) -> None:
    if "uf_city" not in st.session_state:
        st.session_state.uf_city = city_rows[0]["city"]


def get_current_city(city_rows: list[dict]) -> tuple[str, str]:
    _ensure_city(city_rows)
    city = st.session_state.uf_city
    if city not in {row["city"] for row in city_rows}:
        city = city_rows[0]["city"]
        st.session_state.uf_city = city
    city_label = next(row["city_label"] for row in city_rows if row["city"] == city)
    return city_label, city


def step_city(city_rows: list[dict], step: int) -> None:
    _ensure_city(city_rows)
    available = {row["city"] for row in city_rows}
    cities_list = [city for city in CITY_ORDER if city in available]
    if not cities_list:
        cities_list = [row["city"] for row in city_rows]
    current = st.session_state.uf_city
    if current not in cities_list:
        current = cities_list[0]
    idx = cities_list.index(current)
    st.session_state.uf_city = cities_list[(idx + step) % len(cities_list)]


def apply_city_step_query(city_rows: list[dict]) -> None:
    _ensure_city(city_rows)
    if "uf_city_step" not in st.query_params:
        return
    try:
        step = int(st.query_params["uf_city_step"])
    except ValueError:
        return
    cities = [row["city"] for row in city_rows]
    idx = cities.index(st.session_state.uf_city)
    st.session_state.uf_city = cities[(idx + step) % len(cities)]
    del st.query_params["uf_city_step"]
    st.rerun()


def render_api_offline(exc: Exception) -> None:
    st.error(f"API недоступен: {exc}")
    st.info("Запустите API: `poetry run uvicorn api.main:app --reload --port 8000`")


def boot_page(page_id: str) -> list[dict]:
    inject_styles()
    try:
        city_rows = require_api()
    except ApiUnavailable as exc:
        render_api_offline(exc)
        st.stop()
    if "uf_initial_collect_done" not in st.session_state:
        st.session_state.uf_initial_collect_done = True
        skip_boot_collect = os.getenv("URBANFLOW_SKIP_BOOT_COLLECT", "").lower() in ("1", "true", "yes")
        if not skip_boot_collect:
            try:
                trigger_collect()
            except Exception as exc:
                st.warning(f"Не удалось запустить обновление данных: {exc}")
    inject_page_wallpaper()
    render_page_nav(page_id)
    return city_rows


def render_page_nav(current: str) -> None:
    links: list[str] = []
    for page_id, _path, url_path, label, icon in PAGES:
        active = " is-active" if page_id == current else ""
        href = "/" if page_id == "overview" else f"/{url_path}"
        links.append(
            f'<a class="uf-top-nav-link{active}" href="{href}" target="_self">'
            f'<span class="uf-top-nav-icon">{icon}</span>'
            f'<span class="uf-top-nav-label">{html.escape(label)}</span>'
            f"</a>"
        )
    nav_html = (
        f'<nav id="uf-page-nav-bar" class="uf-page-nav-bar" aria-label="Навигация по разделам">'
        f'{"".join(links)}</nav>'
    )
    st.html(nav_html)


def render_app_header(current: str, city_rows: list[dict]) -> tuple[str, str]:
    render_page_nav(current)
    return get_current_city(city_rows)


def get_problems_filter() -> str:
    value = st.session_state.get("uf_problems_filter", "all")
    if value not in PROBLEMS_FILTER_KEYS:
        value = "all"
        st.session_state.uf_problems_filter = value
    return value


def set_problems_filter(filter_key: str) -> None:
    if filter_key not in PROBLEMS_FILTER_KEYS:
        return
    st.session_state.uf_problems_filter = filter_key
    st.session_state.uf_problems_page = 0
    st.session_state.pop("uf_problems_page_select", None)


def mount_city_nav_row(city_rows: list[dict], key_prefix: str):
    st.markdown('<div id="uf-hero-row-start"></div>', unsafe_allow_html=True)
    nav_l, hero_c, nav_r = st.columns([0.18, 12, 0.22], gap="small", vertical_alignment="center")
    with nav_l:
        st.button(
            "‹",
            key=f"{key_prefix}_city_prev",
            help="Предыдущий город",
            on_click=step_city,
            args=(city_rows, -1),
        )
    with nav_r:
        st.button(
            "›",
            key=f"{key_prefix}_city_next",
            help="Следующий город",
            on_click=step_city,
            args=(city_rows, 1),
        )
    return hero_c


def mount_overview_hero_nav(city_rows: list[dict]):
    return mount_city_nav_row(city_rows, "uf_overview")


def page_header_banner(
    city: str,
    city_label: str,
    title: str,
    subtitle: str,
    emoji: str = "🚲",
    hour_iso: str | None = None,
) -> None:
    image_b64, mime = city_hero_media(city)
    if hour_iso:
        meta_line = f"🏙️ {html.escape(city_label)} · 🕐 {html.escape(format_hour(hour_iso))}"
    else:
        meta_line = f"🏙️ {html.escape(city_label)}"
    st.markdown(
        f"""
        <div
            class="uf-page-header-nav"
            style="background-image: {_PAGE_HEADER_GRADIENT},
            url('data:{mime};base64,{image_b64}');"
        >
            <div class="uf-page-header-nav-content">
                <div class="uf-page-header-nav-title">{emoji} {html.escape(title)}</div>
                <div class="uf-page-header-nav-sub">{html.escape(subtitle)}</div>
                <div class="uf-page-header-nav-city">{meta_line}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_overview_hero_with_nav(
    city_rows: list[dict],
    city: str,
    city_label: str,
    hour_iso: str,
    status_text: str,
    risk: str,
) -> None:
    from ui.components import overview_hero_banner

    hero_c = mount_overview_hero_nav(city_rows)
    with hero_c:
        overview_hero_banner(city, city_label, hour_iso, status_text, risk, show_arrows=False)


def page_header_with_city_nav(
    city: str,
    city_label: str,
    title: str,
    subtitle: str,
    emoji: str = "🚲",
) -> None:
    image_b64, mime = city_hero_media(city)
    st.html(
        f"""
        {_CITY_NAV_SCRIPT}
        <div
            class="uf-page-header-nav"
            style="background-image: {_PAGE_HEADER_GRADIENT},
            url('data:{mime};base64,{image_b64}');"
        >
            {_HERO_ARROWS_HTML}
            <div class="uf-page-header-nav-content">
                <div class="uf-page-header-nav-title">{emoji} {html.escape(title)}</div>
                <div class="uf-page-header-nav-sub">{html.escape(subtitle)}</div>
                <div class="uf-page-header-nav-city">🏙️ {html.escape(city_label)}</div>
            </div>
        </div>
        """,
        width="stretch",
        unsafe_allow_javascript=True,
    )
