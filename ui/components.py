from __future__ import annotations

import base64
import html
import json
import json
from datetime import datetime
from zoneinfo import ZoneInfo
from functools import lru_cache
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as html_components

from ui.data import CITY_COORDS, PROBLEMS_MAP_ZOOM

_ASSETS_DIR = Path(__file__).resolve().parent / "assets"
_WALLPAPER_PATH = _ASSETS_DIR / "page-wallpaper.jpeg"


GLOBAL_CSS = """
<style>
    .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stAppViewContainer"] > section.main,
    [data-testid="stAppViewContainer"] > section.main > div {
        background-color: #0e1117 !important;
    }
    .block-container {
        padding-top: 0.5rem !important;
        max-width: 1265px;
        overflow: visible !important;
    }
    [data-testid="stAppViewContainer"] > section.main {
        padding-top: 0 !important;
    }
    [data-testid="stAppViewContainer"] > section.main > div {
        padding-top: 0 !important;
        overflow: visible !important;
    }
    [data-testid="stMain"] {
        padding-top: 0 !important;
    }
    [data-testid="stMainBlock"] { overflow: visible !important; }
    .uf-assistant-gap { display: block; height: 0.85rem; width: 100%; }
    [data-testid="stSidebar"],
    [data-testid="stSidebarNav"],
    [data-testid="collapsedControl"] {
        display: none !important;
    }
    [data-testid="stHeader"],
    [data-testid="stToolbar"],
    [data-testid="stDecoration"],
    .stAppDeployButton,
    #MainMenu {
        display: none !important;
    }
    footer {
        visibility: hidden !important;
    }
    .uf-shell-nav { margin-bottom: 0.75rem; }
    .uf-page-nav-bar {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 0.85rem;
        margin-bottom: 0.85rem;
        width: 100%;
    }
    .uf-top-nav-link {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 0.3rem;
        min-height: 2.9rem;
        padding: 0.5rem 0.75rem;
        border-radius: 14px;
        font-size: clamp(0.9rem, 1.7vw, 1.6rem) !important;
        font-weight: 800 !important;
        line-height: 1.12;
        text-decoration: none !important;
        color: #e2e8f0 !important;
        background: linear-gradient(145deg, #1e293b 0%, #111827 100%);
        border: 1px solid rgba(148, 163, 184, 0.22);
        box-sizing: border-box;
        text-align: center;
        transition: box-shadow 0.2s ease, border-color 0.2s ease, background 0.2s ease;
    }
    .uf-top-nav-link:hover {
        border-color: rgba(56, 189, 248, 0.45);
        box-shadow: 0 6px 18px rgba(37, 99, 235, 0.22);
        color: #f8fafc !important;
    }
    .uf-top-nav-link.is-active {
        color: #ffffff !important;
        background: #ff4b4b;
        border-color: rgba(255, 75, 75, 0.85);
        box-shadow: 0 8px 22px rgba(255, 75, 75, 0.28);
    }
    .uf-top-nav-icon,
    .uf-top-nav-label {
        font-size: inherit !important;
        font-weight: inherit !important;
        line-height: inherit !important;
    }
    .uf-page-tab {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 0.45rem;
        padding: 0.55rem 0.65rem;
        border-radius: 14px;
        background: linear-gradient(145deg, #1e293b 0%, #111827 100%);
        border: 1px solid rgba(148, 163, 184, 0.14);
        margin-bottom: 0.35rem;
        transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
    }
    .uf-page-tab.is-active {
        border-color: rgba(56, 189, 248, 0.55);
        box-shadow: 0 0 0 1px rgba(56, 189, 248, 0.25), 0 8px 22px rgba(37, 99, 235, 0.22);
        transform: translateY(-1px);
    }
    .uf-page-tab-icon { font-size: 1.1rem; }
    .uf-page-tab-label { color: #e2e8f0; font-size: 0.86rem; font-weight: 600; }
    .uf-city-grid-label {
        color: #94a3b8;
        font-size: 0.78rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        margin: 0.35rem 0 0.55rem;
        font-weight: 600;
    }
    .uf-city-card {
        position: relative;
        border-radius: 16px;
        overflow: hidden;
        min-height: 92px;
        border: 1px solid rgba(148, 163, 184, 0.16);
        margin-bottom: 0.35rem;
        transition: transform 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease;
    }
    .uf-city-card.is-active {
        border-color: rgba(56, 189, 248, 0.6);
        box-shadow: 0 10px 26px rgba(37, 99, 235, 0.28);
        transform: translateY(-2px) scale(1.01);
    }
    .uf-city-card-bg {
        position: absolute;
        inset: 0;
        background-size: cover;
        background-position: center;
        transition: transform 0.35s ease;
    }
    .uf-city-card.is-active .uf-city-card-bg { transform: scale(1.05); }
    .uf-city-card-name {
        position: relative;
        z-index: 1;
        color: #f8fafc;
        font-size: 0.9rem;
        font-weight: 700;
        padding: 0.65rem 0.75rem;
        text-shadow: 0 2px 10px rgba(0, 0, 0, 0.55);
    }
    .uf-page-header-nav {
        position: relative;
        border-radius: 16px;
        overflow: hidden;
        min-height: 108px;
        background-size: cover;
        background-position: center;
        padding: 0.9rem 3.25rem;
        border: 1px solid rgba(147, 197, 253, 0.2);
        box-shadow: 0 12px 28px rgba(0, 0, 0, 0.28);
        animation: uf-fade-in 0.45s ease;
    }
    .uf-page-header-nav-content {
        position: relative;
        z-index: 1;
    }
    .uf-page-header-nav-title {
        color: #f8fafc;
        font-size: 1.1rem;
        font-weight: 700;
        display: flex;
        align-items: center;
        gap: 0.45rem;
    }
    .uf-page-header-nav-sub {
        color: #cbd5e1;
        font-size: 0.86rem;
        margin-top: 0.2rem;
    }
    .uf-page-header-nav-city {
        color: rgba(248, 250, 252, 0.9);
        font-size: 0.78rem;
        margin-top: 0.45rem;
        font-weight: 600;
    }
    .uf-hero-nav-host { margin-bottom: 1rem; }
    .uf-page-header-nav-host { margin: 0.75rem 0 1rem; }
    .uf-hero {
        background: linear-gradient(120deg, #1d4ed8 0%, #7c3aed 55%, #0ea5e9 100%);
        border-radius: 18px;
        padding: 1.4rem 1.6rem;
        margin-bottom: 1.2rem;
        color: white;
        box-shadow: 0 10px 30px rgba(37, 99, 235, 0.25);
    }
    .uf-hero h1 { margin: 0; font-size: 1.6rem; font-weight: 700; }
    .uf-hero p { margin: 0.35rem 0 0; opacity: 0.92; font-size: 0.95rem; }
    .uf-card {
        background: linear-gradient(145deg, #1e293b 0%, #111827 100%);
        border-radius: 14px;
        padding: 1.15rem 1.15rem;
        min-height: 112px;
        border: 1px solid rgba(148, 163, 184, 0.12);
        box-shadow: 0 7px 18px rgba(0, 0, 0, 0.22);
    }
    .uf-card-icon { font-size: 1.7rem; margin-bottom: 0.4rem; }
    .uf-card-label {
        color: #94a3b8;
        font-size: 1rem;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-bottom: 0.35rem;
        line-height: 1.25;
    }
    .uf-card-value { color: #f8fafc; font-size: 1.72rem; font-weight: 700; line-height: 1.2; }
    .uf-card-note {
        color: #94a3b8;
        font-size: 0.92rem;
        margin-top: 0.4rem;
        line-height: 1.35;
    }
    .uf-card-delta {
        color: #4ade80;
        font-size: 1rem;
        font-weight: 700;
        margin-top: 0.3rem;
        line-height: 1.2;
        min-height: 1.2rem;
    }
    .uf-card.uf-card--forecast {
        width: 100%;
        height: clamp(168px, 17vh, 196px);
        min-height: clamp(168px, 17vh, 196px);
        max-height: clamp(168px, 17vh, 196px);
        box-sizing: border-box;
        display: flex;
        flex-direction: column;
        justify-content: flex-start;
        overflow: hidden;
    }
    .uf-card.uf-card--forecast .uf-card-value {
        font-size: 1.45rem;
        line-height: 1.15;
        display: -webkit-box;
        -webkit-line-clamp: 2;
        -webkit-box-orient: vertical;
        overflow: hidden;
        word-break: break-word;
    }
    .uf-card.uf-card--forecast .uf-card-note {
        min-height: 1.35rem;
        display: -webkit-box;
        -webkit-line-clamp: 1;
        -webkit-box-orient: vertical;
        overflow: hidden;
    }
    .uf-card.uf-card--forecast .uf-card-delta--placeholder {
        visibility: hidden;
    }
    div[data-testid="stElementContainer"]:has(#uf-forecast-results)
        + div[data-testid="stElementContainer"] [data-testid="stHorizontalBlock"] {
        align-items: stretch !important;
    }
    div[data-testid="stElementContainer"]:has(#uf-forecast-results)
        + div[data-testid="stElementContainer"] [data-testid="column"] {
        display: flex !important;
        flex-direction: column !important;
    }
    div[data-testid="stElementContainer"]:has(#uf-forecast-results)
        + div[data-testid="stElementContainer"] [data-testid="column"]
        > div[data-testid="stVerticalBlock"] {
        flex: 1 !important;
        width: 100% !important;
    }
    div[data-testid="stElementContainer"]:has(#uf-forecast-results)
        + div[data-testid="stElementContainer"] .uf-card--forecast {
        flex: 1;
    }
    .uf-metric-filter-row {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 0.85rem;
        width: 100%;
        margin-bottom: 0.35rem;
    }
    .uf-metric-filter-card {
        display: flex;
        flex-direction: column;
        justify-content: center;
        min-height: clamp(108px, 12vh, 138px);
        padding: 1.1rem 1rem;
        border-radius: 14px;
        background: linear-gradient(145deg, #1e293b 0%, #111827 100%);
        border: 1px solid rgba(148, 163, 184, 0.12);
        box-shadow: 0 7px 18px rgba(0, 0, 0, 0.22);
        text-decoration: none !important;
        color: inherit !important;
        cursor: pointer;
        transition: border-color 0.2s ease, box-shadow 0.2s ease, transform 0.15s ease;
        box-sizing: border-box;
    }
    .uf-metric-filter-card:hover {
        transform: translateY(-1px);
    }
    .uf-metric-filter-slot--all .uf-metric-filter-card {
        border-color: rgba(59, 130, 246, 0.3);
        background: linear-gradient(145deg, rgba(30, 64, 175, 0.34) 0%, #111827 100%);
    }
    .uf-metric-filter-slot--empty .uf-metric-filter-card {
        border-color: rgba(34, 197, 94, 0.3);
        background: linear-gradient(145deg, rgba(21, 128, 61, 0.34) 0%, #111827 100%);
    }
    .uf-metric-filter-slot--full .uf-metric-filter-card {
        border-color: rgba(239, 68, 68, 0.3);
        background: linear-gradient(145deg, rgba(185, 28, 28, 0.34) 0%, #111827 100%);
    }
    .uf-metric-filter-slot--all .uf-card-label { color: rgba(147, 197, 253, 0.95); }
    .uf-metric-filter-slot--empty .uf-card-label { color: rgba(134, 239, 172, 0.95); }
    .uf-metric-filter-slot--full .uf-card-label { color: rgba(252, 165, 165, 0.95); }
    .uf-metric-filter-slot--all.is-active .uf-metric-filter-card {
        border-color: rgba(59, 130, 246, 0.85);
        box-shadow: 0 0 0 1px rgba(59, 130, 246, 0.45), 0 12px 26px rgba(59, 130, 246, 0.24);
        transform: translateY(-1px);
    }
    .uf-metric-filter-slot--empty.is-active .uf-metric-filter-card {
        border-color: rgba(34, 197, 94, 0.85);
        box-shadow: 0 0 0 1px rgba(34, 197, 94, 0.45), 0 12px 26px rgba(34, 197, 94, 0.24);
        transform: translateY(-1px);
    }
    .uf-metric-filter-slot--full.is-active .uf-metric-filter-card {
        border-color: rgba(239, 68, 68, 0.85);
        box-shadow: 0 0 0 1px rgba(239, 68, 68, 0.45), 0 12px 26px rgba(239, 68, 68, 0.24);
        transform: translateY(-1px);
    }
    .uf-metric-filter-card.is-active,
    .uf-metric-filter-slot.is-active .uf-metric-filter-card {
        transform: translateY(-1px);
    }
    .uf-metric-filter-card .uf-card-icon { font-size: 1.7rem; margin-bottom: 0.4rem; }
    .uf-metric-filter-card .uf-card-label {
        color: #94a3b8;
        font-size: 1rem;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-bottom: 0.35rem;
        line-height: 1.25;
    }
    .uf-metric-filter-card .uf-card-value {
        color: #f8fafc;
        font-size: 1.72rem;
        font-weight: 700;
        line-height: 1.2;
    }
    .uf-metric-filter-slot {
        position: relative;
        width: 100%;
    }
    .uf-metric-filter-slot .uf-metric-filter-card {
        pointer-events: none;
    }
    div[data-testid="stElementContainer"]:has(.uf-metric-filter-slot)
        + div[data-testid="stElementContainer"] {
        position: absolute !important;
        top: 0 !important;
        left: 0 !important;
        right: 0 !important;
        height: clamp(108px, 12vh, 138px) !important;
        z-index: 2 !important;
        margin: 0 !important;
        padding: 0 !important;
    }
    div[data-testid="stElementContainer"]:has(.uf-metric-filter-slot)
        + div[data-testid="stElementContainer"] button {
        width: 100% !important;
        height: 100% !important;
        min-height: clamp(108px, 12vh, 138px) !important;
        opacity: 0 !important;
        cursor: pointer !important;
        margin: 0 !important;
        padding: 0 !important;
        border: none !important;
        color: transparent !important;
    }
    div[data-testid="stElementContainer"]:has(.uf-metric-filter-slot)
        + div[data-testid="stElementContainer"] button p {
        opacity: 0 !important;
        font-size: 0 !important;
        margin: 0 !important;
    }
    div[data-testid="stColumn"]:has(.uf-metric-filter-slot) > div[data-testid="stVerticalBlock"] {
        position: relative !important;
    }
    .uf-problems-page-select {
        max-width: 220px;
        margin-bottom: 0.65rem;
    }
    .uf-map-legend {
        display: flex;
        flex-wrap: wrap;
        gap: 1rem 1.35rem;
        margin: 0 0 0.75rem;
    }
    .uf-map-legend-item {
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        color: #cbd5e1;
        font-size: 0.98rem;
        font-weight: 600;
    }
    .uf-map-legend-dot {
        width: 0.8rem;
        height: 0.8rem;
        border-radius: 50%;
        box-shadow: 0 0 0 1px rgba(255, 255, 255, 0.18);
    }
    .uf-risk {
        border-radius: 14px;
        padding: 0.92rem 1.27rem;
        margin: 0.98rem 0 1.15rem;
        font-weight: 600;
        font-size: 1.16rem;
        display: flex;
        align-items: center;
        gap: 0.63rem;
    }
    .uf-risk-high {
        background: linear-gradient(90deg, rgba(239,68,68,0.22), rgba(127,29,29,0.35));
        border: 1px solid rgba(248,113,113,0.45);
        color: #fecaca;
    }
    .uf-risk-medium {
        background: linear-gradient(90deg, rgba(245,158,11,0.2), rgba(120,53,15,0.32));
        border: 1px solid rgba(251,191,36,0.4);
        color: #fde68a;
    }
    .uf-risk-low {
        background: linear-gradient(90deg, rgba(34,197,94,0.2), rgba(20,83,45,0.32));
        border: 1px solid rgba(74,222,128,0.4);
        color: #bbf7d0;
    }
    .uf-status {
        background: #0f172a;
        border-left: 4px solid #38bdf8;
        border-radius: 10px;
        padding: 0.85rem 1rem;
        color: #cbd5e1;
        margin-top: 0.5rem;
    }
    .uf-section-title {
        color: #e2e8f0;
        font-size: 1.24rem;
        font-weight: 600;
        margin: 1.15rem 0 0.7rem;
    }
    .uf-model-box {
        background: #111827;
        border: 1px solid rgba(148,163,184,0.15);
        border-radius: 12px;
        padding: 0.8rem 1rem;
        margin-bottom: 0.6rem;
    }
    .uf-overview-hero {
        position: relative;
        border-radius: 20px;
        overflow: hidden;
        min-height: 230px;
        background-size: cover;
        background-position: center 35%;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        text-align: center;
        padding: 2.53rem 3.5rem;
        margin-bottom: 1.15rem;
        box-shadow: 0 16px 37px rgba(0, 0, 0, 0.34);
        animation: uf-fade-in 0.5s ease;
    }
    .uf-overview-hero-content {
        position: relative;
        z-index: 1;
        max-width: 900px;
    }
    .uf-hero-arrow {
        position: absolute;
        top: 50%;
        transform: translateY(-50%);
        z-index: 2;
        width: 44px;
        height: 44px;
        border-radius: 50%;
        border: 1px solid rgba(255, 255, 255, 0.35);
        background: rgba(15, 23, 42, 0.58);
        color: #f8fafc;
        font-size: 1.45rem;
        line-height: 1;
        cursor: pointer;
        backdrop-filter: blur(5px);
        transition: background 0.2s ease, transform 0.2s ease;
        text-decoration: none;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        box-sizing: border-box;
    }
    .uf-hero-arrow--left { left: 0.85rem; }
    .uf-hero-arrow--right { right: 0.85rem; }
    .uf-hero-arrow:hover {
        background: rgba(30, 41, 59, 0.9);
        transform: translateY(-50%) scale(1.06);
    }
    .uf-overview-hero-title {
        color: #ffffff;
        font-size: clamp(1.55rem, 3.2vw, 2.3rem);
        font-weight: 700;
        line-height: 1.25;
        max-width: 900px;
        text-shadow: 0 2px 18px rgba(0, 0, 0, 0.55);
        margin: 0;
    }
    .uf-overview-hero-meta {
        color: rgba(248, 250, 252, 0.88);
        font-size: 0.98rem;
        margin-top: 0.75rem;
        text-shadow: 0 1px 10px rgba(0, 0, 0, 0.5);
    }
    .uf-weather-tablet {
        background: linear-gradient(180deg, #1e3a8a 0%, #312e81 48%, #1e1b4b 100%);
        border-radius: 20px;
        padding: 1.04rem 0.86rem 0.92rem;
        border: 1px solid rgba(147, 197, 253, 0.18);
        box-shadow: 0 14px 30px rgba(30, 58, 138, 0.34);
        max-width: 230px;
        margin: 1.72rem auto 0;
    }
    :root {
        --uf-wallpaper-w: min(20vw, 360px);
        --uf-weather-panel-h: max(319px, calc((100dvh - clamp(390px, 41vh, 500px)) * 0.76));
    }
    [data-testid="stAppViewContainer"]:has(#uf-wallpaper-marker) section.main > div {
        max-width: none !important;
        width: 100% !important;
        padding-left: 0 !important;
        padding-right: 0 !important;
    }
    [data-testid="stAppViewContainer"]:has(#uf-wallpaper-marker) [data-testid="stMain"] {
        margin-left: var(--uf-wallpaper-w) !important;
        margin-right: var(--uf-wallpaper-w) !important;
        width: calc(100vw - 2 * var(--uf-wallpaper-w)) !important;
        max-width: none !important;
        padding-left: 1.1rem !important;
        padding-right: 1.1rem !important;
        box-sizing: border-box !important;
    }
    .block-container:has(#uf-wallpaper-marker) {
        margin-left: 0 !important;
        margin-right: 0 !important;
        padding-left: 0 !important;
        padding-right: 0 !important;
        padding-top: 0.5rem !important;
        padding-bottom: 2.75rem !important;
        max-width: none !important;
        width: 100% !important;
        min-height: 100dvh;
        box-sizing: border-box !important;
        position: relative;
        z-index: 1;
    }
    .block-container:has(#uf-wallpaper-marker) .uf-overview-hero {
        min-height: clamp(280px, 30vh, 400px);
        padding: 2.75rem 2rem 2.75rem 1.1rem;
        margin-bottom: 0.9rem;
        align-items: flex-start;
        text-align: left;
    }
    .block-container:has(#uf-wallpaper-marker) .uf-overview-hero-content {
        max-width: none;
        width: 100%;
    }
    .block-container:has(#uf-wallpaper-marker) .uf-overview-hero-title,
    .block-container:has(#uf-wallpaper-marker) .uf-overview-hero-meta {
        text-align: left;
    }
    .block-container:has(#uf-wallpaper-marker) .uf-risk {
        margin-top: 0.65rem;
        margin-bottom: 0.85rem;
    }
    .block-container:has(#uf-wallpaper-marker) .uf-section-title {
        margin-top: 0.35rem;
        margin-bottom: 0.65rem;
    }
    .block-container:has(#uf-wallpaper-marker) .uf-card {
        min-height: clamp(108px, 12vh, 138px);
        padding: 1.1rem 1rem;
    }
    .block-container:has(#uf-wallpaper-marker) .uf-weather-tablet {
        max-width: none;
        width: 100%;
        min-height: 100%;
        height: 100%;
        margin: 0;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        padding: 1.25rem 1rem;
    }
    .block-container:has(#uf-wallpaper-marker) .uf-wt-metrics {
        flex: 1;
        justify-content: space-evenly;
        gap: 0.65rem;
        margin-top: 0.75rem;
    }
    div[data-testid="stElementContainer"]:has(#uf-overview-dashboard)
        + div[data-testid="stElementContainer"] [data-testid="stHorizontalBlock"] {
        align-items: flex-start !important;
    }
    div[data-testid="stElementContainer"]:has(#uf-overview-dashboard)
        + div[data-testid="stElementContainer"] [data-testid="column"]:last-child {
        min-height: var(--uf-weather-panel-h) !important;
    }
    div[data-testid="stElementContainer"]:has(#uf-overview-dashboard)
        + div[data-testid="stElementContainer"] [data-testid="column"] {
        display: flex !important;
        flex-direction: column !important;
    }
    div[data-testid="stElementContainer"]:has(#uf-overview-dashboard)
        + div[data-testid="stElementContainer"] [data-testid="column"]:first-child
        > div[data-testid="stVerticalBlock"] {
        justify-content: flex-start !important;
    }
    div[data-testid="stElementContainer"]:has(#uf-overview-dashboard)
        + div[data-testid="stElementContainer"] [data-testid="column"]:last-child
        > div[data-testid="stVerticalBlock"] {
        flex: 1 !important;
        display: flex !important;
        flex-direction: column !important;
        height: 100% !important;
        min-height: 100% !important;
    }
    div[data-testid="stElementContainer"]:has(#uf-overview-dashboard)
        + div[data-testid="stElementContainer"] [data-testid="column"]:last-child
        > div[data-testid="stVerticalBlock"]
        > div[data-testid="stElementContainer"] {
        flex: 1 !important;
        display: flex !important;
        flex-direction: column !important;
        height: 100% !important;
    }
    div[data-testid="stElementContainer"]:has(#uf-overview-dashboard)
        + div[data-testid="stElementContainer"] [data-testid="column"]:last-child
        .uf-weather-tablet {
        flex: 1 !important;
        min-height: 100% !important;
    }
    .block-container:has(#uf-wallpaper-marker) .uf-weather-tablet--fill,
    .block-container:has(#uf-wallpaper-marker) .uf-weather-fill-host {
        min-height: var(--uf-weather-panel-h) !important;
        max-height: var(--uf-weather-panel-h) !important;
    }
    .uf-weather-fill-host {
        display: flex;
        flex-direction: column;
        flex: 1 1 auto;
        width: 100%;
        height: 100%;
        min-height: 100%;
    }
    .block-container:has(#uf-wallpaper-marker) .uf-weather-tablet--fill {
        flex: 1 1 auto;
        height: 100% !important;
    }
    div[data-testid="stElementContainer"]:has(#uf-hero-row-start)
        + div[data-testid="stElementContainer"] [data-testid="stHorizontalBlock"] {
        align-items: center !important;
        gap: 0 !important;
    }
    div[data-testid="stElementContainer"]:has(#uf-hero-row-start)
        + div[data-testid="stElementContainer"] [data-testid="column"]:first-child {
        display: flex !important;
        align-items: center !important;
        justify-content: flex-end !important;
        flex: 0 0 48px !important;
        width: 48px !important;
        min-width: 48px !important;
        max-width: 48px !important;
        padding-right: 0 !important;
        margin-right: 0 !important;
    }
    div[data-testid="stElementContainer"]:has(#uf-hero-row-start)
        + div[data-testid="stElementContainer"] [data-testid="column"]:nth-child(2) {
        flex: 1 1 auto !important;
        min-width: 0 !important;
        padding-left: 0 !important;
        margin-left: 0 !important;
    }
    div[data-testid="stElementContainer"]:has(#uf-hero-row-start)
        + div[data-testid="stElementContainer"] [data-testid="column"]:nth-child(2)
        > div[data-testid="stVerticalBlock"],
    div[data-testid="stElementContainer"]:has(#uf-hero-row-start)
        + div[data-testid="stElementContainer"] [data-testid="column"]:nth-child(2)
        div[data-testid="stElementContainer"] {
        padding-left: 0 !important;
        margin-left: 0 !important;
    }
    div[data-testid="stElementContainer"]:has(#uf-hero-row-start)
        + div[data-testid="stElementContainer"] [data-testid="column"]:nth-child(2)
        iframe,
    div[data-testid="stElementContainer"]:has(#uf-hero-row-start)
        + div[data-testid="stElementContainer"] [data-testid="column"]:nth-child(2)
        [data-testid="stHtml"] {
        margin: 0 !important;
        padding: 0 !important;
        display: block !important;
        width: 100% !important;
    }
    div[data-testid="stElementContainer"]:has(#uf-hero-row-start)
        + div[data-testid="stElementContainer"] [data-testid="column"]:last-child {
        display: flex !important;
        align-items: center !important;
        justify-content: flex-end !important;
        flex: 0 0 48px !important;
        width: 48px !important;
        min-width: 48px !important;
        max-width: 48px !important;
        padding-right: 0 !important;
        margin-right: -0.15rem !important;
    }
    div[data-testid="stElementContainer"]:has(#uf-hero-row-start)
        + div[data-testid="stElementContainer"] button {
        width: 44px !important;
        min-width: 44px !important;
        height: 44px !important;
        border-radius: 50% !important;
        padding: 0 !important;
        font-size: 1.45rem !important;
        line-height: 1 !important;
        border: 1px solid rgba(255, 255, 255, 0.35) !important;
        background: rgba(15, 23, 42, 0.72) !important;
        color: #f8fafc !important;
        backdrop-filter: blur(5px);
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.28);
    }
    .block-container:has(#uf-wallpaper-marker) .uf-assistant {
        margin-top: 2.75rem;
        margin-bottom: 0.5rem;
    }
    .block-container:has(#uf-wallpaper-marker) [data-testid="stCaptionContainer"] {
        font-size: 1rem !important;
    }
    .block-container:has(#uf-wallpaper-marker) .uf-status {
        font-size: 1.05rem;
        line-height: 1.45;
    }
    .block-container:has(#uf-problems-page) [data-testid="stCaptionContainer"],
    .block-container:has(#uf-problems-page) [data-testid="stCaptionContainer"] p {
        font-size: 1.08rem !important;
        line-height: 1.45 !important;
    }
    .block-container:has(#uf-problems-page) .uf-metric-filter-card {
        min-height: clamp(108px, 12vh, 138px);
        padding: 1.1rem 1rem;
    }
    .block-container:has(#uf-problems-page) .uf-metric-filter-card .uf-card-icon {
        font-size: 1.7rem;
    }
    .block-container:has(#uf-problems-page) [data-testid="stTable"] table,
    .block-container:has(#uf-problems-page) [data-testid="stTable"] th,
    .block-container:has(#uf-problems-page) [data-testid="stTable"] td {
        font-size: 1.05rem !important;
    }
    .block-container:has(#uf-problems-page) [data-testid="stDataFrame"],
    .block-container:has(#uf-problems-page) [data-testid="stDataFrame"] table,
    .block-container:has(#uf-problems-page) [data-testid="stDataFrame"] th,
    .block-container:has(#uf-problems-page) [data-testid="stDataFrame"] td,
    .block-container:has(#uf-problems-page) [data-testid="stDataFrame"] [role="columnheader"],
    .block-container:has(#uf-problems-page) [data-testid="stDataFrame"] [role="gridcell"] {
        font-size: 1.05rem !important;
    }
    .block-container:has(#uf-problems-page) [data-testid="stAlert"] p,
    .block-container:has(#uf-problems-page) [data-testid="stNotification"] p {
        font-size: 1.05rem !important;
        line-height: 1.45 !important;
    }
    .block-container:has(#uf-problems-page) .uf-section-title {
        font-size: 1.24rem;
    }
    .block-container:has(#uf-problems-page) .uf-metric-filter-card .uf-card-label {
        font-size: 1rem;
    }
    .block-container:has(#uf-problems-page) .uf-metric-filter-card .uf-card-value {
        font-size: 1.72rem;
    }
    .block-container:has(#uf-wallpaper-marker) .uf-page-header-nav {
        min-height: clamp(280px, 30vh, 400px);
        padding: 2.75rem 2rem 2.75rem 0.55rem;
        width: 100%;
        box-sizing: border-box;
        border-radius: 20px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: flex-start;
        margin-bottom: 0.9rem;
        background-position: center 35%;
        box-shadow: 0 16px 37px rgba(0, 0, 0, 0.34);
    }
    .block-container:has(#uf-wallpaper-marker) .uf-page-header-nav-title {
        font-size: clamp(1.55rem, 3.2vw, 2.3rem);
        line-height: 1.25;
    }
    .block-container:has(#uf-wallpaper-marker) .uf-page-header-nav-sub {
        font-size: 0.98rem;
        margin-top: 0.75rem;
        line-height: 1.35;
    }
    .block-container:has(#uf-wallpaper-marker) .uf-page-header-nav-city {
        font-size: 0.98rem;
        margin-top: 0.75rem;
    }
    .block-container:has(#uf-wallpaper-marker) .uf-filter-panel,
    .block-container:has(#uf-wallpaper-marker) .uf-form-panel,
    .block-container:has(#uf-wallpaper-marker) .uf-model-panel,
    .block-container:has(#uf-wallpaper-marker) .uf-status {
        width: 100%;
        box-sizing: border-box;
    }
    .block-container:has(#uf-wallpaper-marker) [data-testid="stHorizontalBlock"] {
        width: 100% !important;
    }
    .block-container:has(#uf-wallpaper-marker) [data-testid="stDataFrame"],
    .block-container:has(#uf-wallpaper-marker) [data-testid="stDataFrame"] > div {
        width: 100% !important;
    }
    .block-container:has(#uf-wallpaper-marker) [data-testid="stDataFrame"] > div {
        min-height: clamp(300px, 38vh, 480px) !important;
    }
    .block-container:has(#uf-wallpaper-marker) [data-testid="stDeckGlChart"] {
        min-height: clamp(280px, 34vh, 440px) !important;
        height: clamp(280px, 34vh, 440px) !important;
        width: 100% !important;
    }
    div[data-testid="stElementContainer"]:has(#uf-page-body-start)
        ~ div[data-testid="stElementContainer"] {
        width: 100% !important;
    }
    [data-testid="stAppViewContainer"]:has(#uf-wallpaper-marker) .main {
        position: relative;
        z-index: 1;
    }
    .uf-wallpaper-frame {
        position: fixed;
        inset: 0;
        z-index: 0;
        pointer-events: none;
        overflow: hidden;
    }
    .uf-page-wallpaper {
        position: fixed;
        top: 0;
        width: var(--uf-wallpaper-w);
        height: 100vh;
        height: 100dvh;
        pointer-events: none;
        overflow: hidden;
        background-size: cover;
        background-position: center top;
        background-repeat: no-repeat;
    }
    .uf-page-wallpaper--left {
        left: 0;
        border-right: 1px solid rgba(255, 255, 255, 0.1);
        box-shadow: 14px 0 40px rgba(0, 0, 0, 0.45);
    }
    .uf-page-wallpaper--right {
        right: 0;
        border-left: 1px solid rgba(255, 255, 255, 0.1);
        box-shadow: -14px 0 40px rgba(0, 0, 0, 0.45);
    }
    .uf-page-wallpaper-fade {
        position: absolute;
        inset: 0;
        pointer-events: none;
    }
    .uf-page-wallpaper-fade--left {
        background: linear-gradient(
            270deg,
            rgba(14, 17, 23, 0.92) 0%,
            rgba(14, 17, 23, 0.35) 6%,
            rgba(14, 17, 23, 0) 16%
        );
    }
    .uf-page-wallpaper-fade--right {
        background: linear-gradient(
            90deg,
            rgba(14, 17, 23, 0.92) 0%,
            rgba(14, 17, 23, 0.35) 6%,
            rgba(14, 17, 23, 0) 16%
        );
    }
    .block-container:has(#uf-wallpaper-marker) [data-testid="stHorizontalBlock"] {
        width: 100% !important;
    }
    div[data-testid="stElementContainer"]:has(.uf-wallpaper-frame) {
        position: fixed !important;
        inset: 0 !important;
        width: 100% !important;
        height: 100vh !important;
        height: 100dvh !important;
        margin: 0 !important;
        padding: 0 !important;
        z-index: 0 !important;
        pointer-events: none !important;
        overflow: hidden !important;
    }
    div[data-testid="stElementContainer"]:has(.uf-wallpaper-frame) iframe,
    div[data-testid="stElementContainer"]:has(.uf-wallpaper-frame) [data-testid="stHtml"] {
        width: 100% !important;
        height: 100% !important;
        margin: 0 !important;
        padding: 0 !important;
        border: none !important;
        background: transparent !important;
    }
    .uf-wt-hero { text-align: center; padding-bottom: 0.75rem; }
    .uf-wt-cloud { font-size: 2.5rem; line-height: 1; margin-bottom: 0.4rem; filter: drop-shadow(0 4px 12px rgba(0,0,0,0.25)); }
    .uf-wt-city { color: rgba(226,232,240,0.85); font-size: 1rem; letter-spacing: 0.03em; }
    .uf-wt-temp { color: #fff; font-size: 2.55rem; font-weight: 700; line-height: 1.05; margin: 0.2rem 0; }
    .uf-wt-condition { color: rgba(241,245,249,0.9); font-size: 1.08rem; margin-bottom: 0.55rem; }
    .uf-wt-pill {
        display: inline-block;
        background: rgba(15, 23, 42, 0.45);
        border: 1px solid rgba(148, 163, 184, 0.2);
        border-radius: 999px;
        padding: 0.3rem 0.75rem;
        color: rgba(226, 232, 240, 0.85);
        font-size: 0.92rem;
        letter-spacing: 0.02em;
    }
    .uf-wt-metrics { display: flex; flex-direction: column; gap: 0.58rem; margin-top: 0.6rem; }
    .uf-wt-row {
        display: flex;
        align-items: center;
        gap: 0.55rem;
        background: rgba(15, 23, 42, 0.28);
        border-radius: 12px;
        padding: 0.58rem 0.65rem;
    }
    .uf-wt-row-icon { font-size: 1.2rem; width: 1.3rem; text-align: center; flex-shrink: 0; }
    .uf-wt-row-text { flex: 1; min-width: 0; }
    .uf-wt-row-label { color: rgba(203, 213, 225, 0.95); font-size: 0.96rem; line-height: 1.25; }
    .uf-wt-row-value { color: #f8fafc; font-size: 1.08rem; font-weight: 600; line-height: 1.25; }
    .uf-wt-ring {
        width: 36px;
        height: 36px;
        border-radius: 50%;
        flex-shrink: 0;
        position: relative;
        display: flex;
        align-items: center;
        justify-content: center;
    }
    .uf-wt-ring::after {
        content: "";
        position: absolute;
        inset: 5px;
        border-radius: 50%;
        background: #1e1b4b;
    }
    .uf-wt-ring-pct {
        position: relative;
        z-index: 1;
        color: #e2e8f0;
        font-size: 0.62rem;
        font-weight: 700;
    }
    .uf-assistant {
        display: flex;
        align-items: flex-start;
        gap: 0.75rem;
        width: 100%;
        margin: 0;
        padding: 0;
    }
    .uf-assistant-avatar {
        width: 46px;
        height: 46px;
        border-radius: 50%;
        object-fit: cover;
        flex-shrink: 0;
        border: 2px solid rgba(56, 189, 248, 0.45);
        box-shadow: 0 3px 10px rgba(0, 0, 0, 0.22);
    }
    .uf-assistant-body {
        flex: 1;
        min-width: 0;
        margin: 0;
        padding: 0;
    }
    .uf-assistant-name {
        color: #94a3b8;
        font-size: 1rem;
        margin: 0 0 0.4rem 0;
        font-weight: 600;
    }
    .uf-assistant-bubble {
        display: inline-block;
        width: fit-content;
        max-width: 100%;
        background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 4px 14px 14px 14px;
        padding: 0.65rem 0.85rem;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.18);
    }
    .uf-assistant-text {
        color: #e2e8f0;
        font-size: 1.18rem;
        line-height: 1.4;
        margin: 0;
        padding: 0;
        text-align: left;
        white-space: pre-wrap;
        word-break: break-word;
    }
    .uf-assistant-cursor {
        display: inline-block;
        width: 2px;
        height: 0.95em;
        background: #38bdf8;
        margin-left: 1px;
        vertical-align: text-bottom;
        animation: uf-blink 0.9s step-end infinite;
    }
    .uf-assistant-cursor.done {
        animation: none;
        opacity: 0;
    }
    @keyframes uf-blink {
        50% { opacity: 0; }
    }
    .uf-page-title-bar {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        background: linear-gradient(120deg, #1e3a8a 0%, #312e81 55%, #0f172a 100%);
        border-radius: 16px;
        padding: 0.85rem 1.1rem;
        margin: 0.75rem 0 1rem;
        border: 1px solid rgba(147, 197, 253, 0.2);
        animation: uf-fade-in 0.45s ease;
    }
    .uf-page-title-bar-icon { font-size: 1.6rem; }
    .uf-page-title-bar-title { color: #f8fafc; font-size: 1.1rem; font-weight: 700; }
    .uf-page-title-bar-sub { color: #cbd5e1; font-size: 0.86rem; margin-top: 0.15rem; }
    .uf-filter-panel {
        background: rgba(15, 23, 42, 0.55);
        border: 1px solid rgba(148, 163, 184, 0.14);
        border-radius: 14px;
        padding: 0.65rem 0.85rem 0.35rem;
        margin-bottom: 1rem;
        animation: uf-fade-in 0.45s ease;
    }
    .uf-model-panel {
        background: linear-gradient(145deg, #111827 0%, #0f172a 100%);
        border: 1px solid rgba(74, 222, 128, 0.22);
        border-radius: 14px;
        padding: 0.85rem 1rem;
        margin-bottom: 1rem;
        animation: uf-fade-in 0.45s ease;
    }
    .uf-model-panel-title { color: #86efac; font-size: 1.08rem; font-weight: 700; margin-bottom: 0.35rem; }
    .uf-model-panel-metric { color: #4ade80; font-size: 1.5rem; font-weight: 700; }
    .uf-model-panel-note { color: #94a3b8; font-size: 0.92rem; margin-top: 0.25rem; }
    .uf-form-panel {
        background: rgba(15, 23, 42, 0.45);
        border: 1px solid rgba(148, 163, 184, 0.14);
        border-radius: 14px;
        padding: 0.85rem 0.9rem 0.2rem;
        margin-bottom: 0.85rem;
        animation: uf-slide-up 0.45s ease;
    }
    .block-container:has(#uf-forecast-page) .uf-section-title {
        font-size: clamp(1.85rem, 3vw, 2.25rem);
        font-weight: 800;
        margin: 1rem 0 1rem;
        letter-spacing: 0.01em;
    }
    .block-container:has(#uf-forecast-page) [data-testid="stWidgetLabel"] p {
        font-size: 1.08rem !important;
        font-weight: 700 !important;
    }
    .block-container:has(#uf-forecast-page) [data-testid="stSlider"] [data-testid="stWidgetLabel"] p,
    .block-container:has(#uf-forecast-page) [data-testid="stSelectbox"] [data-testid="stWidgetLabel"] p {
        font-size: 1.28rem !important;
        font-weight: 700 !important;
    }
    .block-container:has(#uf-forecast-page) [data-testid="stNumberInput"] input {
        font-size: 1.1rem !important;
        font-weight: 600 !important;
    }
    .block-container:has(#uf-forecast-page) [data-testid="stSelectbox"] div[data-baseweb="select"] {
        font-size: 1.32rem !important;
        font-weight: 600 !important;
        min-height: 3.1rem !important;
    }
    .block-container:has(#uf-forecast-page) [data-testid="stSlider"] [data-testid="stThumbValue"] {
        font-size: 1.32rem !important;
        font-weight: 700 !important;
    }
    .block-container:has(#uf-forecast-page) [data-testid="stSlider"] [data-testid="stTickBarMin"],
    .block-container:has(#uf-forecast-page) [data-testid="stSlider"] [data-testid="stTickBarMax"] {
        font-size: 1.15rem !important;
        font-weight: 600 !important;
    }

    .block-container:has(#uf-forecast-page) [data-testid="stForm"] {
        border: none !important;
        padding: 0 !important;
    }
    #uf-forecast-submit-marker { display: none; }
    div[data-testid="stElementContainer"]:has(#uf-forecast-submit-marker)
        + div[data-testid="stElementContainer"] [data-testid="stButton"] button,
    div[data-testid="stElementContainer"]:has(#uf-forecast-submit-marker)
        + div[data-testid="stElementContainer"] [data-testid="stFormSubmitButton"] button,
    .block-container:has(#uf-forecast-page) [data-testid="stButton"] button,
    .block-container:has(#uf-forecast-page) [data-testid="stFormSubmitButton"] button {
        min-height: 3.5rem !important;
        font-weight: 800 !important;
        background: transparent !important;
        background-color: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: #ffffff !important;
        padding: 0 !important;
    }
    div[data-testid="stElementContainer"]:has(#uf-forecast-submit-marker)
        + div[data-testid="stElementContainer"] [data-testid="stButton"] button > div,
    div[data-testid="stElementContainer"]:has(#uf-forecast-submit-marker)
        + div[data-testid="stElementContainer"] [data-testid="stFormSubmitButton"] button > div,
    .block-container:has(#uf-forecast-page) [data-testid="stButton"] button > div,
    .block-container:has(#uf-forecast-page) [data-testid="stFormSubmitButton"] button > div {
        min-height: 3.5rem !important;
        width: 100% !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        background: linear-gradient(145deg, #2563eb 0%, #1d4ed8 100%) !important;
        background-color: #2563eb !important;
        border: 1px solid rgba(96, 165, 250, 0.55) !important;
        box-shadow: 0 8px 22px rgba(37, 99, 235, 0.28) !important;
        color: #ffffff !important;
        transition: background 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease !important;
    }
    div[data-testid="stElementContainer"]:has(#uf-forecast-submit-marker)
        + div[data-testid="stElementContainer"] [data-testid="stButton"] button:hover > div,
    div[data-testid="stElementContainer"]:has(#uf-forecast-submit-marker)
        + div[data-testid="stElementContainer"] [data-testid="stFormSubmitButton"] button:hover > div,
    .block-container:has(#uf-forecast-page) [data-testid="stButton"] button:hover > div,
    .block-container:has(#uf-forecast-page) [data-testid="stFormSubmitButton"] button:hover > div {
        background: linear-gradient(145deg, #3b82f6 0%, #2563eb 100%) !important;
        background-color: #3b82f6 !important;
        border-color: rgba(147, 197, 253, 0.65) !important;
        box-shadow: 0 10px 26px rgba(37, 99, 235, 0.34) !important;
        color: #ffffff !important;
    }
    div[data-testid="stElementContainer"]:has(#uf-forecast-submit-marker)
        + div[data-testid="stElementContainer"] [data-testid="stButton"] button:focus > div,
    div[data-testid="stElementContainer"]:has(#uf-forecast-submit-marker)
        + div[data-testid="stElementContainer"] [data-testid="stButton"] button:active > div,
    div[data-testid="stElementContainer"]:has(#uf-forecast-submit-marker)
        + div[data-testid="stElementContainer"] [data-testid="stFormSubmitButton"] button:focus > div,
    div[data-testid="stElementContainer"]:has(#uf-forecast-submit-marker)
        + div[data-testid="stElementContainer"] [data-testid="stFormSubmitButton"] button:active > div,
    .block-container:has(#uf-forecast-page) [data-testid="stButton"] button:focus > div,
    .block-container:has(#uf-forecast-page) [data-testid="stButton"] button:active > div,
    .block-container:has(#uf-forecast-page) [data-testid="stFormSubmitButton"] button:focus > div,
    .block-container:has(#uf-forecast-page) [data-testid="stFormSubmitButton"] button:active > div {
        background: linear-gradient(145deg, #2563eb 0%, #1e40af 100%) !important;
        background-color: #1e40af !important;
        border-color: rgba(96, 165, 250, 0.75) !important;
        box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.35), 0 8px 22px rgba(37, 99, 235, 0.28) !important;
        color: #ffffff !important;
    }
    div[data-testid="stElementContainer"]:has(#uf-forecast-submit-marker)
        + div[data-testid="stElementContainer"] [data-testid="stButton"] button p,
    div[data-testid="stElementContainer"]:has(#uf-forecast-submit-marker)
        + div[data-testid="stElementContainer"] [data-testid="stButton"] button span,
    div[data-testid="stElementContainer"]:has(#uf-forecast-submit-marker)
        + div[data-testid="stElementContainer"] [data-testid="stFormSubmitButton"] button p,
    div[data-testid="stElementContainer"]:has(#uf-forecast-submit-marker)
        + div[data-testid="stElementContainer"] [data-testid="stFormSubmitButton"] button span,
    .block-container:has(#uf-forecast-page) [data-testid="stButton"] button p,
    .block-container:has(#uf-forecast-page) [data-testid="stButton"] button span,
    .block-container:has(#uf-forecast-page) [data-testid="stFormSubmitButton"] button p,
    .block-container:has(#uf-forecast-page) [data-testid="stFormSubmitButton"] button span {
        font-size: 1.38rem !important;
        font-weight: 800 !important;
        color: #ffffff !important;
    }
    .block-container:has(#uf-forecast-page) .uf-risk {
        font-size: 1.32rem;
        font-weight: 700;
        padding: 1.05rem 1.35rem;
    }
    .block-container:has(#uf-forecast-page) .uf-risk span {
        font-weight: 700;
    }
    .block-container:has(#uf-forecast-page) [data-testid="stAlert"] p {
        font-size: 1.08rem !important;
        font-weight: 600 !important;
    }
    @keyframes uf-fade-in {
        from { opacity: 0; transform: translateY(6px); }
        to { opacity: 1; transform: translateY(0); }
    }
    @keyframes uf-slide-up {
        from { opacity: 0; transform: translateY(10px); }
        to { opacity: 1; transform: translateY(0); }
    }
    div[data-testid="stPills"] button {
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    div[data-testid="stPills"] button[aria-pressed="true"] {
        transform: translateY(-1px);
        box-shadow: 0 6px 16px rgba(37, 99, 235, 0.25);
    }
</style>
"""


_CITY_HERO_FILES: dict[str, tuple[str, str]] = {
    "washington": ("overview-hero.png", "image/png"),
    "los_angeles": ("los-angeles.jpeg", "image/jpeg"),
    "san_francisco": ("san-francisco.jpeg", "image/jpeg"),
}


@lru_cache(maxsize=8)
def city_hero_media(city: str) -> tuple[str, str]:
    filename, mime = _CITY_HERO_FILES.get(city, _CITY_HERO_FILES["washington"])
    image_path = _ASSETS_DIR / filename
    return base64.b64encode(image_path.read_bytes()).decode(), mime


@lru_cache(maxsize=1)
def _assistant_image_b64() -> str:
    image_path = _ASSETS_DIR / "assistant.jpeg"
    return base64.b64encode(image_path.read_bytes()).decode()


_OVERVIEW_GRADIENTS = {
    "Высокий": (
        "linear-gradient(135deg, rgba(127,29,29,0.72) 0%, rgba(15,23,42,0.55) 45%, rgba(30,27,75,0.82) 100%)"
    ),
    "Средний": (
        "linear-gradient(135deg, rgba(120,53,15,0.65) 0%, rgba(15,23,42,0.5) 45%, rgba(30,58,138,0.78) 100%)"
    ),
    "Низкий": (
        "linear-gradient(135deg, rgba(20,83,45,0.55) 0%, rgba(15,23,42,0.45) 40%, rgba(30,64,175,0.75) 100%)"
    ),
}

_WEATHER_TABLET = {
    "Normal": ("☁️", "Облачно"),
    "Rain": ("🌧️", "Дождь"),
    "Heavy rain": ("🌧️", "Ливень"),
    "Hot": ("☀️", "Жарко"),
    "Windy": ("💨", "Ветренно"),
}


def _clamp_pct(value: float, min_v: float, max_v: float) -> int:
    if max_v <= min_v:
        return 0
    return max(0, min(100, int((value - min_v) / (max_v - min_v) * 100)))


def _gauge_ring(pct: int, color: str) -> str:
    return (
        f'<div class="uf-wt-ring" style="background: conic-gradient('
        f"{color} 0% {pct}%, rgba(255,255,255,0.12) {pct}% 100%);\">"
        f'<span class="uf-wt-ring-pct">{pct}%</span></div>'
    )


def _weather_tablet_row(icon: str, label: str, value: str, pct: int, color: str) -> str:
    return f"""
    <div class="uf-wt-row">
        <div class="uf-wt-row-icon">{icon}</div>
        <div class="uf-wt-row-text">
            <div class="uf-wt-row-label">{label}</div>
            <div class="uf-wt-row-value">{value}</div>
        </div>
        {_gauge_ring(pct, color)}
    </div>
    """


_OVERVIEW_HERO_IFRAME_CSS = """
<style>
    .uf-overview-hero {
        position: relative;
        border-radius: 20px;
        overflow: hidden;
        min-height: clamp(280px, 30vh, 400px);
        background-size: cover;
        background-position: center 35%;
        display: flex;
        flex-direction: column;
        align-items: flex-start;
        justify-content: center;
        text-align: left;
        padding: 2.75rem 2rem 2.75rem 0.55rem;
        margin: 0;
        box-shadow: 0 16px 37px rgba(0, 0, 0, 0.34);
    }
    .uf-overview-hero-content {
        width: 100%;
        max-width: none;
    }
    .uf-overview-hero-title {
        color: #ffffff;
        font-size: clamp(1.55rem, 3.2vw, 2.3rem);
        font-weight: 700;
        line-height: 1.25;
        text-shadow: 0 2px 18px rgba(0, 0, 0, 0.55);
        margin: 0;
        text-align: left;
    }
    .uf-overview-hero-meta {
        color: rgba(248, 250, 252, 0.88);
        font-size: 0.98rem;
        margin-top: 0.75rem;
        text-shadow: 0 1px 10px rgba(0, 0, 0, 0.5);
        text-align: left;
    }
</style>
"""


_CITY_NAV_SCRIPT = """
<script>
(function() {
    function appWindow() {
        return window.top || window.parent || window;
    }
    function stepUrl(step) {
        const url = new URL(appWindow().location.href);
        url.searchParams.set("uf_city_step", String(step));
        return url.toString();
    }
    function wireArrows() {
        document.querySelectorAll("[data-uf-city-step]").forEach(function(el) {
            const step = el.getAttribute("data-uf-city-step");
            el.setAttribute("href", stepUrl(step));
        });
    }
    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", wireArrows);
    } else {
        wireArrows();
    }
})();
</script>
"""

_HERO_ARROWS_HTML = """
<a class="uf-hero-arrow uf-hero-arrow--left" data-uf-city-step="-1" target="_top" rel="noopener" aria-label="Предыдущий город" href="#">‹</a>
<a class="uf-hero-arrow uf-hero-arrow--right" data-uf-city-step="1" target="_top" rel="noopener" aria-label="Следующий город" href="#">›</a>
"""


def inject_styles() -> None:
    st.markdown(GLOBAL_CSS, unsafe_allow_html=True)


def overview_hero_banner(
    city: str,
    city_label: str,
    hour_iso: str,
    status_text: str,
    risk: str,
    *,
    show_arrows: bool = True,
) -> None:
    gradient = _OVERVIEW_GRADIENTS.get(risk, _OVERVIEW_GRADIENTS["Низкий"])
    image_b64, mime = city_hero_media(city)
    arrows_html = _HERO_ARROWS_HTML if show_arrows else ""
    script_html = _CITY_NAV_SCRIPT if show_arrows else ""
    st.html(
        f"""
        {_OVERVIEW_HERO_IFRAME_CSS}
        {script_html}
        <div
            class="uf-overview-hero"
            style="background-image: {gradient}, url('data:{mime};base64,{image_b64}');"
        >
            {arrows_html}
            <div class="uf-overview-hero-content">
                <p class="uf-overview-hero-title">{html.escape(status_text)}</p>
                <p class="uf-overview-hero-meta">🏙️ {html.escape(city_label)} · 🕐 {format_hour(hour_iso)}</p>
            </div>
        </div>
        """,
        width="stretch",
        unsafe_allow_javascript=show_arrows,
    )


def render_hero_with_city_nav(
    city: str,
    city_label: str,
    hour_iso: str,
    status_text: str,
    risk: str,
) -> None:
    overview_hero_banner(city, city_label, hour_iso, status_text, risk)


def page_hero(title: str, subtitle: str, emoji: str = "🚲") -> None:
    st.markdown(
        f"""
        <div class="uf-hero">
            <h1>{emoji} {title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def metric_card(icon: str, label: str, value: str) -> None:
    st.markdown(
        f"""
        <div class="uf-card">
            <div class="uf-card-icon">{icon}</div>
            <div class="uf-card-label">{label}</div>
            <div class="uf-card-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def forecast_metric_card(
    icon: str,
    label: str,
    value: str,
    *,
    note: str | None = None,
) -> None:
    note_html = (
        f'<div class="uf-card-note">{html.escape(note)}</div>'
        if note
        else ""
    )
    st.markdown(
        f"""
        <div class="uf-card uf-card--forecast">
            <div class="uf-card-icon">{icon}</div>
            <div class="uf-card-label">{html.escape(label)}</div>
            <div class="uf-card-value">{html.escape(value)}</div>
            {note_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def problems_summary_cards(
    active_filter: str,
    *,
    stations: int,
    nearly_empty: int,
    nearly_full: int,
    on_select,
) -> None:
    specs = [
        ("all", "🗺️", "Станций", f"{stations:,}"),
        ("nearly_empty", "🔻", "Почти пустые", f"{nearly_empty:,}"),
        ("nearly_full", "🔺", "Почти полные", f"{nearly_full:,}"),
    ]
    cols = st.columns(3, gap="medium")
    for col, (key, icon, label, value) in zip(cols, specs):
        with col:
            active = " is-active" if key == active_filter else ""
            tone = FILTER_TONE[key]
            st.markdown(
                f"""
                <div class="uf-metric-filter-slot uf-metric-filter-slot--{tone}{active}">
                    <div class="uf-metric-filter-card">
                        <div class="uf-card-icon">{icon}</div>
                        <div class="uf-card-label">{html.escape(label)}</div>
                        <div class="uf-card-value">{value}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.button(
                " ",
                key=f"uf_problems_filter_{key}",
                on_click=on_select,
                args=(key,),
                use_container_width=True,
                help=label,
            )


STATION_RISK_COLORS = {
    "Nearly empty": [34, 197, 94, 190],
    "Nearly full": [239, 68, 68, 190],
    "Normal": [59, 130, 246, 190],
}

FILTER_TONE = {
    "all": "all",
    "nearly_empty": "empty",
    "nearly_full": "full",
}

MAP_LEGEND_HTML = {
    "all": """
        <div class="uf-map-legend">
            <span class="uf-map-legend-item">
                <span class="uf-map-legend-dot" style="background:#3b82f6;"></span>
                Норма
            </span>
            <span class="uf-map-legend-item">
                <span class="uf-map-legend-dot" style="background:#22c55e;"></span>
                Почти пустые
            </span>
            <span class="uf-map-legend-item">
                <span class="uf-map-legend-dot" style="background:#ef4444;"></span>
                Почти полные
            </span>
        </div>
    """,
    "nearly_empty": """
        <div class="uf-map-legend">
            <span class="uf-map-legend-item">
                <span class="uf-map-legend-dot" style="background:#22c55e;"></span>
                Почти пустые
            </span>
        </div>
    """,
    "nearly_full": """
        <div class="uf-map-legend">
            <span class="uf-map-legend-item">
                <span class="uf-map-legend-dot" style="background:#ef4444;"></span>
                Почти полные
            </span>
        </div>
    """,
}


def problems_table_styles() -> list[dict]:
    return [
        {
            "selector": "th",
            "props": [
                ("font-size", "1.05rem"),
                ("padding", "0.7rem 0.9rem"),
                ("font-weight", "600"),
            ],
        },
        {
            "selector": "td",
            "props": [
                ("font-size", "1.05rem"),
                ("padding", "0.65rem 0.9rem"),
            ],
        },
    ]


def problems_page_selector(total_rows: int, page_size: int) -> int:
    num_pages = max(1, (total_rows + page_size - 1) // page_size)
    if st.session_state.get("uf_problems_page", 0) >= num_pages:
        st.session_state.uf_problems_page = 0
        st.session_state.pop("uf_problems_page_select", None)
    if num_pages <= 1:
        st.session_state.uf_problems_page = 0
        return 0

    page = st.selectbox(
        "Показать строки",
        options=list(range(num_pages)),
        index=st.session_state.get("uf_problems_page", 0),
        format_func=lambda page_idx: (
            f"{page_idx * page_size + 1}–{min((page_idx + 1) * page_size, total_rows)}"
        ),
        key="uf_problems_page_select",
    )
    st.session_state.uf_problems_page = page
    return page


MAP_MARKER_HEX = {
    "Nearly empty": "#22c55e",
    "Nearly full": "#ef4444",
    "Normal": "#3b82f6",
}


def _problems_map_epoch(focus_city: str, risk_filter: str) -> int:
    token = f"{focus_city}:{risk_filter}"
    if st.session_state.get("uf_problems_map_token") != token:
        st.session_state.uf_problems_map_token = token
        st.session_state.uf_problems_map_epoch = st.session_state.get("uf_problems_map_epoch", 0) + 1
    return int(st.session_state.uf_problems_map_epoch)


def problems_station_map(
    stations: pd.DataFrame,
    focus_city: str,
    risk_filter: str = "all",
) -> None:
    if stations.empty:
        st.info("Нет данных для карты.")
        return

    legend_html = MAP_LEGEND_HTML.get(risk_filter, MAP_LEGEND_HTML["all"])
    st.html(legend_html)

    map_df = stations.dropna(subset=["latitude", "longitude"]).copy()
    if risk_filter == "nearly_empty":
        map_df = map_df[map_df["risk_label"] == "Nearly empty"]
    elif risk_filter == "nearly_full":
        map_df = map_df[map_df["risk_label"] == "Nearly full"]

    if map_df.empty:
        st.info("Нет станций для отображения на карте по выбранному фильтру.")
        return

    lat, lon = CITY_COORDS.get(focus_city, CITY_COORDS["washington"])
    epoch = _problems_map_epoch(focus_city, risk_filter)
    map_id = f"uf-problems-map-{epoch}"
    points = [
        {
            "lat": float(row.latitude),
            "lon": float(row.longitude),
            "color": MAP_MARKER_HEX.get(str(row.risk_label), "#3b82f6"),
        }
        for row in map_df.itertuples()
    ]
    points_json = json.dumps(points, ensure_ascii=False)

    html_components.html(
        f"""
        <!DOCTYPE html>
        <html>
        <head>
          <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
          <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
          <style>
            html, body, #{map_id} {{
              margin: 0;
              padding: 0;
              width: 100%;
              height: 480px;
              border-radius: 14px;
              overflow: hidden;
            }}
          </style>
        </head>
        <body>
          <div id="{map_id}"></div>
          <script>
            const points = {points_json};
            const map = L.map("{map_id}").setView([{lat}, {lon}], {PROBLEMS_MAP_ZOOM});
            L.tileLayer("https://{{s}}.basemaps.cartocdn.com/dark_all/{{z}}/{{x}}/{{y}}{{r}}.png", {{
              attribution: "&copy; OpenStreetMap &copy; CARTO",
              subdomains: "abcd",
              maxZoom: 20
            }}).addTo(map);
            points.forEach((point) => {{
              L.circleMarker([point.lat, point.lon], {{
                radius: 6,
                color: point.color,
                fillColor: point.color,
                fillOpacity: 0.85,
                weight: 1
              }}).addTo(map);
            }});
            setTimeout(() => map.invalidateSize(), 200);
          </script>
        </body>
        </html>
        """,
        height=500,
        scrolling=False,
    )


def inject_page_wallpaper() -> None:
    if not _WALLPAPER_PATH.exists():
        return
    b64 = _wallpaper_b64()
    st.markdown('<div id="uf-wallpaper-marker"></div>', unsafe_allow_html=True)
    st.html(
        f"""
        <div class="uf-wallpaper-frame" aria-hidden="true">
            <div
                class="uf-page-wallpaper uf-page-wallpaper--left"
                style="background-image: url('data:image/jpeg;base64,{b64}');"
            >
                <div class="uf-page-wallpaper-fade uf-page-wallpaper-fade--left"></div>
            </div>
            <div
                class="uf-page-wallpaper uf-page-wallpaper--right"
                style="background-image: url('data:image/jpeg;base64,{b64}');"
            >
                <div class="uf-page-wallpaper-fade uf-page-wallpaper-fade--right"></div>
            </div>
        </div>
        """,
        width="stretch",
    )


@lru_cache(maxsize=1)
def _wallpaper_b64() -> str:
    return base64.b64encode(_WALLPAPER_PATH.read_bytes()).decode()


def weather_tablet(
    city_label: str,
    temperature_c: float,
    humidity_pct: float,
    precipitation_mm: float,
    wind_speed_ms: float,
    pressure_hpa: float,
    weather_status: str,
    *,
    fill_height: bool = False,
) -> None:
    status_key = weather_status.split(" · ")[0].strip()
    cloud_icon, condition = _WEATHER_TABLET.get(status_key, ("☁️", "Облачно"))

    humidity_pct_i = _clamp_pct(humidity_pct, 0, 100)
    precip_pct = _clamp_pct(precipitation_mm, 0, 15)
    wind_pct = _clamp_pct(wind_speed_ms, 0, 15)
    pressure_pct = _clamp_pct(pressure_hpa, 950, 1050)

    rows = "".join(
        [
            _weather_tablet_row("💧", "Влажность", f"{humidity_pct:.0f}%", humidity_pct_i, "#38bdf8"),
            _weather_tablet_row("🌧️", "Осадки", f"{precipitation_mm:.1f} мм", precip_pct, "#94a3b8"),
            _weather_tablet_row("💨", "Ветер", f"{wind_speed_ms:.1f} м/с", wind_pct, "#4ade80"),
            _weather_tablet_row("🧭", "Давление", f"{pressure_hpa:.0f} гПа", pressure_pct, "#fb923c"),
        ]
    )

    tablet_class = "uf-weather-tablet uf-weather-tablet--fill" if fill_height else "uf-weather-tablet"
    host_open = '<div class="uf-weather-fill-host">' if fill_height else ""
    host_close = "</div>" if fill_height else ""

    st.markdown(
        f"""
        {host_open}
        <div class="{tablet_class}">
            <div class="uf-wt-hero">
                <div class="uf-wt-cloud">{cloud_icon}</div>
                <div class="uf-wt-city">{city_label}</div>
                <div class="uf-wt-temp">{temperature_c:.1f}°</div>
                <div class="uf-wt-condition">{condition}</div>
                <div class="uf-wt-pill">Погодные условия</div>
            </div>
            <div class="uf-wt-metrics">{rows}</div>
        </div>
        {host_close}
        """,
        unsafe_allow_html=True,
    )


def risk_banner(risk: str, text: str) -> None:
    icons = {"Высокий": "🔴", "Средний": "🟡", "Низкий": "🟢"}
    classes = {"Высокий": "uf-risk-high", "Средний": "uf-risk-medium", "Низкий": "uf-risk-low"}
    css_class = classes.get(risk, "uf-risk-low")
    icon = icons.get(risk, "ℹ️")
    st.markdown(
        f'<div class="uf-risk {css_class}">{icon} <span>{text}</span></div>',
        unsafe_allow_html=True,
    )


def status_box(text: str) -> None:
    st.markdown(f'<div class="uf-status">💡 {text}</div>', unsafe_allow_html=True)


def assistant_message(text: str, name: str = "Ассистент UrbanFlow") -> None:
    st.markdown('<div class="uf-assistant-gap"></div>', unsafe_allow_html=True)

    image_b64 = _assistant_image_b64()
    text_js = json.dumps(text, ensure_ascii=False)
    name_html = html.escape(name)
    uid = abs(hash(text)) % 1_000_000
    typed_id = f"uf-typed-{uid}"
    cursor_id = f"uf-cursor-{uid}"

    st.html(
        f"""
        <div class="uf-assistant">
            <img class="uf-assistant-avatar" src="data:image/jpeg;base64,{image_b64}" alt="Ассистент" />
            <div class="uf-assistant-body">
                <div class="uf-assistant-name">{name_html}</div>
                <div class="uf-assistant-bubble">
                    <div class="uf-assistant-text">
                        <span id="{typed_id}"></span><span id="{cursor_id}" class="uf-assistant-cursor"></span>
                    </div>
                </div>
            </div>
        </div>
        <script>
            (function() {{
                const text = {text_js};
                const typed = document.getElementById("{typed_id}");
                const cursor = document.getElementById("{cursor_id}");
                if (!typed || !cursor) return;

                const speed = 34;
                const retypeMs = 60000;
                let i = 0;
                let typingTimer = null;

                function resetTyping() {{
                    if (typingTimer) clearTimeout(typingTimer);
                    typed.textContent = "";
                    i = 0;
                    cursor.classList.remove("done");
                }}

                function typeNext() {{
                    if (i < text.length) {{
                        typed.textContent += text.charAt(i);
                        i += 1;
                        typingTimer = setTimeout(typeNext, speed);
                    }} else {{
                        cursor.classList.add("done");
                        typingTimer = setTimeout(startTyping, retypeMs);
                    }}
                }}

                function startTyping() {{
                    resetTyping();
                    typeNext();
                }}

                startTyping();
            }})();
        </script>
        """,
        width="stretch",
        unsafe_allow_javascript=True,
    )


def section_title(text: str) -> None:
    st.markdown(f'<div class="uf-section-title">{text}</div>', unsafe_allow_html=True)


MSK = ZoneInfo("Europe/Moscow")


def format_hour(iso_value: str) -> str:
    try:
        dt = datetime.fromisoformat(iso_value.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=MSK)
        else:
            dt = dt.astimezone(MSK)
        months = "янв фев мар апр май июн июл авг сен окт ноя дек".split()
        return f"{dt.day} {months[dt.month - 1]} {dt.year}, {dt.strftime('%H:%M')} МСК"
    except ValueError:
        return iso_value


def city_header(city_label: str, hour_iso: str) -> None:
    st.markdown(f"### 🏙️ {city_label}")
    st.caption(f"🕐 Последнее обновление: **{format_hour(hour_iso)}**")
