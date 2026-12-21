"""Deterministic tests for backtesting and Monte Carlo simulation."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from mcp_trading_analyst.core.backtest import run_backtest
from mcp_trading_analyst.core.market_data import load_ohlcv_from_csv
from mcp_trading_analyst.core.monte_carlo import run_monte_carlo_simulation

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "sample_ohlcv.csv"


@pytest.fixture
def sample_df() -> pd.DataFrame:
    return load_ohlcv_from_csv(FIXTURE_PATH)


def test_backtest_is_deterministic(sample_df: pd.DataFrame) -> None:
    first = run_backtest(sample_df, fast_span=10, slow_span=25, initial_capital=10_000.0)
    second = run_backtest(sample_df, fast_span=10, slow_span=25, initial_capital=10_000.0)

    assert first.final_equity == second.final_equity
    assert first.sharpe_ratio == second.sharpe_ratio
    assert first.max_drawdown_pct <= 0.0
    assert 0.0 <= first.win_rate_pct <= 1.0
    assert len(first.equity_curve) == len(sample_df)


def test_backtest_uptrend_positive_return() -> None:
    dates = pd.date_range("2025-01-01", periods=80, freq="B")
    close = pd.Series([100.0 + i * 1.0 for i in range(80)])
    df = pd.DataFrame(
        {
            "date": dates,
            "open": close,
            "high": close + 0.5,
            "low": close - 0.5,
            "close": close,
            "volume": 100_000,
        }
    )
    res = run_backtest(df, fast_span=5, slow_span=15, fee_bps=0.0)
    assert res.total_return_pct > 0.0
    assert res.final_equity > res.initial_capital
    assert res.max_drawdown_pct == 0.0


def test_monte_carlo_seed_reproducibility(sample_df: pd.DataFrame) -> None:
    a = run_monte_carlo_simulation(sample_df, horizon_days=20, simulations=500, seed=123)
    b = run_monte_carlo_simulation(sample_df, horizon_days=20, simulations=500, seed=123)

    assert a.percentiles == b.percentiles
    assert a.var_95_pct == b.var_95_pct
    assert a.cvar_95_pct == b.cvar_95_pct
    assert a.percentiles["p5"] <= a.percentiles["p50"] <= a.percentiles["p95"]
    assert a.cvar_95_pct <= a.var_95_pct
    assert 0.0 <= a.probability_of_loss <= 1.0
    assert len(a.percentile_paths["p50"]) == 20
