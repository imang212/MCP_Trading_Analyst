"""Multi-ticker consensus market scanner page."""
from __future__ import annotations
import pandas as pd
import streamlit as st
from mcp_trading_analyst.core.config import DEFAULT_WATCHLIST
from mcp_trading_analyst.core.consensus import compute_consensus
from mcp_trading_analyst.core.indicators import compute_all_indicators
from mcp_trading_analyst.core.market_data import load_ohlcv_history

st.title("Market Scanner")
selected = st.multiselect("Watchlist", DEFAULT_WATCHLIST, default=DEFAULT_WATCHLIST[:5])
custom_raw = st.text_input("Custom tickers (comma-separated)", placeholder="e.g. TSLA, CEZ.PR, NOKIA.HE, EURUSD=X",)
custom_symbols = [t.strip().upper() for t in custom_raw.split(",") if t.strip()]
symbols = list(dict.fromkeys([*selected, *custom_symbols]))
period = st.selectbox("Lookback Period", ["3mo", "6mo", "1y"], index=1)
if st.button("Run Scan", type="primary") and selected:
    rows: list[dict] = []
    errors: list[str] = []
    with st.spinner("Scanning tickers..."):
        for symbol in selected:
            try:
                df = load_ohlcv_history(symbol, period=period)
                ind_df = compute_all_indicators(df)
                latest = ind_df.iloc[-1]
                consensus = compute_consensus(ind_df)
                rows.append(
                    {
                        "Ticker": symbol,
                        "Close": round(float(latest["close"]), 2),
                        "RSI (14)": round(float(latest["rsi_14"]), 1),
                        "Signal": consensus.signal,
                        "Score": round(consensus.score, 2),
                        "Buy": consensus.buy_votes,
                        "Hold": consensus.hold_votes,
                        "Sell": consensus.sell_votes,
                    }
                )
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{symbol}: {exc}")

    if rows:
        result_df = pd.DataFrame(rows).sort_values("Score", ascending=False)
        st.dataframe(result_df, use_container_width=True, hide_index=True)
    for err in errors:
        st.warning(err)
