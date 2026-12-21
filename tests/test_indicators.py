"""Unit tests for core technical indicators and consensus voting logic."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from mcp_trading_analyst.core.consensus import compute_consensus
from mcp_trading_analyst.core.indicators import (
    compute_all_indicators,
    compute_atr,
    compute_bollinger_bands,
    compute_ema_crossover,
    compute_macd,
    compute_rsi,
)
from mcp_trading_analyst.core.market_data import load_ohlcv_from_csv

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "sample_ohlcv.csv"


@pytest.fixture
def sample_df() -> pd.DataFrame:
    return load_ohlcv_from_csv(FIXTURE_PATH)


def test_ema_crossover_columns_and_validation(sample_df: pd.DataFrame) -> None:
    ema_df = compute_ema_crossover(sample_df, fast_span=12, slow_span=26)
    assert list(ema_df.columns) == ["ema_12", "ema_26", "ema_spread"]
    assert len(ema_df) == len(sample_df)
    assert (ema_df["ema_spread"] == ema_df["ema_12"] - ema_df["ema_26"]).all()

    with pytest.raises(ValueError):
        compute_ema_crossover(sample_df, fast_span=26, slow_span=12)


def test_rsi_bounds(sample_df: pd.DataFrame) -> None:
    rsi = compute_rsi(sample_df, period=14).dropna()
    assert not rsi.empty
    assert (rsi >= 0.0).all()
    assert (rsi <= 100.0).all()


def test_bollinger_bands_ordering(sample_df: pd.DataFrame) -> None:
    bb = compute_bollinger_bands(sample_df, window=20, num_std=2.0).dropna()
    assert not bb.empty
    assert (bb["bb_upper"] >= bb["bb_middle"]).all()
    assert (bb["bb_middle"] >= bb["bb_lower"]).all()


def test_macd_and_atr(sample_df: pd.DataFrame) -> None:
    macd = compute_macd(sample_df)
    assert list(macd.columns) == ["macd", "macd_signal", "macd_hist"]
    assert ((macd["macd"] - macd["macd_signal"]) - macd["macd_hist"]).abs().max() < 1e-12

    atr = compute_atr(sample_df, period=14).dropna()
    assert not atr.empty
    assert (atr >= 0.0).all()


def test_consensus_all_buy_and_all_sell() -> None:
    bullish = pd.DataFrame(
        [{"ema_spread": 2.5, "rsi_14": 25.0, "bb_percent_b": 0.05, "macd_hist": 0.8}]
    )
    res_buy = compute_consensus(bullish)
    assert res_buy.signal == "BUY"
    assert res_buy.buy_votes == 4
    assert res_buy.sell_votes == 0
    assert res_buy.score == 1.0

    bearish = pd.DataFrame(
        [{"ema_spread": -2.5, "rsi_14": 78.0, "bb_percent_b": 0.95, "macd_hist": -0.8}]
    )
    res_sell = compute_consensus(bearish)
    assert res_sell.signal == "SELL"
    assert res_sell.sell_votes == 4
    assert res_sell.buy_votes == 0
    assert res_sell.score == -1.0


def test_compute_all_indicators_and_consensus(sample_df: pd.DataFrame) -> None:
    ind_df = compute_all_indicators(sample_df)
    consensus = compute_consensus(ind_df)
    assert consensus.signal in {"BUY", "HOLD", "SELL"}
    assert consensus.buy_votes + consensus.hold_votes + consensus.sell_votes == 4
