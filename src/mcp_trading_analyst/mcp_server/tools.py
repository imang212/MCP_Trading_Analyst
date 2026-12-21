"""MCP Tools: analyze_asset, scan_market, run_monte_carlo, backtest, and forecast."""

from __future__ import annotations

from collections.abc import Callable

import pandas as pd
from fastmcp import FastMCP

from mcp_trading_analyst.core.backtest import run_backtest
from mcp_trading_analyst.core.config import DEFAULT_WATCHLIST
from mcp_trading_analyst.core.consensus import compute_consensus
from mcp_trading_analyst.core.forecast import forecast_asset
from mcp_trading_analyst.core.indicators import compute_all_indicators
from mcp_trading_analyst.core.monte_carlo import run_monte_carlo_simulation
from mcp_trading_analyst.core.market_data import search_tickers

SearchFn = Callable[[str, int], list[dict[str, str | None]]]
DataLoader = Callable[[str, str, str], pd.DataFrame]


def _round_or_none(value: object, digits: int = 4) -> float | None:
    if pd.isna(value):
        return None
    return round(float(value), digits)


def register_tools(mcp: FastMCP, load_data: DataLoader, search_fn: SearchFn = search_tickers,) -> None:
    """Register analytical tools on the given FastMCP server."""
    @mcp.tool()
    def search_ticker(query: str, max_results: int = 5) -> dict:
        """Resolve a company name or keyword to Yahoo Finance ticker symbols.
        Call this before analysis tools when the exact ticker or exchange suffix
        is uncertain (e.g. European listings like .PR, .HE, .DE).
        """
        matches = search_fn(query, max_results)
        return {"query": query.strip(), "count": len(matches), "matches": matches}
    @mcp.tool()
    def analyze_asset(
        ticker: str,
        period: str = "1y",
        interval: str = "1d",
    ) -> dict:
        """Compute technical indicators and voting consensus for a single asset."""
        symbol = ticker.upper().strip()
        df = load_data(symbol, period, interval)
        ind_df = compute_all_indicators(df)
        latest = ind_df.iloc[-1]
        consensus = compute_consensus(ind_df)

        return {
            "ticker": symbol,
            "period": period,
            "interval": interval,
            "as_of": pd.to_datetime(latest["date"]).strftime("%Y-%m-%d"),
            "close": _round_or_none(latest["close"]),
            "indicators": {
                "ema_12": _round_or_none(latest["ema_12"]),
                "ema_26": _round_or_none(latest["ema_26"]),
                "rsi_14": _round_or_none(latest["rsi_14"], 2),
                "bb_upper": _round_or_none(latest["bb_upper"]),
                "bb_middle": _round_or_none(latest["bb_middle"]),
                "bb_lower": _round_or_none(latest["bb_lower"]),
                "macd": _round_or_none(latest["macd"]),
                "macd_signal": _round_or_none(latest["macd_signal"]),
                "macd_hist": _round_or_none(latest["macd_hist"]),
                "atr_14": _round_or_none(latest["atr_14"]),
            },
            "consensus": consensus.to_dict(),
        }

    @mcp.tool()
    def scan_market(
        tickers: list[str] | None = None,
        period: str = "6mo",
        interval: str = "1d",
    ) -> dict:
        """Scan multiple tickers and return their consensus signals sorted by score."""
        symbols = [t.upper().strip() for t in (tickers or DEFAULT_WATCHLIST)]
        rows: list[dict] = []
        errors: list[dict] = []

        for symbol in symbols:
            try:
                df = load_data(symbol, period, interval)
                ind_df = compute_all_indicators(df)
                latest = ind_df.iloc[-1]
                consensus = compute_consensus(ind_df)
                rows.append(
                    {
                        "ticker": symbol,
                        "as_of": pd.to_datetime(latest["date"]).strftime("%Y-%m-%d"),
                        "close": _round_or_none(latest["close"]),
                        "rsi_14": _round_or_none(latest["rsi_14"], 2),
                        "signal": consensus.signal,
                        "score": round(consensus.score, 4),
                        "buy_votes": consensus.buy_votes,
                        "hold_votes": consensus.hold_votes,
                        "sell_votes": consensus.sell_votes,
                    }
                )
            except Exception as exc:  # noqa: BLE001
                errors.append({"ticker": symbol, "error": str(exc)})

        rows.sort(key=lambda item: item["score"], reverse=True)
        return {"count": len(rows), "results": rows, "errors": errors}

    @mcp.tool()
    def run_monte_carlo(
        ticker: str,
        horizon_days: int = 30,
        simulations: int = 1000,
        period: str = "1y",
        seed: int | None = 42,
    ) -> dict:
        """Run a Monte Carlo return simulation and return percentile & tail-risk stats."""
        symbol = ticker.upper().strip()
        df = load_data(symbol, period, "1d")
        result = run_monte_carlo_simulation(
            df,
            horizon_days=horizon_days,
            simulations=simulations,
            seed=seed,
        )
        return {"ticker": symbol, **result.to_dict(include_paths=False)}

    @mcp.tool()
    def backtest(
        ticker: str,
        fast_span: int = 12,
        slow_span: int = 26,
        initial_capital: float = 10_000.0,
        fee_bps: float = 5.0,
        period: str = "1y",
    ) -> dict:
        """Backtest an EMA crossover strategy and report return, Sharpe, drawdown, and win rate."""
        symbol = ticker.upper().strip()
        df = load_data(symbol, period, "1d")
        result = run_backtest(
            df,
            fast_span=fast_span,
            slow_span=slow_span,
            initial_capital=initial_capital,
            fee_bps=fee_bps,
        )
        return {"ticker": symbol, **result.to_dict(include_curve=False)}

    @mcp.tool()
    def forecast(
        ticker: str,
        horizon_days: int = 30,
        period: str = "2y",
    ) -> dict:
        """Generate an optional Prophet price forecast (requires the [forecast] extra)."""
        symbol = ticker.upper().strip()
        df = load_data(symbol, period, "1d")
        return {"ticker": symbol, **forecast_asset(df, horizon_days=horizon_days)}
