"""What actually happened: the worst day, the worst month and the deepest fall."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass
class Fall:
    """The deepest fall from a peak, and how long it took to get back."""

    peak: pd.Timestamp
    bottom: pd.Timestamp
    depth: float  # for example -0.34 for a fall of 34 %
    recovered: pd.Timestamp | None  # None if the old peak has not been reached again


def worst_day(returns: pd.Series) -> tuple[pd.Timestamp, float]:
    return returns.idxmin(), returns.min()


def monthly_returns(returns: pd.Series) -> pd.Series:
    """Return per calendar month, with the daily returns compounded."""
    return (1 + returns).groupby(returns.index.to_period("M")).prod() - 1


def worst_month(returns: pd.Series) -> tuple[pd.Period, float]:
    months = monthly_returns(returns)
    return months.idxmin(), months.min()


def drawdown(prices: pd.Series) -> pd.Series:
    """How far the value is below its highest level so far, day by day."""
    return prices / prices.cummax() - 1


def deepest_fall(prices: pd.Series) -> Fall:
    below_peak = drawdown(prices)
    bottom = below_peak.idxmin()
    peak = prices.loc[:bottom].idxmax()
    after = prices.loc[bottom:]
    back = after[after >= prices.loc[peak]]
    return Fall(peak, bottom, below_peak.loc[bottom], back.index[0] if len(back) else None)
