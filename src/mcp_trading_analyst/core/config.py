"""Configuration defaults: watchlist, asset categories, and DuckDB cache settings."""

from __future__ import annotations

import os
from pathlib import Path

ASSET_CATEGORIES: dict[str, list[str]] = {
    "equities": ["AAPL", "MSFT", "NVDA", "GOOGL", "AMZN"],
    "etfs": ["SPY", "QQQ", "GLD"],
    "crypto": ["BTC-USD", "ETH-USD"],
}

DEFAULT_WATCHLIST: list[str] = [
    ticker for tickers in ASSET_CATEGORIES.values() for ticker in tickers
]

DEFAULT_CACHE_TTL_SECONDS: int = int(os.getenv("MCP_TRADING_CACHE_TTL", "3600"))
DEFAULT_HISTORY_PERIOD: str = "1y"
DEFAULT_HISTORY_INTERVAL: str = "1d"


def get_data_dir() -> Path:
    """Return the local data directory used for the DuckDB market cache."""
    raw = os.getenv("MCP_TRADING_DATA_DIR")
    if raw:
        path = Path(raw)
    else:
        path = Path.cwd() / "data"
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_db_path() -> Path:
    """Return the path to the local DuckDB OHLCV cache database."""
    return get_data_dir() / "market_cache.duckdb"
