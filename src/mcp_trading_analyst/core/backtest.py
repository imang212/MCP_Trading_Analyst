"""Deterministic historical strategy backtesting and risk/return statistics."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .indicators import compute_ema_crossover


@dataclass(frozen=True)
class BacktestResult:
    initial_capital: float
    final_equity: float
    total_return_pct: float
    buy_and_hold_return_pct: float
    sharpe_ratio: float
    max_drawdown_pct: float
    win_rate_pct: float
    num_trades: int
    equity_curve: pd.DataFrame

    def to_dict(self, *, include_curve: bool = False) -> dict:
        data: dict = {
            "initial_capital": round(self.initial_capital, 2),
            "final_equity": round(self.final_equity, 2),
            "total_return_pct": round(self.total_return_pct, 4),
            "buy_and_hold_return_pct": round(self.buy_and_hold_return_pct, 4),
            "sharpe_ratio": round(self.sharpe_ratio, 4),
            "max_drawdown_pct": round(self.max_drawdown_pct, 4),
            "win_rate_pct": round(self.win_rate_pct, 4),
            "num_trades": self.num_trades,
        }
        if include_curve:
            curve = self.equity_curve.copy()
            curve["date"] = pd.to_datetime(curve["date"]).dt.strftime("%Y-%m-%d")
            data["equity_curve"] = curve.to_dict(orient="records")
        return data


def run_backtest(
    df: pd.DataFrame,
    *,
    fast_span: int = 12,
    slow_span: int = 26,
    initial_capital: float = 10_000.0,
    fee_bps: float = 5.0,
    trading_days_per_year: int = 252,
) -> BacktestResult:
    """Run a long-only EMA crossover backtest with transaction costs."""
    if len(df) < 2:
        raise ValueError("Need at least 2 OHLCV rows to run a backtest.")
    if initial_capital <= 0:
        raise ValueError("initial_capital must be positive.")

    work = df[["date", "close"]].copy().reset_index(drop=True)
    ema_df = compute_ema_crossover(work, fast_span=fast_span, slow_span=slow_span)
    work["signal"] = (ema_df["ema_spread"] > 0).astype(int)
    # Enter/exit on the next bar to avoid look-ahead bias
    work["position"] = work["signal"].shift(1).fillna(0).astype(int)
    work["market_return"] = work["close"].astype(float).pct_change().fillna(0.0)
    work["turnover"] = work["position"].diff().abs().fillna(0.0)

    fee_rate = fee_bps / 10_000.0
    work["strategy_return"] = work["position"] * work["market_return"] - work["turnover"] * fee_rate
    work["equity"] = initial_capital * (1.0 + work["strategy_return"]).cumprod()
    work["buy_and_hold_equity"] = initial_capital * (1.0 + work["market_return"]).cumprod()

    running_peak = work["equity"].cummax()
    work["drawdown"] = (work["equity"] / running_peak) - 1.0
    max_drawdown = float(work["drawdown"].min())

    ret_std = float(work["strategy_return"].std(ddof=1))
    ret_mean = float(work["strategy_return"].mean())
    sharpe = (ret_mean / ret_std) * np.sqrt(trading_days_per_year) if ret_std > 0 else 0.0

    # Win rate across active days in the market
    active_returns = work.loc[work["position"] == 1, "strategy_return"]
    win_rate = float((active_returns > 0).mean()) if not active_returns.empty else 0.0
    num_trades = int((work["position"].diff().fillna(0) == 1).sum())

    final_equity = float(work["equity"].iloc[-1])
    total_return = (final_equity / initial_capital) - 1.0
    bh_return = (float(work["buy_and_hold_equity"].iloc[-1]) / initial_capital) - 1.0

    return BacktestResult(
        initial_capital=initial_capital,
        final_equity=final_equity,
        total_return_pct=total_return,
        buy_and_hold_return_pct=bh_return,
        sharpe_ratio=float(sharpe),
        max_drawdown_pct=max_drawdown,
        win_rate_pct=win_rate,
        num_trades=num_trades,
        equity_curve=work[["date", "equity", "buy_and_hold_equity", "drawdown", "position"]],
    )
