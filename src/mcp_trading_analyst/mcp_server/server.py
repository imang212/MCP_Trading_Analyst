"""FastMCP server assembly and CLI entrypoint (stdio or Streamable HTTP)."""

from __future__ import annotations

import argparse
from collections.abc import Callable

import pandas as pd
from fastmcp import FastMCP

from mcp_trading_analyst.core.market_data import load_ohlcv_history

from .prompts import register_prompts
from .resources import register_resources
from .tools import register_tools

DataLoader = Callable[[str, str, str], pd.DataFrame]


def _default_data_loader(ticker: str, period: str, interval: str) -> pd.DataFrame:
    return load_ohlcv_history(ticker=ticker, period=period, interval=interval)


def create_server(
    *,
    name: str = "MCP Trading Analyst",
    data_loader: DataLoader | None = None,
) -> FastMCP:
    """Create and configure a FastMCP server instance."""
    server = FastMCP(name)
    loader = data_loader or _default_data_loader

    register_resources(server, loader)
    register_tools(server, loader)
    register_prompts(server)
    return server


mcp = create_server()


def main(argv: list[str] | None = None) -> None:
    """Run the MCP Trading Analyst server via stdio or Streamable HTTP."""
    parser = argparse.ArgumentParser(description="Run the MCP Trading Analyst FastMCP server.")
    parser.add_argument(
        "--transport",
        choices=["stdio", "streamable-http"],
        default="stdio",
        help="MCP transport protocol (default: stdio).",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Host for streamable-http transport.")
    parser.add_argument("--port", type=int, default=8000, help="Port for streamable-http transport.")
    args = parser.parse_args(argv)

    if args.transport == "streamable-http":
        mcp.run(transport="streamable-http", host=args.host, port=args.port)
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
