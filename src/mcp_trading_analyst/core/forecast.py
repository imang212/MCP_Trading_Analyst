"""Optional Prophet forecasting wrapper (lazy-imported)."""

from __future__ import annotations

import pandas as pd


def forecast_asset(df: pd.DataFrame, *, horizon_days: int = 30) -> dict:
    """Forecast closing prices using Prophet when the optional [forecast] extra is installed."""
    if horizon_days <= 0:
        raise ValueError("horizon_days must be positive.")

    try:
        from prophet import Prophet
    except ImportError as exc:
        raise RuntimeError(
            "Prophet is not installed. Install it with: uv sync --extra forecast"
        ) from exc

    train = pd.DataFrame(
        {
            "ds": pd.to_datetime(df["date"]).dt.tz_localize(None),
            "y": df["close"].astype(float),
        }
    ).dropna()
    if len(train) < 30:
        raise ValueError("Prophet forecasting requires at least 30 observations.")

    model = Prophet(daily_seasonality=False, weekly_seasonality=True, yearly_seasonality=True)
    model.fit(train)

    future = model.make_future_dataframe(periods=horizon_days)
    forecast = model.predict(future).tail(horizon_days)

    points = [
        {
            "date": row["ds"].strftime("%Y-%m-%d"),
            "yhat": round(float(row["yhat"]), 4),
            "yhat_lower": round(float(row["yhat_lower"]), 4),
            "yhat_upper": round(float(row["yhat_upper"]), 4),
        }
        for _, row in forecast.iterrows()
    ]
    return {
        "horizon_days": horizon_days,
        "last_actual_date": train["ds"].iloc[-1].strftime("%Y-%m-%d"),
        "last_actual_close": round(float(train["y"].iloc[-1]), 4),
        "points": points,
    }
