"""Voting-based consensus signal aggregation across technical indicators."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

import pandas as pd

Signal = Literal["BUY", "HOLD", "SELL"]


@dataclass(frozen=True)
class Vote:
    indicator: str
    signal: Signal
    reason: str


@dataclass(frozen=True)
class ConsensusResult:
    signal: Signal
    score: float
    buy_votes: int
    hold_votes: int
    sell_votes: int
    votes: list[Vote]

    def to_dict(self) -> dict:
        return {
            "signal": self.signal,
            "score": round(self.score, 4),
            "buy_votes": self.buy_votes,
            "hold_votes": self.hold_votes,
            "sell_votes": self.sell_votes,
            "votes": [asdict(v) for v in self.votes],
        }


def compute_consensus(
    indicators_df: pd.DataFrame,
    *,
    rsi_oversold: float = 30.0,
    rsi_overbought: float = 70.0,
    rsi_col: str = "rsi_14",
) -> ConsensusResult:
    """Aggregate indicator votes on the latest row of an indicator-enriched DataFrame."""
    if indicators_df.empty:
        raise ValueError("Cannot compute consensus on an empty DataFrame.")

    latest = indicators_df.iloc[-1]
    votes: list[Vote] = []

    # 1. EMA crossover vote
    ema_spread = latest.get("ema_spread")
    if pd.notna(ema_spread):
        if ema_spread > 0:
            votes.append(Vote("ema_crossover", "BUY", f"Fast EMA above slow EMA ({ema_spread:.2f})."))
        elif ema_spread < 0:
            votes.append(Vote("ema_crossover", "SELL", f"Fast EMA below slow EMA ({ema_spread:.2f})."))
        else:
            votes.append(Vote("ema_crossover", "HOLD", "Fast and slow EMAs are flat."))

    # 2. RSI mean-reversion vote
    rsi_val = latest.get(rsi_col)
    if pd.notna(rsi_val):
        if rsi_val <= rsi_oversold:
            votes.append(Vote("rsi", "BUY", f"RSI oversold ({rsi_val:.1f} <= {rsi_oversold})."))
        elif rsi_val >= rsi_overbought:
            votes.append(Vote("rsi", "SELL", f"RSI overbought ({rsi_val:.1f} >= {rsi_overbought})."))
        else:
            votes.append(Vote("rsi", "HOLD", f"RSI neutral ({rsi_val:.1f})."))

    # 3. Bollinger Bands vote
    percent_b = latest.get("bb_percent_b")
    if pd.notna(percent_b):
        if percent_b <= 0.1:
            votes.append(Vote("bollinger_bands", "BUY", f"Price near lower band (%B={percent_b:.2f})."))
        elif percent_b >= 0.9:
            votes.append(Vote("bollinger_bands", "SELL", f"Price near upper band (%B={percent_b:.2f})."))
        else:
            votes.append(Vote("bollinger_bands", "HOLD", f"Price inside bands (%B={percent_b:.2f})."))

    # 4. MACD histogram momentum vote
    macd_hist = latest.get("macd_hist")
    if pd.notna(macd_hist):
        if macd_hist > 0:
            votes.append(Vote("macd", "BUY", f"Positive MACD histogram ({macd_hist:.3f})."))
        elif macd_hist < 0:
            votes.append(Vote("macd", "SELL", f"Negative MACD histogram ({macd_hist:.3f})."))
        else:
            votes.append(Vote("macd", "HOLD", "MACD histogram at zero."))

    buy_votes = sum(1 for v in votes if v.signal == "BUY")
    sell_votes = sum(1 for v in votes if v.signal == "SELL")
    hold_votes = sum(1 for v in votes if v.signal == "HOLD")

    total = len(votes)
    score = (buy_votes - sell_votes) / total if total else 0.0
    if score >= 0.25:
        overall: Signal = "BUY"
    elif score <= -0.25:
        overall = "SELL"
    else:
        overall = "HOLD"

    return ConsensusResult(
        signal=overall,
        score=score,
        buy_votes=buy_votes,
        hold_votes=hold_votes,
        sell_votes=sell_votes,
        votes=votes,
    )
