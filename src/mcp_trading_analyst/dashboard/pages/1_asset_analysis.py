"""Single-asset analysis page: indicators, consensus votes, Monte Carlo, and optional Prophet."""
from __future__ import annotations
import pandas as pd
import streamlit as st
from mcp_trading_analyst.core.config import DEFAULT_WATCHLIST
from mcp_trading_analyst.core.consensus import compute_consensus
from mcp_trading_analyst.core.forecast import forecast_asset
from mcp_trading_analyst.core.indicators import compute_all_indicators
from mcp_trading_analyst.core.market_data import load_ohlcv_history
from mcp_trading_analyst.core.monte_carlo import run_monte_carlo_simulation
from mcp_trading_analyst.dashboard.components.charts import (build_monte_carlo_chart, build_price_indicator_chart, build_rsi_chart,)
from mcp_trading_analyst.dashboard.components.ticker_selector import render_ticker_selector

st.title("Asset Analysis")
col1, col2, col3 = st.columns([2, 1, 1])
with col1:
    ticker = render_ticker_selector(DEFAULT_WATCHLIST, key_prefix="analysis", in_sidebar=False)
with col2:
    period = st.selectbox("Period", ["6mo", "1y", "2y", "5y"], index=1)
with col3:
    horizon = st.number_input("Forecast / MC Horizon (days)", min_value=5, max_value=180, value=30)
if not ticker:
    st.info("Vyber aktivum nebo zadej vlastní ticker / název firmy.")
    st.stop()
if st.button("Analyze Asset", type="primary"):
    with st.spinner(f"Loading data for {ticker}..."):
        try:
            df = load_ohlcv_history(ticker, period=period, interval="1d")
        except ValueError as exc:
            st.error(str(exc))
            st.stop()
        except Exception as exc:  # noqa: BLE001
            st.error(f"Nepodařilo se načíst data pro {ticker}: {exc}")
            st.stop()
        ind_df = compute_all_indicators(df)
        consensus = compute_consensus(ind_df)
        mc = run_monte_carlo_simulation(df, horizon_days=int(horizon), simulations=1000)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Last Close", f"{df['close'].iloc[-1]:.2f}")
    m2.metric("Consensus Signal", consensus.signal)
    m3.metric("Consensus Score", f"{consensus.score:.2f}")
    m4.metric("VaR 95%", f"{mc.var_95_pct * 100:.2f}%")
    st.plotly_chart(build_price_indicator_chart(ind_df, ticker), use_container_width=True)
    st.plotly_chart(build_rsi_chart(ind_df), use_container_width=True)
    st.subheader("Indicator Votes")
    st.dataframe(pd.DataFrame(consensus.to_dict()["votes"]), use_container_width=True, hide_index=True)
    st.subheader("Monte Carlo Simulation")
    st.plotly_chart(build_monte_carlo_chart(mc.percentile_paths, ticker), use_container_width=True)
    with st.expander("Optional Prophet Forecast"):
        try:
            fc = forecast_asset(df, horizon_days=int(horizon))
            st.line_chart(pd.DataFrame(fc["points"]).set_index("date")[["yhat", "yhat_lower", "yhat_upper"]])
        except Exception as exc:  # noqa: BLE001
            st.info(str(exc))
