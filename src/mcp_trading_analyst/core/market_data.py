"""Market data provider using yfinance with a local DuckDB OHLCV cache."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

import duckdb
import pandas as pd

from .config import (
    DEFAULT_CACHE_TTL_SECONDS,
    DEFAULT_HISTORY_INTERVAL,
    DEFAULT_HISTORY_PERIOD,
    get_db_path,
)

OHLCV_COLUMNS = ["date", "open", "high", "low", "close", "volume"]


def _normalize_ohlcv(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize a raw OHLCV DataFrame to standard lowercase columns."""
    out = df.copy()
    if isinstance(out.columns, pd.MultiIndex):
        out.columns = [col[0] for col in out.columns]
    if "Date" in out.columns or "Datetime" in out.columns:
        out = out.rename(columns={"Date": "date", "Datetime": "date"})
    elif "date" not in {str(c).lower() for c in out.columns}:
        out = out.reset_index()
        out = out.rename(columns={out.columns[0]: "date"})

    out.columns = [str(c).strip().lower() for c in out.columns]
    missing = [c for c in OHLCV_COLUMNS if c not in out.columns]
    if missing:
        raise ValueError(f"OHLCV dataset is missing required columns: {missing}")

    out = out[OHLCV_COLUMNS].copy()
    out["date"] = pd.to_datetime(out["date"]).dt.tz_localize(None)
    for col in ["open", "high", "low", "close", "volume"]:
        out[col] = pd.to_numeric(out[col], errors="coerce")
    out = out.dropna(subset=["date", "close"]).sort_values("date").reset_index(drop=True)
    return out


def _init_cache_tables(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ohlcv_cache (
            ticker VARCHAR NOT NULL,
            period VARCHAR NOT NULL,
            interval VARCHAR NOT NULL,
            date TIMESTAMP NOT NULL,
            open DOUBLE,
            high DOUBLE,
            low DOUBLE,
            close DOUBLE,
            volume DOUBLE,
            PRIMARY KEY (ticker, period, interval, date)
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS cache_meta (
            ticker VARCHAR NOT NULL,
            period VARCHAR NOT NULL,
            interval VARCHAR NOT NULL,
            fetched_at TIMESTAMP NOT NULL,
            PRIMARY KEY (ticker, period, interval)
        )
        """
    )


def load_ohlcv_from_csv(path: str | Path) -> pd.DataFrame:
    """Load and normalize OHLCV data from a local CSV file (useful for offline tests)."""
    df = pd.read_csv(path)
    return _normalize_ohlcv(df)


def _fetch_from_yfinance(ticker: str, period: str, interval: str) -> pd.DataFrame:
    import yfinance as yf

    raw = yf.download(
        tickers=ticker,
        period=period,
        interval=interval,
        auto_adjust=True,
        progress=False,
    )
    if raw is None or raw.empty:
        raise ValueError(f"No market data returned by yfinance for ticker '{ticker}'.")
    return _normalize_ohlcv(raw)


def load_ohlcv_history(
    ticker: str,
    period: str = DEFAULT_HISTORY_PERIOD,
    interval: str = DEFAULT_HISTORY_INTERVAL,
    *,
    cache_ttl_seconds: int = DEFAULT_CACHE_TTL_SECONDS,
    db_path: Path | None = None,
    force_refresh: bool = False,
    fetcher: Callable[[str, str, str], pd.DataFrame] | None = None,
) -> pd.DataFrame:
    """Load OHLCV history using DuckDB as a TTL cache in front of yfinance."""
    symbol = ticker.upper().strip()
    target_db = db_path or get_db_path()
    target_db.parent.mkdir(parents=True, exist_ok=True)
    fetch_fn = fetcher or _fetch_from_yfinance
    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)

    with duckdb.connect(str(target_db)) as con:
        _init_cache_tables(con)

        if not force_refresh and cache_ttl_seconds > 0:
            meta = con.execute(
                """
                SELECT fetched_at
                FROM cache_meta
                WHERE ticker = ? AND period = ? AND interval = ?
                """,
                [symbol, period, interval],
            ).fetchone()
            if meta is not None:
                fetched_at: datetime = meta[0]
                if now_utc - fetched_at <= timedelta(seconds=cache_ttl_seconds):
                    cached = con.execute(
                        """
                        SELECT date, open, high, low, close, volume
                        FROM ohlcv_cache
                        WHERE ticker = ? AND period = ? AND interval = ?
                        ORDER BY date
                        """,
                        [symbol, period, interval],
                    ).df()
                    if not cached.empty:
                        return cached

        fresh = _normalize_ohlcv(fetch_fn(symbol, period, interval))
        to_store = fresh.copy()
        to_store.insert(0, "interval", interval)
        to_store.insert(0, "period", period)
        to_store.insert(0, "ticker", symbol)

        con.execute(
            "DELETE FROM ohlcv_cache WHERE ticker = ? AND period = ? AND interval = ?",
            [symbol, period, interval],
        )
        con.register("fresh_ohlcv_df", to_store)
        con.execute(
            """
            INSERT INTO ohlcv_cache (ticker, period, interval, date, open, high, low, close, volume)
            SELECT ticker, period, interval, date, open, high, low, close, volume
            FROM fresh_ohlcv_df
            """
        )
        con.unregister("fresh_ohlcv_df")
        con.execute(
            """
            INSERT INTO cache_meta (ticker, period, interval, fetched_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT (ticker, period, interval)
            DO UPDATE SET fetched_at = excluded.fetched_at
            """,
            [symbol, period, interval, now_utc],
        )
        return fresh

def search_tickers(query: str, max_results: int = 5) -> list[dict[str, str | None]]:
    """Search Yahoo Finance for ticker symbols matching a company name or keyword."""
    cleaned = query.strip()
    if not cleaned:
        raise ValueError("Search query cannot be empty.")
    import yfinance as yf
    limit = max(1, min(int(max_results), 20))
    search = yf.Search(cleaned, max_results=limit)
    quotes = getattr(search, "quotes", None) or []
    return [
        {
            "symbol": item.get("symbol"),
            "name": item.get("shortname") or item.get("longname"),
            "exchange": item.get("exchange"),
            "quote_type": item.get("quoteType"),
        }
        for item in quotes
        if item.get("symbol")
    ]