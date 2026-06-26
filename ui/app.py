from __future__ import annotations

import streamlit as st

from ui.components import inject_styles


st.set_page_config(
    page_title="UrbanFlow USA",
    page_icon="🚲",
    layout="wide",
    initial_sidebar_state="collapsed",
)
inject_styles()

from ui.layout import PAGES

pages = [
    st.Page(
        path,
        title=label,
        icon=icon,
        default=page_id == "overview",
        url_path=url_path,
    )
    for page_id, path, url_path, label, icon in PAGES
]

navigation = st.navigation(pages, position="hidden")
navigation.run()
