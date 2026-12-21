"""MCP Prompt templates: asset_briefing and portfolio_risk_review."""

from __future__ import annotations

from fastmcp import FastMCP


def register_prompts(mcp: FastMCP) -> None:
    """Register analytical prompt templates on the given FastMCP server."""

    @mcp.prompt()
    def asset_briefing(ticker: str, horizon_days: int = 30) -> str:
        """Generate a structured single-asset technical and risk briefing prompt."""
        symbol = ticker.upper().strip()
        return (
            f"Prepare a concise, evidence-based analyst briefing for {symbol}.\n"
            f"1. Call `analyze_asset` for {symbol} and summarize the indicator readings and consensus votes.\n"
            f"2. Call `run_monte_carlo` with horizon_days={horizon_days} to outline upside/downside percentiles, VaR 95%, and CVaR 95%.\n"
            f"3. Call `backtest` for {symbol} and report Sharpe ratio, max drawdown, and win rate vs. buy-and-hold.\n"
            "4. Close with key risks and state clearly that this is informational analysis, not financial advice."
        )

    @mcp.prompt()
    def portfolio_risk_review(tickers: str = "AAPL,MSFT,SPY,GLD,BTC-USD", horizon_days: int = 30) -> str:
        """Generate a portfolio-level risk and signal review prompt."""
        symbols = [item.strip().upper() for item in tickers.split(",") if item.strip()]
        joined = ", ".join(symbols)
        return (
            f"Conduct a risk review for the following watchlist: {joined}.\n"
            f"1. Call `scan_market` for [{joined}] and group assets by BUY / HOLD / SELL consensus.\n"
            f"2. Call `run_monte_carlo` (horizon_days={horizon_days}) for the top 3 assets with the strongest absolute signals or highest expected volatility.\n"
            "3. Highlight tail-risk concentrations, drawdown exposure, and diversification considerations.\n"
            "4. Include a clear note that this output is for research purposes only, not financial advice."
        )
