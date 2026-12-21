"""Technical indicators: EMA crossover, RSI, Bollinger Bands, MACD, and ATR."""

from __future__ import annotations

import numpy as np
import pandas as pd


def compute_ema_crossover(
    df: pd.DataFrame,
    fast_span: int = 12,
    slow_span: int = 26,
) -> pd.DataFrame:
    """Compute fast/slow EMAs and their spread."""
    if fast_span <= 0 or slow_span <= 0:
        raise ValueError("EMA spans must be positive integers.")
    if fast_span >= slow_span:
        raise ValueError("fast_span must be smaller than slow_span.")

    close = df["close"].astype(float)
    ema_fast = close.ewm(span=fast_span, adjust=False).mean()
    ema_slow = close.ewm(span=slow_span, adjust=False).mean()
    return pd.DataFrame(
        {
            f"ema_{fast_span}": ema_fast,
            f"ema_{slow_span}": ema_slow,
            "ema_spread": ema_fast - ema_slow,
        },
        index=df.index,
    )


def compute_rsi(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Compute Wilder's Relative Strength Index (RSI) in range [0, 100]."""
    if period <= 0:
        raise ValueError("RSI period must be a positive integer.")

    delta = df["close"].astype(float).diff()
    gain = delta.clip(lower=0.0)
    loss = (-delta).clip(lower=0.0)

    avg_gain = gain.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()

    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    rsi = 100.0 - (100.0 / (1.0 + rs))
    rsi = rsi.where(avg_loss != 0.0, 100.0)
    rsi = rsi.where(~((avg_gain == 0.0) & (avg_loss == 0.0)), 50.0)
    rsi.name = f"rsi_{period}"
    return rsi


def compute_bollinger_bands(
    df: pd.DataFrame,
    window: int = 20,
    num_std: float = 2.0,
) -> pd.DataFrame:
    """Compute Bollinger Bands (middle, upper, lower) and percent-b."""
    if window <= 1:
        raise ValueError("Bollinger window must be greater than 1.")

    close = df["close"].astype(float)
    middle = close.rolling(window=window, min_periods=window).mean()
    std = close.rolling(window=window, min_periods=window).std(ddof=0)
    upper = middle + num_std * std
    lower = middle - num_std * std
    width = (upper - lower).replace(0.0, np.nan)
    percent_b = (close - lower) / width

    return pd.DataFrame(
        {
            "bb_middle": middle,
            "bb_upper": upper,
            "bb_lower": lower,
            "bb_percent_b": percent_b,
        },
        index=df.index,
    )


def compute_macd(
    df: pd.DataFrame,
    fast_span: int = 12,
    slow_span: int = 26,
    signal_span: int = 9,
) -> pd.DataFrame:
    """Compute MACD line, signal line, and histogram."""
    close = df["close"].astype(float)
    ema_fast = close.ewm(span=fast_span, adjust=False).mean()
    ema_slow = close.ewm(span=slow_span, adjust=False).mean()
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal_span, adjust=False).mean()
    histogram = macd_line - signal_line

    return pd.DataFrame(
        {
            "macd": macd_line,
            "macd_signal": signal_line,
            "macd_hist": histogram,
        },
        index=df.index,
    )


def compute_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Compute Average True Range (ATR)."""
    if period <= 0:
        raise ValueError("ATR period must be a positive integer.")

    high = df["high"].astype(float)
    low = df["low"].astype(float)
    prev_close = df["close"].astype(float).shift(1)

    tr = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr = tr.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    atr.name = f"atr_{period}"
    return atr


def compute_all_indicators(
    df: pd.DataFrame,
    *,
    ema_fast: int = 12,
    ema_slow: int = 26,
    rsi_period: int = 14,
    bb_window: int = 20,
    bb_std: float = 2.0,
    macd_signal: int = 9,
    atr_period: int = 14,
) -> pd.DataFrame:
    """Return a copy of the OHLCV DataFrame enriched with all technical indicators."""
    result = df.copy()
    ema_df = compute_ema_crossover(result, fast_span=ema_fast, slow_span=ema_slow)
    rsi = compute_rsi(result, period=rsi_period)
    bb_df = compute_bollinger_bands(result, window=bb_window, num_std=bb_std)
    macd_df = compute_macd(
        result, fast_span=ema_fast, slow_span=ema_slow, signal_span=macd_signal
    )
    atr = compute_atr(result, period=atr_period)

    return pd.concat([result, ema_df, rsi, bb_df, macd_df, atr], axis=1)
