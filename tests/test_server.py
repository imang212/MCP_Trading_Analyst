"""Async FastMCP in-memory integration tests (no live API calls)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastmcp import Client

from mcp_trading_analyst.core.market_data import load_ohlcv_from_csv
from mcp_trading_analyst.mcp_server.server import create_server

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "sample_ohlcv.csv"


def _make_offline_server():
    fixture_df = load_ohlcv_from_csv(FIXTURE_PATH)

    def fake_loader(ticker: str, period: str, interval: str):
        return fixture_df.copy()

    return create_server(data_loader=fake_loader)


def _extract_json(result) -> dict:
    structured = getattr(result, "structured_content", None) or getattr(result, "data", None)
    if isinstance(structured, dict):
        return structured
    for item in getattr(result, "content", []):
        text = getattr(item, "text", None)
        if text:
            return json.loads(text)
    raise AssertionError(f"Could not extract JSON payload from result: {result!r}")


async def test_server_exposes_expected_surface() -> None:
    server = _make_offline_server()
    async with Client(server) as client:
        tools = await client.list_tools()
        tool_names = {t.name for t in tools}
        assert {"analyze_asset", "scan_market", "run_monte_carlo", "backtest", "forecast"}.issubset(
            tool_names
        )

        resources = await client.list_resources()
        resource_uris = {str(r.uri) for r in resources}
        assert "market://watchlist" in resource_uris

        prompts = await client.list_prompts()
        prompt_names = {p.name for p in prompts}
        assert {"asset_briefing", "portfolio_risk_review"}.issubset(prompt_names)


async def test_resources_and_tools_end_to_end() -> None:
    server = _make_offline_server()
    async with Client(server) as client:
        watchlist_res = await client.read_resource("market://watchlist")
        watchlist_data = json.loads(watchlist_res[0].text)
        assert "AAPL" in watchlist_data["watchlist"]

        ind_res = await client.read_resource("market://assets/AAPL/indicators")
        ind_data = json.loads(ind_res[0].text)
        assert ind_data["ticker"] == "AAPL"
        assert "consensus" in ind_data

        analysis = _extract_json(await client.call_tool("analyze_asset", {"ticker": "AAPL"}))
        assert analysis["ticker"] == "AAPL"
        assert analysis["consensus"]["signal"] in {"BUY", "HOLD", "SELL"}

        scan = _extract_json(
            await client.call_tool("scan_market", {"tickers": ["AAPL", "MSFT"]})
        )
        assert scan["count"] == 2
        assert scan["errors"] == []

        mc = _extract_json(
            await client.call_tool(
                "run_monte_carlo",
                {"ticker": "AAPL", "horizon_days": 15, "simulations": 300, "seed": 7},
            )
        )
        assert mc["horizon_days"] == 15
        assert "var_95_pct" in mc

        bt = _extract_json(await client.call_tool("backtest", {"ticker": "AAPL"}))
        assert "sharpe_ratio" in bt
        assert "max_drawdown_pct" in bt


async def test_prompts_render() -> None:
    server = _make_offline_server()
    async with Client(server) as client:
        briefing = await client.get_prompt("asset_briefing", {"ticker": "MSFT", "horizon_days": 30})
        assert briefing.messages
        assert "MSFT" in briefing.messages[0].content.text

        review = await client.get_prompt("portfolio_risk_review", {"tickers": "AAPL,SPY"})
        assert review.messages
        assert "AAPL" in review.messages[0].content.text
