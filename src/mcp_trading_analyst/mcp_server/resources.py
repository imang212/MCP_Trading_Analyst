"""MCP Resources: market://watchlist and market://assets/{ticker}/indicators."""

from __future__ import annotations

import json
from collections.abc import Callable

import pandas as pd
from fastmcp import FastMCP

from mcp_trading_analyst.core.config import ASSET_CATEGORIES, DEFAULT_WATCHLIST
from mcp_trading_analyst.core.consensus import compute_consensus
from mcp_trading_analyst.core.indicators import compute_all_indicators

DataLoader = Callable[[str, str, str], pd.DataFrame]


def _round_or_none(value: object, digits: int = 4) -> float | None:
    if pd.isna(value):
        return None
    return round(float(value), digits)


def register_resources(mcp: FastMCP, load_data: DataLoader) -> None:
    """Register read-only market resources on the given FastMCP server."""

    @mcp.resource("market://watchlist")
    def get_watchlist() -> str:
        """Return the default watchlist grouped by asset category."""
        payload = {
            "watchlist": DEFAULT_WATCHLIST,
            "categories": ASSET_CATEGORIES,
        }
        return json.dumps(payload, indent=2)

    @mcp.resource("market://assets/{ticker}/indicators")
    def get_asset_indicators(ticker: str) -> str:
        """Return the latest technical indicator snapshot and consensus for a ticker."""
        symbol = ticker.upper().strip()
        df = load_data(symbol, "1y", "1d")
        ind_df = compute_all_indicators(df)
        latest = ind_df.iloc[-1]
        consensus = compute_consensus(ind_df)

        payload = {
            "ticker": symbol,
            "as_of": pd.to_datetime(latest["date"]).strftime("%Y-%m-%d"),
            "close": _round_or_none(latest["close"]),
            "indicators": {
                "ema_12": _round_or_none(latest["ema_12"]),
                "ema_26": _round_or_none(latest["ema_26"]),
                "ema_spread": _round_or_none(latest["ema_spread"]),
                "rsi_14": _round_or_none(latest["rsi_14"], 2),
                "bb_upper": _round_or_none(latest["bb_upper"]),
                "bb_middle": _round_or_none(latest["bb_middle"]),
                "bb_lower": _round_or_none(latest["bb_lower"]),
                "bb_percent_b": _round_or_none(latest["bb_percent_b"]),
                "macd": _round_or_none(latest["macd"]),
                "macd_signal": _round_or_none(latest["macd_signal"]),
                "macd_hist": _round_or_none(latest["macd_hist"]),
                "atr_14": _round_or_none(latest["atr_14"]),
            },
            "consensus": consensus.to_dict(),
        }
        return json.dumps(payload, indent=2)
