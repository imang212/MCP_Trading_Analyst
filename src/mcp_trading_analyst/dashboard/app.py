"""Streamlit dashboard entrypoint using st.Page + st.navigation."""

from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="MCP Trading Analyst",
    page_icon="📈",
    layout="wide",
)

pages = [
    st.Page("pages/1_asset_analysis.py", title="Asset Analysis", icon="📊", default=True),
    st.Page("pages/2_market_scanner.py", title="Market Scanner", icon="🔎"),
    st.Page("pages/3_backtesting.py", title="Backtesting", icon="⏱️"),
    st.Page("pages/4_mcp_analyst.py", title="MCP Analyst", icon="🤖"),
]

nav = st.navigation(pages)
nav.run()
