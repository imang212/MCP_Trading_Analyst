"""Historical EMA crossover backtesting page."""
from __future__ import annotations
import streamlit as st
from mcp_trading_analyst.core.backtest import run_backtest
from mcp_trading_analyst.core.config import DEFAULT_WATCHLIST
from mcp_trading_analyst.core.market_data import load_ohlcv_history
from mcp_trading_analyst.dashboard.components.charts import build_equity_drawdown_charts
from mcp_trading_analyst.dashboard.components.ticker_selector import render_ticker_selector

st.title("Backtesting")
c1, c2, c3, c4 = st.columns([2, 1, 1, 1])
with c1:
    ticker = render_ticker_selector(DEFAULT_WATCHLIST, key_prefix="backtest", in_sidebar=False)
with c2:
    period = st.selectbox("Period", ["1y", "2y", "5y"], index=0)
with c3:
    fast_span = st.number_input("Fast EMA", min_value=2, max_value=50, value=12)
with c4:
    slow_span = st.number_input("Slow EMA", min_value=5, max_value=200, value=26)
if not ticker:
    st.info("Vyber aktivum nebo zadej vlastní ticker / název firmy.")
    st.stop()
if st.button("Run Backtest", type="primary"):
    if fast_span >= slow_span:
        st.error("Fast EMA must be smaller than Slow EMA.")
    else:
        with st.spinner(f"Backtesting {ticker}..."):
            try:
                df = load_ohlcv_history(ticker, period=period, interval="1d")
                result = run_backtest(df, fast_span=int(fast_span), slow_span=int(slow_span))
            except Exception as exc:  # noqa: BLE001
                st.error(f"Backtest pro {ticker} selhal: {exc}")
                st.stop()
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Strategy Return", f"{result.total_return_pct * 100:.2f}%")
        m2.metric("Buy & Hold Return", f"{result.buy_and_hold_return_pct * 100:.2f}%")
        m3.metric("Sharpe Ratio", f"{result.sharpe_ratio:.2f}")
        m4.metric("Max Drawdown", f"{result.max_drawdown_pct * 100:.2f}%")
        st.caption(f"Win rate (active days): {result.win_rate_pct * 100:.1f}% | Trades: {result.num_trades}")
        eq_fig, dd_fig = build_equity_drawdown_charts(result.equity_curve, ticker)
        st.plotly_chart(eq_fig, use_container_width=True)
        st.plotly_chart(dd_fig, use_container_width=True)
