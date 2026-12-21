"""Monte Carlo return simulation with percentiles and tail-risk metrics."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class MonteCarloResult:
    last_price: float
    horizon_days: int
    simulations: int
    mean_final_price: float
    median_final_price: float
    percentiles: dict[str, float]
    var_95_pct: float
    cvar_95_pct: float
    probability_of_loss: float
    percentile_paths: dict[str, list[float]]

    def to_dict(self, *, include_paths: bool = False) -> dict:
        data: dict = {
            "last_price": round(self.last_price, 4),
            "horizon_days": self.horizon_days,
            "simulations": self.simulations,
            "mean_final_price": round(self.mean_final_price, 4),
            "median_final_price": round(self.median_final_price, 4),
            "percentiles": {k: round(v, 4) for k, v in self.percentiles.items()},
            "var_95_pct": round(self.var_95_pct, 4),
            "cvar_95_pct": round(self.cvar_95_pct, 4),
            "probability_of_loss": round(self.probability_of_loss, 4),
        }
        if include_paths:
            data["percentile_paths"] = {
                k: [round(x, 4) for x in v] for k, v in self.percentile_paths.items()
            }
        return data


def run_monte_carlo_simulation(
    df: pd.DataFrame,
    *,
    horizon_days: int = 30,
    simulations: int = 1000,
    seed: int | None = 42,
) -> MonteCarloResult:
    """Simulate future price paths using log-return geometric Brownian motion."""
    if horizon_days <= 0:
        raise ValueError("horizon_days must be positive.")
    if simulations <= 0:
        raise ValueError("simulations must be positive.")
    if len(df) < 2:
        raise ValueError("Need at least 2 price rows for Monte Carlo simulation.")

    close = df["close"].astype(float)
    log_returns = np.log(close / close.shift(1)).dropna().to_numpy()
    if log_returns.size == 0:
        raise ValueError("Not enough valid log returns for simulation.")

    mu = float(np.mean(log_returns))
    sigma = float(np.std(log_returns, ddof=1)) if log_returns.size > 1 else 0.0
    last_price = float(close.iloc[-1])

    rng = np.random.default_rng(seed)
    shocks = rng.normal(loc=mu, scale=sigma, size=(simulations, horizon_days))
    cum_returns = np.cumsum(shocks, axis=1)
    paths = last_price * np.exp(cum_returns)

    final_prices = paths[:, -1]
    final_returns = (final_prices - last_price) / last_price

    var_threshold = float(np.percentile(final_returns, 5))
    tail_losses = final_returns[final_returns <= var_threshold]
    cvar_95 = float(np.mean(tail_losses)) if tail_losses.size else var_threshold

    pct_levels = [5, 25, 50, 75, 95]
    percentiles = {f"p{p}": float(np.percentile(final_prices, p)) for p in pct_levels}
    percentile_paths = {
        f"p{p}": np.percentile(paths, p, axis=0).tolist() for p in [5, 50, 95]
    }

    return MonteCarloResult(
        last_price=last_price,
        horizon_days=horizon_days,
        simulations=simulations,
        mean_final_price=float(np.mean(final_prices)),
        median_final_price=float(np.median(final_prices)),
        percentiles=percentiles,
        var_95_pct=var_threshold,
        cvar_95_pct=cvar_95,
        probability_of_loss=float(np.mean(final_prices < last_price)),
        percentile_paths=percentile_paths,
    )
