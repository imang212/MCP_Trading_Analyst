"""Interactive view calling MCP tools directly and inspecting JSON responses."""
from __future__ import annotations
import os
import streamlit as st
from mcp_trading_analyst.core.config import DEFAULT_WATCHLIST
from mcp_trading_analyst.dashboard.components.mcp_panel import call_mcp_tool
from mcp_trading_analyst.dashboard.components.ticker_selector import render_ticker_selector

st.title("MCP Analyst")
server_url = st.text_input(
    "MCP Server URL (leave blank to use local in-memory server)",
    value=os.getenv("MCP_SERVER_URL", ""),
)
tool_name = st.selectbox(
    "Tool",
    ["analyze_asset", "scan_market", "run_monte_carlo", "backtest", "forecast"],
)
arguments: dict = {}
if tool_name == "scan_market":
    selected = st.multiselect("Tickers", DEFAULT_WATCHLIST, default=DEFAULT_WATCHLIST[:4])
    custom_raw = st.text_input(
        "Custom tickers (comma-separated)",
        placeholder="e.g. TSLA, CEZ.PR, EURUSD=X",
    )
    tickers = list(dict.fromkeys([*selected, *(t.strip().upper() for t in custom_raw.split(",") if t.strip())]))
    arguments = {"tickers": tickers or None, "period": "6mo"}
else:
    ticker = render_ticker_selector(DEFAULT_WATCHLIST, key_prefix="mcp", in_sidebar=False)
    if not ticker:
        st.info("Vyber aktivum nebo zadej vlastní ticker / název firmy.")
        st.stop()
    arguments = {"ticker": ticker}
    if tool_name in {"run_monte_carlo", "forecast"}:
        arguments["horizon_days"] = int(st.number_input("Horizon (days)", min_value=5, max_value=180, value=30))
    if tool_name == "run_monte_carlo":
        arguments["simulations"] = int(st.number_input("Simulations", min_value=100, max_value=5000, value=1000))
    if tool_name == "backtest":
        arguments["fast_span"] = int(st.number_input("Fast EMA", min_value=2, max_value=50, value=12))
        arguments["slow_span"] = int(st.number_input("Slow EMA", min_value=5, max_value=200, value=26))

if st.button("Call MCP Tool", type="primary"):
    with st.spinner(f"Calling {tool_name}..."):
        try:
            payload = call_mcp_tool(tool_name, arguments, server_url=server_url or "")
            st.json(payload)
        except Exception as exc:  # noqa: BLE001
            st.error(f"Tool call failed: {exc}")
