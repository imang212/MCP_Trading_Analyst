"""Plotly chart helpers for prices, indicators, Monte Carlo bands, and drawdowns."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go


def build_price_indicator_chart(df: pd.DataFrame, ticker: str) -> go.Figure:
    """Create a candlestick/close price chart with EMA and Bollinger Band overlays."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["date"], y=df["close"], name="Close", line=dict(width=2)))

    for col, label in [("ema_12", "EMA 12"), ("ema_26", "EMA 26")]:
        if col in df.columns:
            fig.add_trace(go.Scatter(x=df["date"], y=df[col], name=label, line=dict(width=1.4)))

    if {"bb_upper", "bb_lower"}.issubset(df.columns):
        fig.add_trace(
            go.Scatter(
                x=df["date"],
                y=df["bb_upper"],
                name="BB Upper",
                line=dict(dash="dot", width=1),
                opacity=0.6,
            )
        )
        fig.add_trace(
            go.Scatter(
                x=df["date"],
                y=df["bb_lower"],
                name="BB Lower",
                line=dict(dash="dot", width=1),
                opacity=0.6,
                fill="tonexty",
            )
        )

    fig.update_layout(
        title=f"{ticker} Price & Technical Overlays",
        xaxis_title="Date",
        yaxis_title="Price",
        hovermode="x unified",
        margin=dict(l=20, r=20, t=40, b=20),
    )
    return fig


def build_rsi_chart(df: pd.DataFrame, rsi_col: str = "rsi_14") -> go.Figure:
    """Create an RSI oscillator chart with 30/70 reference lines."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["date"], y=df[rsi_col], name="RSI (14)"))
    fig.add_hline(y=70, line_dash="dash", line_color="red", opacity=0.6)
    fig.add_hline(y=30, line_dash="dash", line_color="green", opacity=0.6)
    fig.update_layout(
        title="RSI (14)",
        xaxis_title="Date",
        yaxis_title="RSI",
        yaxis_range=[0, 100],
        margin=dict(l=20, r=20, t=40, b=20),
    )
    return fig


def build_monte_carlo_chart(percentile_paths: dict[str, list[float]], ticker: str) -> go.Figure:
    """Plot P5, P50, and P95 Monte Carlo price trajectories."""
    fig = go.Figure()
    days = list(range(1, len(percentile_paths.get("p50", [])) + 1))

    if "p95" in percentile_paths:
        fig.add_trace(go.Scatter(x=days, y=percentile_paths["p95"], name="P95", line=dict(dash="dot")))
    if "p50" in percentile_paths:
        fig.add_trace(go.Scatter(x=days, y=percentile_paths["p50"], name="P50 (Median)", line=dict(width=2)))
    if "p5" in percentile_paths:
        fig.add_trace(
            go.Scatter(
                x=days,
                y=percentile_paths["p5"],
                name="P5",
                line=dict(dash="dot"),
                fill="tonexty",
            )
        )

    fig.update_layout(
        title=f"{ticker} Monte Carlo Percentile Fan",
        xaxis_title="Trading Day Ahead",
        yaxis_title="Simulated Price",
        hovermode="x unified",
        margin=dict(l=20, r=20, t=40, b=20),
    )
    return fig


def build_equity_drawdown_charts(curve: pd.DataFrame, ticker: str) -> tuple[go.Figure, go.Figure]:
    """Build strategy vs. buy-and-hold equity curve and drawdown figures."""
    eq_fig = go.Figure()
    eq_fig.add_trace(go.Scatter(x=curve["date"], y=curve["equity"], name="EMA Strategy"))
    eq_fig.add_trace(
        go.Scatter(x=curve["date"], y=curve["buy_and_hold_equity"], name="Buy & Hold", line=dict(dash="dash"))
    )
    eq_fig.update_layout(
        title=f"{ticker} Equity Curve",
        xaxis_title="Date",
        yaxis_title="Portfolio Value",
        hovermode="x unified",
        margin=dict(l=20, r=20, t=40, b=20),
    )

    dd_fig = go.Figure()
    dd_fig.add_trace(
        go.Scatter(x=curve["date"], y=curve["drawdown"] * 100.0, name="Drawdown (%)", fill="tozeroy")
    )
    dd_fig.update_layout(
        title=f"{ticker} Strategy Drawdown (%)",
        xaxis_title="Date",
        yaxis_title="Drawdown (%)",
        margin=dict(l=20, r=20, t=40, b=20),
    )
    return eq_fig, dd_fig
