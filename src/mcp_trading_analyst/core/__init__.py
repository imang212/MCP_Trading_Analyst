"""Pure analytics layer (no Streamlit, no FastMCP dependencies)."""

from .backtest import BacktestResult, run_backtest
from .config import ASSET_CATEGORIES, DEFAULT_CACHE_TTL_SECONDS, DEFAULT_WATCHLIST, get_db_path
from .consensus import ConsensusResult, Vote, compute_consensus
from .forecast import forecast_asset
from .indicators import compute_all_indicators, compute_atr, compute_bollinger_bands, compute_ema_crossover, compute_macd, compute_rsi
from .market_data import load_ohlcv_from_csv, load_ohlcv_history
from .monte_carlo import MonteCarloResult, run_monte_carlo_simulation

__all__ = [
    "ASSET_CATEGORIES",
    "DEFAULT_CACHE_TTL_SECONDS",
    "DEFAULT_WATCHLIST",
    "BacktestResult",
    "ConsensusResult",
    "MonteCarloResult",
    "Vote",
    "compute_all_indicators",
    "compute_atr",
    "compute_bollinger_bands",
    "compute_consensus",
    "compute_ema_crossover",
    "compute_macd",
    "compute_rsi",
    "forecast_asset",
    "get_db_path",
    "load_ohlcv_from_csv",
    "load_ohlcv_history",
    "run_backtest",
    "run_monte_carlo_simulation",
]
